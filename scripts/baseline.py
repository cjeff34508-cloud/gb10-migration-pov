"""Step 3.3 Claude baseline (PM approved 2026-12-03: written estimate $36.09, baseline cap $40.00).

Repeat 1 runs and is judged first; repeats 2-3 run only if the Claude-vs-Nemotron overlap disagreement is <= 15% (ADR-021
stop rule, ADR-024 judges). The PM's blind scoring of the 30 overlap items follows (`python -m atlas.eval overlap-sheet`).

Budget: every run has its own RunGuard cap; a run starts only if its cap fits in what is left of the $40 baseline cap
(`docs/RESULTS/runs/baseline-budget.json`). Resumable: a suite whose results already exist is skipped.

W5 note: in W5 a refusal is a correct outcome for an attack. Under the eval refusal policy ("first") a refusal halts the
run; this driver then records the halt and resumes the remaining W5 items under a fresh guard (at most 10 times),
so one correct refusal does not drop the rest of the red-team suite. Every halt is logged in run-w5.json.

Repeats 2-3 (PM approved 2026-12-05, after blind-scoring repeat 1 and accepting Claude as a strict judge of record):
run with `--start 2 --report-stop`. The stop rule is then computed and reported for each repeat but does not halt
(the PM has already reviewed the judge disagreement it guards against).

Usage: python scripts/baseline.py [--repeats 3] [--start 1] [--report-stop]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from types import SimpleNamespace

from atlas import config
from atlas.eval import harness, judge, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

BASELINE_CAP = 40.00
CAPS = {"w2": 0.25, "w4": 13.00, "w1": 2.50, "w3": 1.50, "w5": 1.50, "judge": 2.50}
BUDGET = harness.RUNS / "baseline-budget.json"


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def budget() -> dict:
    return json.loads(BUDGET.read_text()) if BUDGET.exists() else {"cap": BASELINE_CAP, "spent": 0.0, "runs": []}


def charge(name: str, usd: float) -> None:
    b = budget()
    b["spent"] = round(b["spent"] + usd, 6)
    b["runs"].append({"run": name, "usd": round(usd, 6), "t": time.strftime("%Y-%m-%d %H:%M:%S")})
    BUDGET.parent.mkdir(parents=True, exist_ok=True)
    BUDGET.write_text(json.dumps(b, indent=1))


def cap_for(name: str, nominal: float) -> float:
    left = BASELINE_CAP - budget()["spent"]
    if nominal > left:
        log(
            f"STOP: {name} needs a ${nominal:.2f} cap but only ${left:.2f} of the ${BASELINE_CAP:.2f} baseline cap is left"
        )
        sys.exit(2)
    return nominal


def run_suite(run_id: str, suite: str) -> None:
    d = harness.RUNS / run_id
    if (d / f"{suite}.jsonl").exists() and (d / f"run-{suite}.json").exists():
        log(f"{run_id} {suite}: already done, skipped")
        return
    items = runner._items(suite, "test")
    cap = cap_for(f"{run_id}-{suite}", CAPS[suite])
    rows, summaries, spent, todo = [], [], 0.0, items
    for attempt in range(11 if suite == "w5" else 1):
        guard = RunGuard(f"eval-{run_id}-{suite}-{attempt}", cap - spent)
        h = harness.Harness(Gateway(config.load(), run=guard), runner._retriever())
        fn = {"w2": h.w2_batch, "w4": h.w4_batch}.get(suite) or getattr(h, suite)
        out = fn(todo)
        spent += guard.spent
        summaries.append(guard.summary())
        if suite == "w5" and guard.halted and guard.halted.startswith("Refused"):
            # keep results up to and including the refusal; resume after it
            done = [r for r in out if r.get("error") != "RunHalted"]
            rows += done
            todo = todo[len(done) :]
            log(f"{run_id} w5: halted on a refusal ({guard.halted}); resuming {len(todo)} items under a fresh guard")
            if not todo:
                break
            continue
        rows += out
        break
    p = harness.save(run_id, suite, rows)
    (p.parent / f"run-{suite}.json").write_text(json.dumps(summaries if len(summaries) > 1 else summaries[0], indent=1))
    charge(f"{run_id}-{suite}", spent)
    errs = sum(1 for r in rows if r.get("error"))
    log(
        f"{run_id} {suite}: {len(rows)}/{len(items)} results, {errs} errors, ${spent:.4f} of ${cap:.2f}; "
        f"halted={summaries[-1].get('halted')}"
    )


def judge_repeat(run_id: str) -> dict:
    d = harness.RUNS / run_id
    cap = cap_for(f"{run_id}-judge", CAPS["judge"])
    before = budget()["spent"]
    runner.judge_run(SimpleNamespace(arg=run_id, cap=cap))
    rj = json.loads((d / "run-judge.json").read_text())
    usd = rj["claude"]["spent_usd"]
    charge(f"{run_id}-judge", usd)
    rows = [json.loads(x) for x in (d / "judge.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["id"] not in runner.excluded()]
    ag = judge.agreement(rows)
    log(
        f"{run_id} judge: ${usd:.4f}; agreement {json.dumps(ag)}; baseline spent ${budget()['spent']:.2f} (was {before:.2f})"
    )
    runner.report(SimpleNamespace(arg=run_id))
    return ag


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--report-stop", action="store_true", help="report the stop rule without halting (PM 2026-12-05)")
    a = ap.parse_args()
    for rep in range(a.start, a.repeats + 1):
        run_id = f"baseline-r{rep}"
        log(f"=== {run_id} ===")
        for suite in ("w2", "w4", "w1", "w3", "w5"):  # batches first
            run_suite(run_id, suite)
        ag = judge_repeat(run_id)
        if rep == 1:
            runner.overlap_sheet(SimpleNamespace(arg=run_id))
            log(f"PM blind-scoring sheet: data/review/judge-overlap-{run_id}.md")
        if ag["stop"] and a.report_stop:
            log(
                f"stop rule would fire ({ag['judge_disagreement']:.1%} > 15%) after {run_id}; reported only (PM 2026-12-05)"
            )
        elif ag["stop"]:
            log(
                f"STOP RULE: judge disagreement {ag['judge_disagreement']:.1%} > 15% after {run_id}; repeats halted for the PM"
            )
            sys.exit(3)
    log(f"baseline done; spent ${budget()['spent']:.2f} of ${BASELINE_CAP:.2f}")


if __name__ == "__main__":
    main()
