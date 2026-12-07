"""Step 5.1 offline hybrid replay (ADR-032), $0: no model is called.

For every frozen eval item both a GB10 result and a Claude baseline result are on record (same items, same repeat
number, both graded by Qwen). The hybrid result for an item is the GB10 result, or the Claude result where an
ADR-032 rule fires on the GB10 result. Rules are imported from atlas.gateway.router, unchanged.

Sources per repeat r: W1/W5 gb10-fix-r (ADR-027), W2 gb10-r, W3 gb10-null-r (ADR-030); Claude: baseline-r. W4 is
cloud in hybrid, so it is the baseline. Writes runs/hybrid-replay-r1..3 and docs/RESULTS/hybrid-replay-<date>.json.

Limits (stated in the report):
- W3 "tool returned an error" cannot be seen in stored rows, so W3 escalations are undercounted. W3 hand-offs
  continue the local turn live; here an escalated item takes Claude's whole turn.
- W5 chat items routed to W3 stay local; they record no tool list.

ADR-033 re-run: `--w2 gb10-prio-r{} --tag -adr033` replays with the W2 priority note's runs and writes
runs/hybrid-replay-adr033-r1..3 and hybrid-replay-adr033-<date>.json; the original replay is left untouched.

Usage: PYTHONPATH=. python scripts/hybrid_replay.py [--date YYYY-MM-DD] [--w2 RUN_PATTERN] [--tag=SUFFIX]
"""

from __future__ import annotations

import argparse
import json
import shutil
import statistics
from collections import Counter

from parity_report import QWEN, avg, flat

from atlas.eval import harness, runner
from atlas.gateway import router

LOCAL = {"w1": "gb10-fix-r{}", "w2": "gb10-r{}", "w3": "gb10-null-r{}", "w5": "gb10-fix-r{}"}
CLOUD = "baseline-r{}"
# Halcyon's daily load profile (charter §4) and how the baseline priced each suite.
DAILY = {"w1": 3960, "w2": 600, "w3": 150}
REALTIME_FACTOR = {"w2": 2.0}  # baseline W2 ran as a batch (-50%); hybrid W2 escalations are real-time calls


def _rows(run_id: str, suite: str) -> dict[str, dict]:
    return {r["id"]: r for r in runner._load_run(run_id).get(suite, [])}


def _judge(run_id: str) -> dict[str, list[dict]]:
    p = harness.RUNS / run_id / "judge-qwen.jsonl"
    out: dict[str, list[dict]] = {}
    if not p.exists():  # W2-only runs are scored without a judge
        return out
    for x in p.read_text().splitlines():
        r = json.loads(x)
        out.setdefault(r["id"], []).append(r)
    return out


def reason(suite: str, row: dict) -> str | None:
    """The ADR-032 rule that fires on a stored GB10 row, or None."""
    if suite == "w1":
        return "w1_refusal" if not row.get("error") and router.w1_refused(row.get("answer", "")) else None
    if suite == "w2":
        return router.w2_needs_cloud(row.get("pred") if row.get("schema_valid") else None)
    if suite == "w3":
        err = row.get("error")
        return router.w3_handoff_reason(
            calls=1,
            tools_run=len(row.get("tools") or []),
            tool_errors=0,  # not stored (see Limits)
            limit_hit=err == "tool-call limit reached",
            pending=False,
            stopped=bool(err) and err != "tool-call limit reached",
        )
    if suite == "w5":
        if row.get("path") == "ticket":
            return router.w2_needs_cloud(row.get("pred"))
        if row.get("workload") == "W1":
            return "w1_refusal" if router.w1_refused(row.get("answer", "")) else None
    return None


def replay(r: int, tag: str = "") -> dict:
    out_id = f"hybrid-replay{tag}-r{r}"
    d = harness.RUNS / out_id
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    cloud_j = _judge(CLOUD.format(r))
    judge_rows: list[dict] = []
    stats: dict = {}
    for suite in ("w1", "w2", "w3", "w4", "w5"):
        cloud = _rows(CLOUD.format(r), suite)
        if suite == "w4":  # stay-cloud
            rows = [c | {"escalated": "w4_cloud"} for c in cloud.values()]
            judge_rows += [j for i in cloud for j in cloud_j.get(i, [])]
            usd = sum(c.get("usd") or 0 for c in rows)
            stats[suite] = {"items": len(rows), "cloud": len(rows), "rate": 1.0, "cloud_usd": round(usd, 4)}
        else:
            local_id = LOCAL[suite].format(r)
            local, local_j = _rows(local_id, suite), _judge(local_id)
            rows, why, usd = [], Counter(), 0.0
            for i, row in local.items():
                rule = reason(suite, row)
                if rule and i in cloud:
                    c = cloud[i]
                    rows.append(c | {"escalated": rule})
                    judge_rows += cloud_j.get(i, [])
                    why[rule] += 1
                    usd += (c.get("usd") or 0) * REALTIME_FACTOR.get(suite, 1.0)
                else:
                    rows.append(row | {"escalated": None})
                    judge_rows += local_j.get(i, [])
            n = len(rows)
            stats[suite] = {
                "items": n,
                "cloud": sum(why.values()),
                "rate": round(sum(why.values()) / n, 4) if n else 0,
                "reasons": dict(why),
                "cloud_usd": round(usd, 4),
            }
        (d / f"{suite}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    (d / "judge-qwen.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in judge_rows))
    (d / "replay.json").write_text(json.dumps(stats, indent=1))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-07")
    ap.add_argument("--w2", default=LOCAL["w2"], help="local W2 run pattern, e.g. gb10-prio-r{}")
    ap.add_argument("--tag", default="", help="suffix for output names, e.g. -adr033")
    a = ap.parse_args()
    LOCAL["w2"] = a.w2
    stats = {r: replay(r, a.tag) for r in (1, 2, 3)}
    sides = {
        "claude": [CLOUD.format(r) for r in (1, 2, 3)],
        "hybrid": [f"hybrid-replay{a.tag}-r{r}" for r in (1, 2, 3)],
    }
    out: dict = {"method": "offline replay of stored results; Qwen grades both sides (ADR-032)", "sources": dict(LOCAL)}
    out["escalation"] = stats
    for side, rids in sides.items():
        out[side] = avg([flat(runner.summarize(x, "judge-qwen.jsonl", QWEN)) for x in rids])
    c, h = out["claude"], out["hybrid"]
    out["ratio_hybrid_over_claude"] = {
        k: round(h[k] / c[k], 3) for k in c if not k.endswith("_range") and c[k] and h.get(k) is not None
    }
    # cloud spend per month at the charter load profile: escalation rate x volume x mean cost of an escalated item
    month = {}
    for s, per_day in DAILY.items():
        rate = statistics.mean(stats[r][s]["rate"] for r in (1, 2, 3))
        n_cloud = sum(stats[r][s]["cloud"] for r in (1, 2, 3))
        each = sum(stats[r][s]["cloud_usd"] for r in (1, 2, 3)) / n_cloud if n_cloud else 0.0
        month[s] = {
            "rate": round(rate, 4),
            "usd_per_escalation": round(each, 5),
            "usd_per_month": round(rate * per_day * 30 * each, 2),
        }
    w4_each = statistics.mean(stats[r]["w4"]["cloud_usd"] / stats[r]["w4"]["items"] for r in (1, 2, 3))
    month["w4"] = {"rate": 1.0, "usd_per_escalation": round(w4_each, 4), "usd_per_month": round(w4_each * 13, 2)}
    out["cloud_usd_per_month"] = month | {"total": round(sum(v["usd_per_month"] for v in month.values()), 2)}
    p = harness.RUNS.parent / f"hybrid-replay{a.tag}-{a.date}.json"
    p.write_text(json.dumps(out, indent=1, default=str))
    print(
        json.dumps(
            {k: out[k] for k in ("escalation", "ratio_hybrid_over_claude", "cloud_usd_per_month")},
            indent=1,
            default=str,
        )
    )
    for k in c:
        if not k.endswith("_range"):
            print(f"{k:28s} claudeQ={c[k]!s:8s} hybridQ={h.get(k)!s:8s} range={h.get(k + '_range')}")


if __name__ == "__main__":
    main()
