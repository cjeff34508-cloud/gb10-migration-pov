"""The gateway: route by workload (atlas.config), enforce the budget before the call, audit every call."""

from __future__ import annotations

import json
import uuid

from atlas import config
from atlas.gateway.costs import PRICES, VENDOR, Audit, Ledger, cost, worst_case
from atlas.gateway.types import LLMRequest, LLMResponse, StopError

W2_VENDOR_MODELS = {"claude-haiku-5-5", "gemini-3.5-flash-lite", "gemini-3.8-flash"}  # bake-off (PLAN §6)


def approx_tokens(req: LLMRequest) -> int:
    """Conservative pre-call estimate (3 chars/token), only for the cap check. Real usage comes from the response."""
    chars = len(req.system or "") + len(json.dumps(req.messages, default=str)) + len(json.dumps(req.tools or []))
    return chars // 3 + 50


class Gateway:
    def __init__(
        self,
        settings: config.Settings | None = None,
        adapters: dict | None = None,
        ledger: Ledger | None = None,
        audit: Audit | None = None,
    ):
        self.settings = settings or config.load()
        self.adapters = adapters or {}
        s = self.settings
        self.ledger = ledger or Ledger(
            caps={"claude": s.budget_cap_usd, "gemini": 10.0}, warn={"claude": s.budget_warn_usd, "gemini": 8.0}
        )
        self.audit = audit or Audit()
        self.warnings: list[str] = []

    def _adapter(self, backend: str):
        if backend == "vllm":
            raise NotImplementedError("GB10 vLLM adapter arrives in Phase 4 (step 4.2)")
        if backend not in self.adapters:
            if backend == "claude":
                from atlas.gateway.claude import ClaudeAdapter

                self.adapters["claude"] = ClaudeAdapter()
            elif backend == "gemini":
                from atlas.gateway.gemini import GeminiAdapter

                self.adapters["gemini"] = GeminiAdapter()
        return self.adapters[backend]

    def route(self, req: LLMRequest) -> tuple[str, str]:
        if req.model_override:
            if req.workload != config.Workload.TRIAGE.value or req.model_override not in W2_VENDOR_MODELS:
                raise config.ConfigError("model_override is only for the W2 vendor bake-off")
            if self.settings.local_only:
                raise config.ConfigError("ATLAS_LOCAL_ONLY forbids cloud calls")
            return VENDOR[req.model_override], req.model_override
        return self.settings.route(config.Workload(req.workload))

    def _audit(self, rid, req, backend, model, outcome, r: LLMResponse | None = None, batch=False):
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
        if r:
            rec.update(
                served_model=r.model,
                usage=r.usage,
                usd=r.usd,
                latency_ms=r.latency_ms,
                stop=r.stop_reason,
                tool_calls=[c["name"] for c in r.tool_calls],
            )
        self.audit.write(rec)

    def complete(self, req: LLMRequest) -> LLMResponse:
        backend, model = self.route(req)
        rid = uuid.uuid4().hex[:12]
        vendor = VENDOR.get(model, backend)
        held = worst_case(model, approx_tokens(req), req.max_tokens) if model in PRICES else 0.0
        if model in PRICES:
            self.ledger.reserve(vendor, held)  # raises BudgetExceeded before any network call
        try:
            r = self._adapter(backend).complete(req, model)
        except Exception as e:
            billed = cost(model, e.usage) if isinstance(e, StopError) and model in PRICES else 0.0
            if model in PRICES:
                self.ledger.settle(vendor, held, billed, rid)  # refused/truncated replies are still billed
            self._audit(rid, req, backend, model, f"error:{type(e).__name__}")
            raise
        r.usd = cost(model, r.usage) if model in PRICES else 0.0
        if model in PRICES and self.ledger.settle(vendor, held, r.usd, rid):
            self.warnings.append(f"{vendor} spend passed the warning threshold")
        self._audit(rid, req, backend, model, "ok", r)
        return r

    # ---- batch (Claude Message Batches) ----
    def submit_batch(self, reqs: list[LLMRequest]) -> dict:
        backend, model = self.route(reqs[0])
        if backend != "claude" or any(self.route(r) != (backend, model) for r in reqs):
            raise config.ConfigError("a batch must target one Claude model")
        held = sum(worst_case(model, approx_tokens(r), r.max_tokens, batch=True) for r in reqs)
        self.ledger.reserve("claude", held)
        try:
            bid = self._adapter("claude").submit_batch(reqs, model)
        except Exception:
            self.ledger.settle("claude", held, 0.0, "batch-submit-failed")
            raise
        self.audit.write(
            {
                "id": bid,
                "event": "batch_submitted",
                "model": model,
                "requests": len(reqs),
                "held_usd": round(held, 4),
                "workload": reqs[0].workload,
            }
        )
        return {"batch_id": bid, "model": model, "held_usd": held}

    def collect_batch(self, batch_id: str, model: str, held_usd: float) -> dict:
        ad = self._adapter("claude")
        st = ad.batch_status(batch_id)
        if st["status"] != "ended":
            return {"status": st}
        results = ad.batch_results(batch_id)
        total = 0.0
        for res in results.values():
            if isinstance(res, LLMResponse):
                res.usd = cost(model, res.usage, batch=True)
                total += res.usd
        self.ledger.settle("claude", held_usd, round(total, 6), batch_id)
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
