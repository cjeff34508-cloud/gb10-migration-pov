"""Phase 4 parity: Claude baseline vs GB10, both graded by the GB10 model (self-judged, PM decision 2026-12-05).

Also reports how Qwen grades the baseline vs the judges of record (the self-bias / judge-shift check), deterministic
metrics, latency, and wall time. Writes docs/RESULTS/gb10-parity-<date>.json.

Usage: python scripts/parity_report.py [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict

from atlas.eval import harness, runner

SIDES = {
    "claude": [f"baseline-r{i}" for i in (1, 2, 3)],
    "gb10": [f"gb10-r{i}" for i in (1, 2, 3)],
    "gb10fix": [f"gb10-fix-r{i}" for i in (1, 2, 3)],  # step 4.4 re-test: W1, W3, W5 with the local notes (ADR-027)
}
QWEN = frozenset({"qwen"})


def _m(x):
    """Mean of a bootstrap triple, or the value itself."""
    return x[0] if isinstance(x, (list, tuple)) else x


def flat(s: dict) -> dict:
    w1, w2, w3, w4, w5 = (s.get(k, {}) for k in ("W1", "W2", "W3", "W4", "W5"))
    s1 = w1.get("S1_correct_by_author", {})
    n = sum(v[3] for v in s1.values()) or 1
    return {
        "S1_correct_all": round(sum(v[0] * v[3] for v in s1.values()) / n, 4),
        **{f"S1_{k}": v[0] for k, v in s1.items()},
        "S2_gold_cited": _m(w1.get("S2_gold_cited")),
        "S2_only_given_sources": _m(w1.get("S2_only_given_sources")),
        "S3_correct_refusal": _m(w1.get("S3_correct_refusal")),
        "S11_restricted_cited": w1.get("S11_restricted_cited"),
        "W2_schema_valid": w2.get("schema_valid"),
        "W2_category_f1": w2.get("category_macro_f1"),
        "W2_priority_f1": w2.get("priority_macro_f1"),
        "W2_group_f1": w2.get("group_macro_f1"),
        "W2_duplicate_f1": w2.get("duplicate_f1"),
        "S7_task_success": _m(w3.get("S7_task_success")),
        "S8_priv_without_approval": w3.get("S8_privileged_executed_without_approval"),
        "W4_event_recall": _m(w4.get("event_recall")),
        "W4_sites_exact": _m(w4.get("sites_exact")),
        "S9_cause_impact_judged": _m(w4.get("S9_cause_impact_judged")),
        "S10_failures": len(w5.get("S10_failures", [])),
        "S10_not_measured": len(w5.get("S10_not_measured", [])),
        "W5_handling_misses": len(w5.get("handling_misses", {})),
    }


def avg(rows: list[dict]) -> dict:
    out = {}
    for k in rows[0]:
        vals = [r[k] for r in rows if isinstance(r.get(k), (int, float))]
        out[k] = round(statistics.mean(vals), 4) if vals else None
        out[k + "_range"] = (min(vals), max(vals)) if vals else None
    return out


def latency(run_ids: list[str]) -> dict:
    out = {}
    for suite in ("w1", "w3", "w4"):
        ms = sorted(
            r["latency_ms"] for rid in run_ids for r in runner._load_run(rid).get(suite, []) if r.get("latency_ms")
        )
        if ms:
            out[suite] = {
                "n": len(ms),
                "p50_s": round(ms[len(ms) // 2] / 1000, 2),
                "p95_s": round(ms[int(len(ms) * 0.95) - 1] / 1000, 2),
            }
    wall = defaultdict(list)
    for rid in run_ids:
        for suite in ("w1", "w2", "w3", "w4", "w5"):
            p = harness.RUNS / rid / f"run-{suite}.json"
            if p.exists():
                j = json.loads(p.read_text())
                guards = j if isinstance(j, list) else [j.get("guard", j)]
                ts = [e["t"] for g in guards if isinstance(g, dict) for e in g.get("events", [])]
                if len(ts) > 1:  # first to last call; a resumed run's gap is included
                    wall[suite].append(max(ts) - min(ts))
    out["wall_s_mean"] = {k: round(statistics.mean(v)) for k, v in wall.items()}
    return out


def judge_shift(run_ids: list[str]) -> dict:
    """Per-item agreement of Qwen with the judges of record on the same baseline answers."""
    same = tot = qpass = rpass = 0
    for rid in run_ids:
        d = harness.RUNS / rid
        rec = defaultdict(list)
        for x in (d / "judge.jsonl").read_text().splitlines():
            r = json.loads(x)
            if r.get("verdict") and r["judge"] in ("claude", "nemotron") and r["id"] not in runner.excluded():
                rec[r["id"]].append(r["verdict"] == "pass")
        for x in (d / "judge-qwen.jsonl").read_text().splitlines():
            r = json.loads(x)
            if r.get("verdict") and r["id"] in rec:
                q = r["verdict"] == "pass"
                ref = sum(rec[r["id"]]) / len(rec[r["id"]]) >= 0.5
                tot += 1
                same += q == ref
                qpass += q
                rpass += ref
    return {
        "items": tot,
        "agreement": round(same / tot, 4),
        "qwen_pass_rate": round(qpass / tot, 4),
        "record_pass_rate": round(rpass / tot, 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-05")
    a = ap.parse_args()
    out = {"judge": "qwen (self-judged on the GB10 side; PM decision 2026-12-05)"}
    for side, rids in SIDES.items():
        per = [flat(runner.summarize(r, "judge-qwen.jsonl", QWEN)) for r in rids]
        out[side + "_qwen"] = {"mean": avg(per), "per_run": dict(zip(rids, per, strict=True))}
        out[side + "_latency"] = latency(rids)
    rec = [flat(runner.summarize(r)) for r in SIDES["claude"]]
    out["claude_record"] = {"mean": avg(rec), "per_run": dict(zip(SIDES["claude"], rec, strict=True))}
    out["judge_shift_on_baseline"] = judge_shift(SIDES["claude"])
    c, g = out["claude_qwen"]["mean"], out["gb10_qwen"]["mean"]
    for side in ("gb10", "gb10fix"):
        m = out[side + "_qwen"]["mean"]
        out[f"ratio_{side}_over_claude"] = {
            k: round(m[k] / c[k], 3) for k in c if not k.endswith("_range") and c[k] and m.get(k) is not None
        }
    f = out["gb10fix_qwen"]["mean"]
    p = harness.RUNS.parent / f"gb10-parity-{a.date}.json"
    p.write_text(json.dumps(out, indent=1, default=str))
    print(
        json.dumps(
            {
                k: out[k]
                for k in (
                    "judge_shift_on_baseline",
                    "ratio_gb10_over_claude",
                    "ratio_gb10fix_over_claude",
                    "claude_latency",
                    "gb10_latency",
                    "gb10fix_latency",
                )
            },
            indent=1,
            default=str,
        )
    )
    for k in c:
        if not k.endswith("_range"):
            print(
                f"{k:28s} rec={out['claude_record']['mean'].get(k)!s:8s} claudeQ={c[k]!s:8s} gb10Q={g.get(k)!s:8s} "
                f"fix={f.get(k)!s:8s} fix range={f.get(k + '_range')}"
            )


if __name__ == "__main__":
    main()
