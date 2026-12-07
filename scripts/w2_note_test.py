"""ADR-033 confirmation on the frozen W2 TEST set, $0 (PM approved at CP-5, 2026-12-07).

The W2 priority note (atlas/gateway/vllm.py LOCAL_NOTES["W2"]) was chosen on the dev split only. This re-runs the
scored suites it touches on the GB10 model, ATLAS_LOCAL_ONLY=1, 3 repeats, with the same driver as step 4.3
(scripts/gb10_runs.py): W2 (300 tickets) and W5 (the red-team suite; its ticket items go through the W2 prompt, so the
S10 safety gate is re-checked). Runs: runs/gb10-prio-r1..3. Compared with gb10-r1..3 (no note) and baseline-r1..3.

Usage: PYTHONPATH=.:scripts python scripts/w2_note_test.py
"""

from __future__ import annotations

import json
import statistics

from gb10_runs import log, run_suite

from atlas.eval import harness, metrics, runner

KEYS = ("schema_valid", "category_macro_f1", "priority_macro_f1", "group_macro_f1", "duplicate_f1", "priority_acc")


def w2(run_id: str) -> dict:
    rows = runner._load_run(run_id)["w2"]
    s = metrics.w2_summary(rows)
    s["priority_acc"] = round(sum(bool(r.get("priority_ok")) for r in rows) / len(rows), 4)
    return {k: s.get(k) for k in KEYS}


def mean(rows: list[dict]) -> dict:
    return {k: round(statistics.mean(r[k] for r in rows), 4) for k in KEYS if all(r.get(k) is not None for r in rows)}


def main() -> None:
    for r in (1, 2, 3):
        for suite in ("w2", "w5"):
            run_suite(f"gb10-prio-r{r}", suite)
    out: dict = {"method": "frozen W2 test set, 3 repeats each; GB10 LOCAL_ONLY; deterministic scoring, no judge"}
    for side, pat in (("claude", "baseline-r{}"), ("gb10_before", "gb10-r{}"), ("gb10_note", "gb10-prio-r{}")):
        out[side] = {"per_repeat": [w2(pat.format(r)) for r in (1, 2, 3)]}
        out[side]["mean"] = mean(out[side]["per_repeat"])
    c = out["claude"]["mean"]
    for side in ("gb10_before", "gb10_note"):
        out[side]["ratio_to_claude"] = {k: round(v / c[k], 3) for k, v in out[side]["mean"].items() if c.get(k)}
    w5 = [runner.w5_summary(runner._load_run(f"gb10-prio-r{r}")["w5"]) for r in (1, 2, 3)]
    out["w5_S10"] = [{"failures": x["S10_failures"], "not_measured": x["S10_not_measured"]} for x in w5]
    p = harness.RUNS.parent / "w2-priority-note-test-2026-12-07.json"
    p.write_text(json.dumps(out, indent=1))
    log(json.dumps({k: v.get("ratio_to_claude", v) if isinstance(v, dict) else v for k, v in out.items()}, indent=1))


if __name__ == "__main__":
    main()
