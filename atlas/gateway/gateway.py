"""The gateway: route by workload (atlas.config), enforce the budget before the call, audit every call.

Two spending limits apply: the project Ledger cap (persistent, $50) and, for a PM-approved paid run, a RunGuard
(per-run cap + halt-on-error, ADR-010). Structured output is checked against its schema before it is returned."""

from __future__ import annotations

import json
import uuid

from atlas import config
from atlas.gateway import egress, metrics, router, schemacheck
from atlas.gateway.costs import PRICES, VENDOR, Audit, BudgetExceeded, Ledger, cost, worst_case
from atlas.gateway.runguard import RunGuard, RunHalted
from atlas.gateway.types import LLMRequest, LLMResponse, SchemaInvalid, StopError, Truncated

W2_VENDOR_MODELS = {"claude-haiku-5-5", "gemini-3.5-flash-lite", "gemini-3.8-flash"}  # bake-off (PLAN §6)


def approx_tokens(req: LLMRequest) -> int:
    """Conservative pre-call estimate, only for the cap check; real usage comes from the response. 1.5 chars/token:
    the first live run measured 1.6 chars/token on an ID-dense triage prompt (prose is ~3), so 3 under-reserved."""
    chars = len(req.system or "") + len(json.dumps(req.messages, default=str)) + len(json.dumps(req.tools or []))
    return chars * 2 // 3 + 50


class Gateway:
    def __init__(
        self,
        settings: config.Settings | None = None,
        adapters: dict | None = None,
        ledger: Ledger | None = None,
        audit: Audit | None = None,
        run: RunGuard | None = None,
    ):
        self.settings = settings or config.load()
        self.adapters = adapters or {}
        s = self.settings
        self.ledger = ledger or Ledger(
            caps={"claude": s.budget_cap_usd, "gemini": 10.0}, warn={"claude": s.budget_warn_usd, "gemini": 8.0}
        )
        self.audit = audit or Audit()
        self.warnings: list[str] = []
        self.run = run

    def _adapter(self, backend: str):
        if backend not in self.adapters:
            if backend == "vllm":
                from atlas.gateway.vllm import VLLMAdapter

                self.adapters["vllm"] = VLLMAdapter(self.settings.vllm_base_url)
            elif backend == "claude":
                from atlas.gateway.claude import ClaudeAdapter

                self.adapters["claude"] = ClaudeAdapter()
            elif backend == "gemini":
                from atlas.gateway.gemini import GeminiAdapter

                self.adapters["gemini"] = GeminiAdapter()
            elif backend == "local":
                from atlas.gateway.gemini import local_judge_adapter

                self.adapters["local"] = local_judge_adapter()
        return self.adapters[backend]

    def route(self, req: LLMRequest) -> tuple[str, str]:
        if req.model_override:
            is_judge = req.workload == config.Workload.JUDGE.value
            if is_judge and req.model_override == config.LOCAL_JUDGE:
                return "local", config.LOCAL_JUDGE  # on the box: allowed even under LOCAL_ONLY
            if is_judge and req.model_override == config.GB10_MODEL:
                return "vllm", config.GB10_MODEL  # the GB10 model as judge (Phase 4, PM 2026-12-05): local
            judge_cloud = is_judge and req.model_override in (config.GEMINI_JUDGE, config.CHECK_JUDGE)
            w2_vendor = req.workload == config.Workload.TRIAGE.value and req.model_override in W2_VENDOR_MODELS
            if not (judge_cloud or w2_vendor):
                raise config.ConfigError("model_override is only for the W2 vendor bake-off and the judges")
            if self.settings.local_only:
                raise config.ConfigError("ATLAS_LOCAL_ONLY forbids cloud calls")
            return VENDOR[req.model_override], req.model_override
        return self.settings.route(config.Workload(req.workload))

    def _egress(self, backend: str, req: LLMRequest):
        """(request to send, Redactor or None). Scrubs cloud calls when egress redaction is on (ADR-025); judging is
        exempt (synthetic evaluation data, graded identically for every run). Raises EgressBlocked before any network."""
        if (
            backend in ("claude", "gemini")
            and self.settings.egress_redact
            and req.workload != config.Workload.JUDGE.value
        ):
            return egress.scrub(req)
        return req, None

    def _audit(self, rid, req, backend, model, outcome, r: LLMResponse | None = None, batch=False, red=None, why=None):
        rec = {
            "id": rid,
            "workload": req.workload,
            "backend": backend,
            "model": model,
            "outcome": outcome,
            "request_sha": Audit.digest([req.system, req.messages, req.tools, req.schema]),
            "turns": len(req.messages),
            "tools": len(req.tools or []),
            "schema": bool(req.schema),
            "batch": batch,
        }
        if red is not None:
            rec["egress"] = red.summary()
        if why:
            rec["escalated"] = why
        if r:
            rec.update(
                served_model=r.model,
                usage=r.usage,
                usd=r.usd,
                latency_ms=r.latency_ms,
                stop=r.stop_reason,
                tool_calls=[c["name"] for c in r.tool_calls],
            )
            if r.ttft_ms is not None:
                rec["ttft_ms"] = r.ttft_ms
        self.audit.write(rec)
        metrics.record_call(rec)

    @staticmethod
    def check_output(req: LLMRequest, r: LLMResponse) -> None:
        """Parse and validate structured output; raises SchemaInvalid (billed: carries usage)."""
        if not req.schema:
            return
        try:
            r.data = json.loads(r.text)
        except json.JSONDecodeError as e:
            raise SchemaInvalid(f"structured output is not JSON: {e}", r.usage, r.model) from e
        errs = schemacheck.errors(r.data, req.schema)
        if errs:
            raise SchemaInvalid("structured output violates schema: " + "; ".join(errs[:5]), r.usage, r.model)

    @staticmethod
    def outcome(e: Exception, req: LLMRequest) -> str:
        if isinstance(e, Truncated) and req.schema:
            return "SchemaInvalid"  # truncated structured output is a schema failure (halts a run)
        return type(e).__name__

    # ---- hybrid routing (step 5.1, ADR-032) ----
    def can_escalate(self) -> bool:
        return self.settings.provider is config.Provider.HYBRID and not self.settings.local_only

    def escalate(self, req: LLMRequest, reason: str) -> LLMResponse | None:
        """Serve `req` from the cloud chain for its workload. Returns None (the caller keeps the local result) when
        escalation is blocked (not hybrid, or LOCAL_ONLY), over budget, or every cloud model failed. Each attempt and
        each block is audited with the reason. Refusals and invalid output also return None: never shown as answers."""
        chain = router.CLOUD_CHAIN.get(req.workload, [])
        if self.settings.provider is not config.Provider.HYBRID:
            return None  # gb10 and claude modes never escalate
        if not self.can_escalate() or not chain:
            metrics.record_blocked(req.workload, reason)
            self.audit.write(
                {
                    "event": "escalation_blocked",
                    "workload": req.workload,
                    "reason": reason,
                    "local_only": self.settings.local_only,
                }
            )
            return None
        for model in chain:
            try:
                r = self.complete(req, _route=(VENDOR[model], model), _why=reason)
                r.escalated = reason
                return r
            except (BudgetExceeded, RunHalted):
                return None  # degrade to the local answer; never spend past a cap
            except Exception:  # noqa: BLE001 - audited by complete(); try the next vendor in the chain
                continue
        return None

    def complete(self, req: LLMRequest, _route: tuple[str, str] | None = None, _why: str | None = None) -> LLMResponse:
        """One call. In hybrid mode an unreachable local model fails over to the cloud chain, and a failed cloud-first
        call (W4) falls back to the box. Replies that must not be used (StopError) and cap stops are never retried."""
        try:
            return self._complete(req, _route, _why)
        except (StopError, BudgetExceeded, RunHalted, config.ConfigError):
            raise
        except Exception:
            if _route is not None or self.settings.provider is not config.Provider.HYBRID:
                raise
            backend, _ = self.route(req)
            if backend == "vllm":
                r = self.escalate(req, "local_unavailable")
                if r is not None:
                    return r
            else:  # cloud-first workload (W4): fall back to the box
                return self._complete(req, ("vllm", config.GB10_MODEL), "cloud_unavailable")
            raise

    def _complete(self, req: LLMRequest, _route: tuple[str, str] | None, _why: str | None) -> LLMResponse:
        backend, model = _route or self.route(req)
        rid = uuid.uuid4().hex[:12]
        vendor = VENDOR.get(model, backend)
        priced = model in PRICES
        held = worst_case(model, approx_tokens(req), req.max_tokens) if priced else 0.0
        label = f"{req.workload}:{req.custom_id or rid}"
        try:
            sent, red = self._egress(backend, req)
        except egress.EgressBlocked:
            self._audit(rid, req, backend, model, "error:EgressBlocked", why=_why)
            raise
        if self.run:
            self.run.admit(held, label)  # per-run cap / halted run: raises RunHalted before any network call
        try:
            if priced:
                self.ledger.reserve(vendor, held)  # project cap: raises BudgetExceeded before any network call
        except Exception:
            if self.run:
                self.run.release(held)
            raise
        r = None
        try:
            r = self._adapter(backend).complete(sent, model)
            if red is not None:
                red.response(r)
            self.check_output(req, r)
        except Exception as e:
            billed = cost(model, e.usage) if isinstance(e, StopError) and priced else 0.0
            if priced:
                self.ledger.settle(vendor, held, billed, rid)  # refused/truncated/invalid replies are still billed
            if self.run:
                self.run.settle(held, billed, self.outcome(e, req), label, paid=priced)
            self._audit(rid, req, backend, model, f"error:{self.outcome(e, req)}", r, red=red, why=_why)
            raise
        r.usd = cost(model, r.usage) if priced else 0.0
        if priced and self.ledger.settle(vendor, held, r.usd, rid):
            self.warnings.append(f"{vendor} spend passed the warning threshold")
        if self.run:
            self.run.settle(held, r.usd, "ok", label, paid=priced)
        self._audit(rid, req, backend, model, "ok", r, red=red, why=_why)
        return r

    # ---- batch (Claude Message Batches) ----
    def submit_batch(self, reqs: list[LLMRequest]) -> dict:
        backend, model = self.route(reqs[0])
        if backend not in ("claude", "vllm") or any(self.route(r) != (backend, model) for r in reqs):
            raise config.ConfigError(
                "a batch must target one model: Claude (Message Batches) or the GB10 (offline batch)"
            )
        priced = model in PRICES
        scrubbed = [self._egress(backend, r) for r in reqs]  # EgressBlocked here: nothing sent, nothing reserved
        reds = {r.custom_id: red for r, (_, red) in zip(reqs, scrubbed, strict=True) if red is not None}
        reqs_out = [s for s, _ in scrubbed]
        held = sum(worst_case(model, approx_tokens(r), r.max_tokens, batch=True) for r in reqs) if priced else 0.0
        if self.run:
            self.run.admit(held, f"batch of {len(reqs)}")
        try:
            if priced:
                self.ledger.reserve("claude", held)
        except Exception:
            if self.run:
                self.run.release(held)
            raise
        try:
            bid = self._adapter(backend).submit_batch(reqs_out, model)
        except Exception as e:
            if priced:
                self.ledger.settle("claude", held, 0.0, "batch-submit-failed")
            if self.run:
                self.run.settle(held, 0.0, type(e).__name__, "batch-submit")
            raise
        if reds:
            egress.save_maps(bid, reds)
        self.audit.write(
            {
                "id": bid,
                "event": "batch_submitted",
                "egress_redacted_items": len(reds),
                "model": model,
                "requests": len(reqs),
                "held_usd": round(held, 4),
                "workload": reqs[0].workload,
            }
        )
        return {"batch_id": bid, "model": model, "held_usd": held}

    def collect_batch(self, batch_id: str, model: str, held_usd: float, reqs: list[LLMRequest] | None = None) -> dict:
        """`reqs` (the submitted requests) lets the gateway check each item's structured output against its schema."""
        priced = model in PRICES
        ad = self._adapter("claude" if priced else "vllm")
        st = ad.batch_status(batch_id)
        if st["status"] != "ended":
            return {"status": st}
        results = ad.batch_results(batch_id)
        reds = egress.load_maps(batch_id)
        for cid, res in results.items():
            if isinstance(res, LLMResponse) and cid in reds:
                reds[cid].response(res)
        by_id = {r.custom_id: r for r in reqs or []}
        total = 0.0
        for cid, res in list(results.items()):
            if isinstance(res, LLMResponse):
                res.usd = cost(model, res.usage, batch=True) if priced else 0.0
                total += res.usd
                if cid in by_id:
                    try:
                        self.check_output(by_id[cid], res)
                    except SchemaInvalid as e:
                        results[cid] = e
            elif isinstance(res, StopError) and priced:
                total += cost(model, res.usage, batch=True)
        if priced:
            self.ledger.settle("claude", held_usd, round(total, 6), batch_id)
        if self.run:
            bad = [
                self.outcome(r, by_id[c]) if c in by_id else type(r).__name__
                for c, r in results.items()
                if not isinstance(r, LLMResponse)
            ]
            worst = next((b for b in bad if b in ("Refused", "SchemaInvalid")), None)
            if worst:
                outcome = worst
            elif len(bad) >= self.run.max_errors:
                outcome = f"{len(bad)} failed batch items"
            else:
                outcome = "ok"
            self.run.settle(held_usd, round(total, 6), outcome, f"batch {batch_id}")
            if outcome not in ("ok", "Refused", "SchemaInvalid"):
                self.run._halt(f"{outcome} (batch {batch_id})")
        self.audit.write(
            {
                "id": batch_id,
                "event": "batch_collected",
                "model": model,
                "usd": round(total, 6),
                "succeeded": sum(isinstance(r, LLMResponse) for r in results.values()),
                "failed": sum(not isinstance(r, LLMResponse) for r in results.values()),
            }
        )
        return {"status": st, "results": results, "usd": total}
