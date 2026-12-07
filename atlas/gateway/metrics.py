"""Prometheus metrics for Atlas (step 5.2). Every model call passes through Gateway._audit, so the gateway records
them here; the app exposes them at GET /metrics. Names and labels are the contract for the dashboard
(deploy/observability/grafana/atlas.json) and the alert rules (deploy/observability/prometheus/alerts.yml).

Labels are low-cardinality by design: workload, backend, outcome class, escalation reason, vendor. Nothing personal.
"""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

REGISTRY = CollectorRegistry()
_LAT = (0.25, 0.5, 1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 120)

LLM_CALLS = Counter(
    "atlas_llm_calls",
    "Model calls by workload, backend and outcome",
    ["workload", "backend", "outcome"],
    registry=REGISTRY,
)
LLM_LATENCY = Histogram(
    "atlas_llm_latency_seconds", "Model call latency", ["workload", "backend"], buckets=_LAT, registry=REGISTRY
)
LLM_TTFT = Histogram(
    "atlas_llm_ttft_seconds",
    "Time to first token (streamed calls)",
    ["workload", "backend"],
    buckets=_LAT,
    registry=REGISTRY,
)
TOKENS = Counter(
    "atlas_llm_tokens", "Tokens by workload, backend and kind", ["workload", "backend", "kind"], registry=REGISTRY
)
CLOUD_USD = Counter(
    "atlas_cloud_usd", "Cloud spend in USD by vendor and workload", ["vendor", "workload"], registry=REGISTRY
)
ESCALATIONS = Counter(
    "atlas_escalations", "Hybrid hand-offs to the cloud (ADR-032)", ["workload", "reason"], registry=REGISTRY
)
ESCALATIONS_BLOCKED = Counter(
    "atlas_escalations_blocked", "Escalations blocked by LOCAL_ONLY", ["workload", "reason"], registry=REGISTRY
)
EGRESS_REDACTIONS = Counter(
    "atlas_egress_redactions", "Personal values replaced before a cloud call", ["kind"], registry=REGISTRY
)
EGRESS_BLOCKED = Counter(
    "atlas_egress_blocked", "Cloud calls blocked because personal data remained", registry=REGISTRY
)
TURNS = Counter("atlas_turns", "Chat turns by workload and result", ["workload", "result"], registry=REGISTRY)
TURN_LATENCY = Histogram(
    "atlas_turn_latency_seconds",
    "End-to-end chat turn latency (retrieval + model + tools)",
    ["workload"],
    buckets=_LAT,
    registry=REGISTRY,
)
BUDGET_SPENT = Gauge(
    "atlas_budget_spent_usd", "Project spend to date per vendor (ledger)", ["vendor"], registry=REGISTRY
)
BUDGET_CAP = Gauge("atlas_budget_cap_usd", "Project spend cap per vendor", ["vendor"], registry=REGISTRY)
LOCAL_ONLY = Gauge("atlas_local_only", "1 when the LOCAL_ONLY kill switch is on", registry=REGISTRY)


def outcome_class(outcome: str) -> str:
    """ok | refused | invalid | truncated | blocked | error (bounded label set)."""
    if outcome == "ok":
        return "ok"
    o = outcome.removeprefix("error:")
    return {"Refused": "refused", "SchemaInvalid": "invalid", "Truncated": "truncated", "EgressBlocked": "blocked"}.get(
        o, "error"
    )


def record_call(rec: dict) -> None:
    """One audited gateway call (the dict Gateway._audit writes)."""
    w, b = rec.get("workload", "?"), rec.get("backend", "?")
    LLM_CALLS.labels(w, b, outcome_class(rec.get("outcome", "error"))).inc()
    if rec.get("latency_ms") is not None:
        LLM_LATENCY.labels(w, b).observe(rec["latency_ms"] / 1000)
    if rec.get("ttft_ms") is not None:
        LLM_TTFT.labels(w, b).observe(rec["ttft_ms"] / 1000)
    for k, v in (rec.get("usage") or {}).items():
        if isinstance(v, (int, float)) and v:
            TOKENS.labels(w, b, k.removesuffix("_tokens")).inc(v)
    if rec.get("usd") and b != "vllm":
        CLOUD_USD.labels(b, w).inc(rec["usd"])
    if rec.get("escalated") and rec.get("outcome") == "ok":
        ESCALATIONS.labels(w, rec["escalated"]).inc()
    for kind, n in ((rec.get("egress") or {}).get("replaced") or {}).items():
        EGRESS_REDACTIONS.labels(kind).inc(n)
    if rec.get("outcome") == "error:EgressBlocked":
        EGRESS_BLOCKED.inc()


def record_blocked(workload: str, reason: str) -> None:
    ESCALATIONS_BLOCKED.labels(workload, reason).inc()


def record_turn(workload: str, error: str | None, seconds: float) -> None:
    TURNS.labels(workload, "ok" if not error else ("refused" if error == "Refused" else "error")).inc()
    TURN_LATENCY.labels(workload).observe(seconds)


def refresh_budget(ledger, local_only: bool) -> None:
    for vendor, cap in ledger.caps.items():
        BUDGET_CAP.labels(vendor).set(cap)
        BUDGET_SPENT.labels(vendor).set(ledger.spent(vendor))
    LOCAL_ONLY.set(1 if local_only else 0)
