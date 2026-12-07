"""Step 6.1: cost model S13 ($0, no model is called). Every input traces to a result file in docs/RESULTS.

Cloud cost = measured $ per item (Claude baseline, 3 repeats; hybrid replay and live check) x the charter's load
profile (charter §4). On-prem = nodes x (unit + infrastructure) + measured power, over 3 years. Hardware prices are
the charter's stated assumptions (§5b), not quotes; staff time, support contracts, rack, network and software are
excluded from both sides and listed in the report.

Usage: PYTHONPATH=. python scripts/cost_model.py [--date 2026-12-07]
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "docs/RESULTS"
RUNS = RES / "runs"

# charter §4 load profile; W1 is counted in turns (1,800 conversations x 2.2 turns)
DAILY = {"w1": 3960, "w2": 600, "w3": 150}
W4_PER_MONTH = 13  # ~3 incidents a week
DAYS = 30
MONTHS = 36
# charter §5b assumptions (not quotes)
UNIT_USD, INFRA, KWH_USD = 8000.0, 0.15, 0.12
REST_OF_BOX_W = 40.0  # stated allowance: CPU, memory, storage, NIC, fans (no whole-box sensor on this unit)
PSU_W = 240.0  # worst case for the power sensitivity: the external power supply's rating
W1_CHARTER_TURN_USD = 60.2 / 3960  # charter §5b assumption per W1 turn, with conversation history (ADR-007)


def baseline_per_item() -> dict:
    out = {}
    for s in ("w1", "w2", "w3", "w4"):
        per = []
        for r in (1, 2, 3):
            rows = [json.loads(x) for x in (RUNS / f"baseline-r{r}" / f"{s}.jsonl").read_text().splitlines()]
            per.append(sum(x.get("usd") or 0 for x in rows) / len(rows))
        out[s] = statistics.mean(per)
    return out


def monthly_all_claude(per: dict, w1_turn: float | None = None) -> dict:
    m = {s: (w1_turn if s == "w1" and w1_turn else per[s]) * DAILY[s] * DAYS for s in DAILY}
    m["w4"] = per["w4"] * W4_PER_MONTH
    return {k: round(v, 2) for k, v in m.items()} | {"total": round(sum(m.values()), 2)}


def power(date: str) -> dict:
    p = RES / f"power-{date}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def node_power_usd(watts: float, nodes: int) -> float:
    return watts * nodes * 24 * 365 * 3 / 1000 * KWH_USD


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-07")
    a = ap.parse_args()
    per = baseline_per_item()
    claude = monthly_all_claude(per)
    claude_charter_w1 = monthly_all_claude(per, W1_CHARTER_TURN_USD)

    replay = json.loads((RES / "hybrid-replay-adr036-2026-12-07.json").read_text())["cloud_usd_per_month"]
    live = json.loads((RES / "hybrid-live-2026-12-07.json").read_text())
    live_m = {
        "w1": live["w1"]["cloud_usd"] / live["w1"]["items"] * DAILY["w1"] * DAYS,
        "w2": 0.0,  # ADR-036: W2 escalates only on invalid output (none in the live check)
        "w3": live["w3"]["cloud_usd"] / live["w3"]["items"] * DAILY["w3"] * DAYS,
        "w4": replay["w4"]["usd_per_month"],
    }
    hybrid = {
        "replay": round(replay["total"], 2),
        "live": round(sum(live_m.values()), 2),
        "live_by_workload": {k: round(v, 2) for k, v in live_m.items()},
        # W1 escalations priced at the charter's per-turn assumption instead of the measured single-turn cost
        "replay_charter_w1": round(
            replay["total"]
            - replay["w1"]["usd_per_month"]
            + replay["w1"]["usd_per_month"] * W1_CHARTER_TURN_USD / per["w1"],
            2,
        ),
    }

    pw = power(a.date)
    gpu_w = pw.get("gpu_w", {})
    box_w = round(gpu_w.get("peak", 0) + REST_OF_BOX_W, 1) if gpu_w else None
    scen = []
    for name, nodes, cloud_m, note in (
        ("All-Claude (today), measured", 0, claude["total"], "baseline $/item x profile"),
        ("All-Claude, charter W1 turn cost", 0, claude_charter_w1["total"], "W1 turns with history (assumption)"),
        ("Hybrid on 5 nodes (ADR-031: 8 s full answers, N+1)", 5, hybrid["replay"], "replay"),
        ("Hybrid on 5 nodes, live escalation rates", 5, hybrid["live"], "live check"),
        ("Hybrid on 2 nodes (first token <= 2 s, N+1)", 2, hybrid["replay"], "replay"),
        ("Hybrid on 1 node (no spare; PoV box)", 1, hybrid["replay"], "replay"),
        ("Local except W4 on 5 nodes (LOCAL_ONLY for W1-W3; W1 at 0.77 of Claude)", 5, claude["w4"], "W4 only"),
        ("Local except W4 on 2 nodes", 2, claude["w4"], "W4 only"),
        ("Hybrid on 5 nodes, charter W1 turn cost", 5, hybrid["replay_charter_w1"], "compare with row 2"),
    ):
        hw = nodes * UNIT_USD * (1 + INFRA)
        pwr = node_power_usd(box_w, nodes) if box_w else 0.0
        pwr_worst = node_power_usd(PSU_W, nodes)
        total = hw + pwr + cloud_m * MONTHS
        scen.append(
            {
                "scenario": name,
                "nodes": nodes,
                "cloud_usd_per_month": round(cloud_m, 2),
                "basis": note,
                "hardware_usd": round(hw),
                "power_3y_usd": round(pwr),
                "power_3y_usd_worst": round(pwr_worst),
                "cloud_3y_usd": round(cloud_m * MONTHS),
                "total_3y_usd": round(total),
            }
        )
    for s in scen:
        ref = claude_charter_w1["total"] if "charter" in s["scenario"] else claude["total"]
        saving = ref - s["cloud_usd_per_month"] - s["power_3y_usd"] / MONTHS
        s["break_even_months"] = round(s["hardware_usd"] / saving, 1) if s["nodes"] and saving > 0 else None

    out = {
        "inputs": {
            "baseline_usd_per_item": {k: round(v, 6) for k, v in per.items()},
            "load_profile_per_day": DAILY | {"w4_per_month": W4_PER_MONTH},
            "assumptions": {
                "unit_usd": UNIT_USD,
                "infra_pct": INFRA,
                "usd_per_kwh": KWH_USD,
                "rest_of_box_w": REST_OF_BOX_W,
                "psu_w_worst_case": PSU_W,
                "months": MONTHS,
                "w1_charter_turn_usd": round(W1_CHARTER_TURN_USD, 5),
            },
            "power_measured": pw,
            "box_w_used": box_w,
        },
        "all_claude_per_month": claude,
        "all_claude_per_month_charter_w1": claude_charter_w1,
        "hybrid_cloud_per_month": hybrid,
        "scenarios_3y": scen,
    }
    p = RES / f"cost-model-{a.date}.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
