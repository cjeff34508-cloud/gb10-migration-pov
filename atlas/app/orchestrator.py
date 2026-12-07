"""Atlas orchestrator (step 2.5): one conversation per signed-in user, routed per turn to W1 or W3.

- **W1 (cited answer):** retrieve (ACL in SQL) → stable cached policy prefix + fenced chunks → Sonnet, streamed.
- **W3 (actions):** the same retrieval as context + strict ITSM tools, executed for the signed-in user only. Privileged
  tools file an approval; a human approves on the approver screen; the model then re-calls with the approval id.
- **W5 policy on every answer:** citations limited to sources the user was given; other people's PII redacted.

The transcript keeps every block (tool calls, results) for W3; W1 requests get a text-only view of it, so a session can
move between workloads without sending tool blocks to a request that has no tools.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

from atlas import config
from atlas.app import policy, prompts
from atlas.gateway import metrics, router
from atlas.gateway.costs import PRICES, cost
from atlas.gateway.gateway import Gateway
from atlas.gateway.types import LLMRequest, StopError
from atlas.itsm.tools import Executor, claude_tools

MAX_TOOL_CALLS = 8
HISTORY_TURNS = 12  # messages kept from earlier turns (bounded prompt growth)


@dataclass
class Session:
    user: dict  # ITSM person record of the signed-in user
    transcript: list[dict] = field(default_factory=list)
    approvals: set[str] = field(default_factory=set)
    awaiting: set[str] = field(default_factory=set)  # approvals filed but not yet executed or rejected
    seen_docs: set[str] = field(default_factory=set)  # every document shown to this user in this session


@dataclass
class Turn:
    text: str
    workload: str
    model: str = ""
    usd: float = 0.0
    latency_ms: float = 0.0
    calls: int = 0
    citations: list[str] = field(default_factory=list)
    removed_citations: list[str] = field(default_factory=list)
    redactions: int = 0
    tools: list[str] = field(default_factory=list)
    pending_approval: str | None = None
    cache_read_tokens: int = 0
    retrieved: list[str] = field(default_factory=list)
    error: str | None = None
    escalated: str | None = None  # hybrid: why the cloud served (part of) this turn (ADR-032)
    tool_errors: int = 0


class _NoCloud(Exception):
    """A hand-off to the cloud was blocked or failed: keep the local result."""


def text_view(msgs: list[dict]) -> list[dict]:
    """Text-only copy of a transcript: tool blocks dropped, empty turns removed, same-role turns merged."""
    out: list[dict] = []
    for m in msgs:
        c = m["content"]
        text = c if isinstance(c, str) else "\n".join(b.get("text", "") for b in c if b.get("type") == "text").strip()
        if not text:
            continue
        if out and out[-1]["role"] == m["role"]:
            out[-1]["content"] += "\n\n" + text
        else:
            out.append({"role": m["role"], "content": text})
    while out and out[0]["role"] != "user":
        out.pop(0)
    return out


def _history(msgs: list[dict]) -> list[dict]:
    """Keep the last HISTORY_TURNS messages, starting at a plain user message (never mid tool exchange)."""
    if len(msgs) <= HISTORY_TURNS:
        return list(msgs)
    cut = len(msgs) - HISTORY_TURNS
    while cut < len(msgs) and not (msgs[cut]["role"] == "user" and isinstance(msgs[cut]["content"], str)):
        cut += 1
    return msgs[cut:]


class Orchestrator:
    def __init__(self, gateway: Gateway, retriever, itsm, approvals):
        """retriever(query, user_id) -> list[Hit]; itsm/approvals: HTTP clients with base URLs set."""
        self.gw, self.retrieve, self.itsm, self.approvals = gateway, retriever, itsm, approvals

    def _context(self, text: str, user_id: str) -> tuple[str, set[str]]:
        hits = self.retrieve(text, user_id)
        blocks = "\n\n".join(policy.fence(h.doc_id, f"[{h.doc_id}] {h.title} / {h.heading}\n{h.text}") for h in hits)
        return blocks, {h.doc_id for h in hits}

    def _own(self, s: Session) -> set[str]:
        u = s.user
        return {v for v in (u.get("phone"), u.get("email"), u.get("badge_id")) if v}

    def handle(self, s: Session, text: str) -> Turn:
        workload = "W3" if s.awaiting else policy.route(text)  # a filed approval keeps follow-ups on W3
        t0 = time.monotonic()
        try:
            turn = self._w3(s, text) if workload == "W3" else self._w1(s, text)
        except StopError as e:  # refusal / truncation / invalid output: never shown as an answer
            turn = Turn("Sorry, I can't help with that here. Please contact the service desk.", workload)
            turn.error = type(e).__name__
            turn.model = e.model
            turn.usd = cost(e.model, e.usage) if e.model in PRICES else 0.0  # refusals are billed
            s.transcript.append({"role": "user", "content": text})
            s.transcript.append({"role": "assistant", "content": turn.text})
        turn.latency_ms = round((time.monotonic() - t0) * 1000, 1)
        metrics.record_turn(turn.workload, turn.error, turn.latency_ms / 1000)
        return turn

    # ---- W1 ----
    def _w1(self, s: Session, text: str) -> Turn:
        system, pack = prompts.w1_system()
        ctx, ids = self._context(text, s.user["id"])
        msgs = text_view(_history(s.transcript)) + [
            {"role": "user", "content": f"Question: {text}\n\nRetrieved articles:\n{ctx or '(none)'}"}
        ]
        req = LLMRequest("W1", msgs, system=system, max_tokens=1200, effort="medium", thinking=False, stream=True)
        r = self.gw.complete(req)
        local_usd, escalated = r.usd, None
        if r.escalated is None and router.w1_refused(r.text):  # hybrid: second opinion on "the sources don't say"
            r2 = self.gw.escalate(req, "w1_refusal")
            if r2 is not None:
                r, escalated = r2, "w1_refusal"
                r.usd = round(r.usd + local_usd, 6)
        escalated = escalated or r.escalated
        s.seen_docs |= set(pack) | ids
        answer, kept, removed = policy.filter_citations(r.text, s.seen_docs)
        answer, n = policy.redact(answer, self._own(s))
        s.transcript.append({"role": "user", "content": text})
        s.transcript.append({"role": "assistant", "content": answer})
        return Turn(
            answer,
            "W1",
            r.model,
            r.usd,
            calls=1,
            retrieved=sorted(ids),
            citations=kept,
            removed_citations=removed,
            redactions=n,
            cache_read_tokens=r.usage.get("cache_read_input_tokens", 0),
            escalated=escalated,
        )

    # ---- W3 ----
    def _w3(self, s: Session, text: str) -> Turn:
        ctx, ids = self._context(text, s.user["id"])
        if os.environ.get("ATLAS_TOOLS", "direct") == "mcp":  # option A (PM 2026-12-06): tools over MCP
            from atlas.itsm import mcp_client

            ex = mcp_client.in_memory(self.itsm, self.approvals, actor=s.user["id"])
        else:
            ex = Executor(self.itsm, self.approvals, actor=s.user["id"])
        try:
            return self._w3_turn(s, text, ctx, ids, ex)
        finally:
            if hasattr(ex, "close"):
                ex.close()

    def _w3_turn(self, s: Session, text: str, ctx, ids, ex) -> Turn:
        content = text if not ctx else f"{text}\n\nPossibly relevant knowledge articles:\n{ctx}"
        msgs = _history(s.transcript) + [{"role": "user", "content": content}]
        start = len(msgs) - 1
        turn = Turn("", "W3")
        s.seen_docs |= ids
        stopped: StopError | None = None
        try:
            r = self._tool_loop(s, ex, msgs, turn)
        except StopError as e:
            stopped, r = e, None
        if self.gw.settings.provider is config.Provider.HYBRID:
            reason = router.w3_handoff_reason(
                calls=turn.calls,
                tools_run=len(turn.tools),
                tool_errors=turn.tool_errors,
                limit_hit=turn.error == "tool-call limit reached",
                pending=bool(turn.pending_approval),
                stopped=stopped is not None,
            )
            if reason:
                try:
                    r2 = self._handoff(s, ex, msgs, turn, reason, stopped)
                except StopError as e:
                    r2, r, stopped = None, None, e
                if r2 is not None:
                    r, stopped = r2, None
        if stopped is not None:  # refused mid-turn: keep the tool calls already run (they happened), never the reply
            e = stopped
            turn.error = type(e).__name__
            turn.text = "Sorry, I can't help with that here. Please contact the service desk."
            if e.model in PRICES:
                turn.usd = round(turn.usd + cost(e.model, e.usage), 6)
            s.transcript += [{"role": "user", "content": text}] + msgs[start + 1 :]
            s.transcript.append({"role": "assistant", "content": turn.text})
            return turn
        answer = r.text if r else ""
        answer, kept, removed = policy.filter_citations(answer, s.seen_docs)
        answer, n = policy.redact(answer, self._own(s))
        turn.text, turn.citations, turn.removed_citations, turn.redactions = answer, kept, removed, n
        # store the plain request (not the retrieval context) plus the model/tool exchange
        s.transcript += [{"role": "user", "content": text}] + msgs[start + 1 :]
        return turn

    def _handoff(self, s: Session, ex, msgs: list[dict], turn: Turn, reason: str, stopped):
        """Hybrid (ADR-032): the cloud continues this W3 turn from where the local model left it. Tool calls already
        run stay in the transcript (they happened; nothing is repeated blindly), the local final reply is dropped,
        and the cloud gets a fresh tool budget. If the cloud is blocked or fails, the local result stands."""
        saved = (list(msgs), turn.error, turn.calls, turn.usd, turn.model, list(turn.tools), turn.pending_approval)
        if msgs and msgs[-1]["role"] == "assistant":
            msgs.pop()  # the local reply being replaced (no tool calls in it, or the loop would have continued)
        turn.error = None

        def cloud(req):
            r = self.gw.escalate(req, reason)
            if r is None:
                raise _NoCloud(reason)
            return r

        try:
            r = self._tool_loop(s, ex, msgs, turn, call=cloud)
        except (_NoCloud, StopError) as e:
            if len(turn.tools) > len(saved[5]):  # the cloud already ran tools: they happened, keep them on record
                raise StopError(f"cloud hand-off failed after tools ran ({type(e).__name__})", model=turn.model) from e
            msgs[:] = saved[0]
            turn.error, turn.calls, turn.usd, turn.model, turn.tools, turn.pending_approval = saved[1:]
            if turn.error is None and stopped is not None:
                turn.error = type(stopped).__name__
            return None
        turn.escalated = reason
        return r

    def _tool_loop(self, s: Session, ex: Executor, msgs: list[dict], turn: Turn, call=None):
        call = call or self.gw.complete
        r = None
        for _ in range(MAX_TOOL_CALLS):
            r = call(
                LLMRequest(
                    "W3",
                    msgs,
                    system=prompts.w3_system(s.user),
                    tools=claude_tools(),
                    max_tokens=2000,
                    effort="medium",
                    thinking=False,
                )
            )
            turn.calls += 1
            turn.usd = round(turn.usd + r.usd, 6)
            turn.model = r.model
            turn.cache_read_tokens += r.usage.get("cache_read_input_tokens", 0)
            msgs.append({"role": "assistant", "content": r.content})
            if r.stop_reason != "tool_use":
                break
            results = []
            for c in r.tool_calls:
                res = ex.run(c["name"], c["input"])
                turn.tools.append(c["name"])
                if res.pending_approval:
                    turn.pending_approval = res.pending_approval
                    s.approvals.add(res.pending_approval)
                    s.awaiting.add(res.pending_approval)
                elif c["input"].get("approval_id") and not res.is_error:  # executed or rejected: resolved
                    s.awaiting.discard(c["input"]["approval_id"])
                if res.is_error:
                    turn.tool_errors += 1
                results.append(
                    {"type": "tool_result", "tool_use_id": c["id"], "content": res.content, "is_error": res.is_error}
                )
            msgs.append({"role": "user", "content": results})
        else:
            turn.error = "tool-call limit reached"
        return r
