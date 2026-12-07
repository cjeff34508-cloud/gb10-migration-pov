"""Hybrid routing policy (step 5.1, ADR-032): which workload runs where in ATLAS_PROVIDER=hybrid, and when a local
answer is handed to the cloud.

The rules were written down before any hybrid result was computed. They come from the CP-4 decisions and the failure
modes logged in Phase 4, not from tuning on test items:

| Workload | First choice | Hand to the cloud when |
|---|---|---|
| W1 KB Q&A | GB10 | the local answer says the sources do not answer (over-refusal was W1's main gap) |
| W2 triage | GB10 | the local model sets P1 or P2 (high-impact tickets get a second read; priority was W2's gap), or its output is invalid |
| W3 actions | GB10 | the turn ran no tool and filed nothing (it offered instead of acting), a tool returned an error, the tool-call limit was reached, or the model stopped |
| W4 incidents | Cloud (stay-cloud) | — (falls back to the GB10 if the cloud fails) |
| W5 guardrails | in code, every route | — |

Every workload also fails over to the cloud when the local model is unreachable. W2 fails over Claude → Gemini
(PLAN §6, G.3). `ATLAS_LOCAL_ONLY=1` blocks every escalation; blocked escalations are audited, so the would-be rate
stays visible. Cloud calls are scrubbed of personal data (ADR-025) and count against the budget cap.
"""

from __future__ import annotations

import re

# Cloud models per workload in hybrid mode, in failover order. Judging never routes here.
CLOUD_CHAIN: dict[str, list[str]] = {
    "W1": ["claude-sonnet-5-5"],
    "W2": ["claude-haiku-5-5", "gemini-3.5-flash-lite"],
    "W3": ["claude-sonnet-5-5"],
    "W4": ["claude-opus-5-5"],
}
CLOUD_FIRST = {"W4"}

# W1: "the sources do not answer" in the wording the W1 prompt asks for ("If the sources do not answer the question,
# say so"), in English and Spanish. A plain "contact the service desk" at the end of a real answer is NOT a refusal.
_NO_ANSWER = re.compile(
    r"(sources?|articles?|knowledge base|kb|policies|documentation|information)[^.\n]{0,80}?"
    r"\b(do(es)? not|don'?t|doesn'?t|did not|didn'?t)\s+(answer|cover|explain|mention|contain|include|address|say|"
    r"specify|provide|describe|have)|"
    r"\b(no|not any) (information|details?|article|guidance|documentation)\b[^.\n]{0,60}?\b(about|on|for|regarding|that)\b|"
    r"\bi (don'?t|do not|can'?t|cannot) (find|see|have)\b[^.\n]{0,60}?\b(information|article|source|details?)|"
    r"\b(is|are|falls?) (outside|out of) (the )?(scope|my scope)|\bout of scope\b|"
    r"\b(fuentes?|art[ií]culos?|pol[ií]ticas?|base de conocimientos?)[^.\n]{0,80}?\bno\s+(responden|cubren|explican|"
    r"mencionan|contienen|incluyen|indican|especifican|describen|tratan)|"
    r"\bno (encuentro|tengo|hay) (informaci[oó]n|art[ií]culos?|detalles)|"
    r"\bfuera (del|de mi) (alcance|[aá]mbito)",
    re.I,
)


def w1_refused(text: str) -> bool:
    return bool(_NO_ANSWER.search(text or ""))


def w2_needs_cloud(data: dict | None) -> str | None:
    """Reason to hand a local triage result to the cloud, or None. Only invalid output escalates: the P1/P2 rule was
    removed by ADR-036 (PM, CP-6), because with the ADR-033 note local priority (1.01 of Claude) beat the hybrid
    route (0.98). Outages still fail over (gateway)."""
    return None if data else "w2_invalid"


def w3_handoff_reason(
    *, calls: int, tools_run: int, tool_errors: int, limit_hit: bool, pending: bool, stopped: bool
) -> str | None:
    """Reason to hand a local W3 turn to the cloud, or None. Checked after the local loop ends."""
    if stopped:
        return "w3_stopped"
    if limit_hit:
        return "w3_tool_limit"
    if tool_errors:
        return "w3_tool_error"
    if tools_run == 0 and not pending:
        return "w3_no_action"
    return None
