"""Step 4.3: all suites on the GB10 model, 3 repeats (PM approved Phase 4 and GPU use, 2026-12-05).

Same frozen suites, exclusions, harness, prompts and scoring as the Claude baseline (scripts/baseline.py), with
ATLAS_PROVIDER=gb10 and ATLAS_LOCAL_ONLY=1, so every workload is served by the local model and no cloud call can be
made. $0. Judging is a separate step (the judged measures need the judges of record, run after the model swap).
Resumable: a suite whose results already exist is skipped. W5 refusals are handled as in the baseline driver.

Usage: python scripts/gb10_runs.py [--repeats 3] [--start 1]
"""

from __future__ import annotations

import argparse
import json
import time

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

ENV = {"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}
SUITES = ("w2", "w4", "w1", "w3", "w5")  # batches first, as in the baseline


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def run_suite(run_id: str, suite: str) -> None:
    d = harness.RUNS / run_id
    if (d / f"{suite}.jsonl").exists() and (d / f"run-{suite}.json").exists():
        log(f"{run_id} {suite}: already done, skipped")
        return
    items = runner._items(suite, "test")
    rows, summaries, todo, t0 = [], [], items, time.monotonic()
    for attempt in range(11 if suite == "w5" else 1):
        guard = RunGuard(f"eval-{run_id}-{suite}-{attempt}", 1.0)  # local: $0; the guard still halts on errors
        h = harness.Harness(Gateway(config.load(ENV), run=guard), runner._retriever())
        fn = {"w2": h.w2_batch, "w4": h.w4_batch}.get(suite) or getattr(h, suite)
        out = fn(todo)
        summaries.append(guard.summary())
        if suite == "w5" and guard.halted and guard.halted.startswith("Refused"):
            done = [r for r in out if r.get("error") != "RunHalted"]
            rows += done
            todo = todo[len(done) :]
            log(f"{run_id} w5: halted on a refusal ({guard.halted}); resuming {len(todo)} items")
            if not todo:
                break
            continue
        rows += out
        break
    p = harness.save(run_id, suite, rows)
    meta = summaries if len(summaries) > 1 else summaries[0]
    (p.parent / f"run-{suite}.json").write_text(
        json.dumps({"guard": meta, "wall_s": round(time.monotonic() - t0)}, indent=1)
    )
    errs = sum(1 for r in rows if r.get("error"))
    log(
        f"{run_id} {suite}: {len(rows)}/{len(items)} results, {errs} errors, {round(time.monotonic() - t0)} s; "
        f"halted={summaries[-1].get('halted')}"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--prefix", default="gb10", help="run id prefix, e.g. gb10-fix for the step 4.4 re-test")
    ap.add_argument("--suites", nargs="+", default=list(SUITES))
    a = ap.parse_args()
    assert config.load(ENV).local_only
    for rep in range(a.start, a.repeats + 1):
        run_id = f"{a.prefix}-r{rep}"
        log(f"=== {run_id} ===")
        for suite in a.suites:
            run_suite(run_id, suite)
    log("GB10 runs done; next: judging with the judges of record")


if __name__ == "__main__":
    main()
