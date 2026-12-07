"""Builds the Atlas Grafana dashboard (step 5.2, dashboard as code): python build_dashboard.py > dashboards/atlas.json"""

import json

DS = {"type": "prometheus", "uid": "prom"}
panels, y = [], 0


def row(title):
    global y
    panels.append({"type": "row", "title": title, "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "collapsed": False})
    y += 1


def panel(title, exprs, kind="timeseries", w=8, h=7, x=0, unit=None, desc="", thresholds=None, minmax=None):
    p = {
        "type": kind,
        "title": title,
        "description": desc,
        "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [
            {"datasource": DS, "expr": e, "legendFormat": lf, "refId": chr(65 + i)} for i, (e, lf) in enumerate(exprs)
        ],
        "fieldConfig": {"defaults": {}, "overrides": []},
        "options": {},
    }
    d = p["fieldConfig"]["defaults"]
    if unit:
        d["unit"] = unit
    if thresholds:
        d["thresholds"] = {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in thresholds]}
    if minmax:
        d["min"], d["max"] = minmax
    if kind == "stat":
        p["options"] = {"colorMode": "background", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"]}}
    panels.append(p)


def line(*specs):
    """Place panels side by side on one 7-high line."""
    global y
    x = 0
    for title, exprs, kw in specs:
        w = kw.pop("w", 24 // len(specs))
        panel(title, exprs, x=x, w=w, **kw)
        x += w
    y += 7


row("Service health")
line(
    ("Local model", [('up{job="vllm"}', "up")], dict(kind="stat", thresholds=[(None, "red"), (1, "green")], w=4)),
    ("Atlas app", [('up{job="atlas"}', "up")], dict(kind="stat", thresholds=[(None, "red"), (1, "green")], w=4)),
    (
        "LOCAL_ONLY switch",
        [("atlas_local_only", "on")],
        dict(kind="stat", thresholds=[(None, "green"), (1, "orange")], w=4),
    ),
    (
        "Claude spend vs cap",
        [('atlas_budget_spent_usd{vendor="claude"} / atlas_budget_cap_usd{vendor="claude"}', "share")],
        dict(
            kind="gauge",
            unit="percentunit",
            minmax=(0, 1),
            thresholds=[(None, "green"), (0.8, "orange"), (0.95, "red")],
            w=4,
        ),
    ),
    (
        "Box memory available",
        [("node_memory_MemAvailable_bytes", "available")],
        dict(kind="stat", unit="bytes", thresholds=[(None, "red"), (10 * 2**30, "orange"), (20 * 2**30, "green")], w=4),
    ),
    (
        "Firing alerts",
        [('count(ALERTS{alertstate="firing"}) or vector(0)', "firing")],
        dict(kind="stat", thresholds=[(None, "green"), (1, "red")], w=4),
    ),
)
row("Latency (S12)")
line(
    (
        "Time to first token (local model)",
        [
            ("histogram_quantile(0.5, sum by (le) (rate(vllm:time_to_first_token_seconds_bucket[5m])))", "p50"),
            ("histogram_quantile(0.95, sum by (le) (rate(vllm:time_to_first_token_seconds_bucket[5m])))", "p95"),
        ],
        dict(unit="s", desc="S12 target: p95 <= 2 s"),
    ),
    (
        "Chat turn end to end, p95",
        [
            (
                "histogram_quantile(0.95, sum by (le, workload) (rate(atlas_turn_latency_seconds_bucket[5m])))",
                "{{workload}}",
            ),
        ],
        dict(unit="s", desc="Retrieval + model + tools. W1 full answer and W3 step (sizing input, ADR-031)"),
    ),
    (
        "Model call p95 by backend",
        [
            (
                "histogram_quantile(0.95, sum by (le, workload, backend) (rate(atlas_llm_latency_seconds_bucket[5m])))",
                "{{workload}} {{backend}}",
            ),
        ],
        dict(unit="s"),
    ),
)
row("Local model load")
line(
    (
        "Requests running / waiting",
        [("vllm:num_requests_running", "running"), ("vllm:num_requests_waiting", "waiting")],
        {},
    ),
    (
        "Decode throughput",
        [("rate(vllm:generation_tokens_total[1m])", "tokens/s")],
        dict(unit="short", desc="One GB10 measured ~130-220 tok/s aggregate (4.5)"),
    ),
    ("KV cache in use", [("vllm:kv_cache_usage_perc", "KV")], dict(unit="percentunit", minmax=(0, 1))),
    (
        "Prefix cache hit rate",
        [
            (
                "rate(vllm:prefix_cache_hits_total[5m]) / clamp_min(rate(vllm:prefix_cache_queries_total[5m]), 1e-9)",
                "hit rate",
            )
        ],
        dict(unit="percentunit", minmax=(0, 1), desc="Replaces Claude prompt caching"),
    ),
)
row("Hybrid routing and cloud (ADR-032)")
line(
    ("Calls by backend", [("sum by (backend) (rate(atlas_llm_calls_total[5m]))", "{{backend}}")], dict(unit="reqps")),
    (
        "Escalations by reason",
        [
            ("sum by (reason) (rate(atlas_escalations_total[5m]))", "{{reason}}"),
            ("sum by (reason) (rate(atlas_escalations_blocked_total[5m]))", "blocked {{reason}}"),
        ],
        dict(unit="reqps"),
    ),
    (
        "Escalation share per workload",
        [
            (
                'sum by (workload) (rate(atlas_escalations_total[15m])) / clamp_min(sum by (workload) (rate(atlas_llm_calls_total{backend="vllm"}[15m])), 1e-9)',
                "{{workload}}",
            )
        ],
        dict(unit="percentunit", minmax=(0, 1), desc="Replay: W1 35%, W2 27%, W3 10%"),
    ),
    (
        "Cloud $ per hour by workload",
        [("sum by (workload) (increase(atlas_cloud_usd_total[1h]))", "{{workload}}")],
        dict(unit="currencyUSD", desc="Halcyon hybrid plan: about $0.47/h"),
    ),
)
row("Errors and data protection")
line(
    (
        "Model call outcomes",
        [("sum by (outcome) (rate(atlas_llm_calls_total[5m]))", "{{outcome}}")],
        dict(unit="reqps"),
    ),
    (
        "Turn results",
        [("sum by (workload, result) (rate(atlas_turns_total[5m]))", "{{workload}} {{result}}")],
        dict(unit="reqps"),
    ),
    (
        "Egress redactions (personal values replaced)",
        [
            ("sum by (kind) (increase(atlas_egress_redactions_total[1h]))", "{{kind}}"),
            ("increase(atlas_egress_blocked_total[1h])", "blocked"),
        ],
        {},
    ),
)

print(
    json.dumps(
        {
            "uid": "atlas-pov",
            "title": "Atlas: Halcyon Freight IT copilot (synthetic)",
            "tags": ["atlas", "pov"],
            "timezone": "utc",
            "schemaVersion": 41,
            "refresh": "30s",
            "time": {"from": "now-3h", "to": "now"},
            "panels": [dict(p, id=i + 1) for i, p in enumerate(panels)],
        },
        indent=1,
    )
)
