"""Phase 4 judging (PM decision 2026-12-05: the GB10 model judges, $0; labelled self-judged).

1. Qwen grades every judged result of the three Claude baseline repeats AND the three GB10 repeats with the same
   rubric (atlas/eval/judge.py), so the cloud-vs-GB10 comparison uses one judge on both sides. Rows go to
   `judge-qwen.jsonl` in each run folder; the frozen baseline `judge.jsonl` (Claude + Nemotron) is never touched.
2. Flash-Lite, the free check judge, re-judges in the GB10 runs the same items it checked in the baseline (the
   Nemotron-assigned items plus the overlap), into the GB10 run's `judge.jsonl`.
Resumable: (id, judge) pairs already judged are skipped. Runs with the GB10 model up; nothing else may use the GPU.

Usage: python scripts/qwen_judge.py [--runs baseline-r1 ... gb10-r3] [--workers 8] [--no-check]
"""

from __future__ import annotations

import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from atlas import config
from atlas.eval import harness, judge, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

RUNS = [f"baseline-r{i}" for i in (1, 2, 3)] + [f"gb10-r{i}" for i in (1, 2, 3)]
ENV = {"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}


def items() -> dict[str, dict]:
    return {it["id"]: it for s in ("w1", "w3", "w4", "w5") for it in runner._items(s, "test")}


def qwen(run_id: str, its: dict, workers: int) -> None:
    path = harness.RUNS / run_id / "judge-qwen.jsonl"
    old = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    good = [r for r in old if r.get("verdict")]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in good))
    done = {r["id"] for r in good}
    todo = [r for rows in runner._load_run(run_id).values() for r in rows if r.get("judge") and r["id"] not in done]
    gw = Gateway(config.load(ENV), run=RunGuard(f"eval-{run_id}-judge-qwen", 1.0, max_consecutive_errors=10))
    lock = threading.Lock()

    def one(r):
        base = {"id": r["id"], "suite": r["suite"], "judge": "qwen"}
        try:
            resp = gw.complete(judge.request(its[r["id"]], r, "qwen"))
            row = {**base, **resp.data, "model": resp.model}
        except Exception as e:  # noqa: BLE001 - recorded per item
            row = {**base, "verdict": None, "error": type(e).__name__, "detail": str(e)[:200]}
        with lock, path.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    with ThreadPoolExecutor(workers) as ex:
        rows = list(ex.map(one, todo))
    errs = sum(1 for r in rows if not r.get("verdict"))
    print(f"{run_id} qwen: judged {len(rows)} (skipped {len(done)} done), errors {errs}", flush=True)


def check(run_id: str, its: dict) -> None:
    path = harness.RUNS / run_id / "judge.jsonl"
    old = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    good = [r for r in old if r.get("verdict")]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in good))
    res = [r for rows in runner._load_run(run_id).values() for r in rows]

    def sink(row):
        with path.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    guard = RunGuard(f"eval-{run_id}-judge-flash-lite", 0.50)
    gw = Gateway(config.load({"ATLAS_PROVIDER": "claude"}), run=guard)  # Flash-Lite is a cloud call (free tier)
    judge.run(gw, its, res, only="flash-lite", done={(r["id"], r["judge"]) for r in good}, sink=sink)
    print(f"{run_id} flash-lite check: list-price ${guard.spent:.4f}; halted={guard.halted}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", default=RUNS)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--no-check", action="store_true")
    a = ap.parse_args()
    its = items()
    for run_id in a.runs:
        qwen(run_id, its, a.workers)
        if run_id.startswith("gb10") and not a.no_check:
            check(run_id, its)


if __name__ == "__main__":
    main()
