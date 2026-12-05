"""Step 3.4 / G.2: two-vendor W2 triage bake-off (PM approved 2026-12-05; free tier, ~$0 actual).

The frozen W2 test suite (315 tickets) x 3 repeats on each Gemini model, through the same gateway, prompt, schema
and scoring as the Claude Haiku baseline (repeats in runs/baseline-r1..r3/w2.jsonl). Synchronous calls (the
Gemini batch API is not used), so latency is measured. Egress redaction is off, as in the Claude baseline (synthetic
data; free-tier terms accepted in ADR-009). Cost is tracked at paid list prices in the Gemini ledger (cap $10), even
though the free tier bills $0. Resumable: a (model, repeat) whose results exist is skipped.

Usage: python scripts/bakeoff_w2.py [--models gemini-3.5-flash-lite gemini-3.8-flash] [--repeats 3]
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
from types import SimpleNamespace

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

CAP_PER_RUN = 1.00  # list-price worst case per 315-ticket run is well under this
SHORT = {"gemini-3.5-flash-lite": "flash-lite", "gemini-3.8-flash": "flash"}


def run(model: str, rep: int) -> str:
    run_id = f"bakeoff-w2-{SHORT[model]}-r{rep}"
    d = harness.RUNS / run_id
    if (d / "w2.jsonl").exists():
        print(f"{run_id}: already done, skipped", flush=True)
        return run_id
    guard = RunGuard(f"eval-{run_id}", CAP_PER_RUN, max_consecutive_errors=5)
    h = harness.Harness(
        Gateway(config.load({"ATLAS_PROVIDER": "claude", "ATLAS_EGRESS_REDACT": "0"}), run=guard), runner._retriever()
    )
    items = runner._items("w2", "test")
    reqs, by_id = h.w2_requests(items)
    out, t_start = [], time.monotonic()
    for q in reqs:
        q = dataclasses.replace(q, model_override=model)
        t0 = time.monotonic()
        try:
            r = h.gw.complete(q)
            out.append(h.score_w2(by_id[q.custom_id], r.data, r, t0) | {"model": model})
        except Exception as e:  # noqa: BLE001 - recorded per item
            out.append(h._base(by_id[q.custom_id]) | {"error": type(e).__name__, "schema_valid": False, "model": model})
        if guard.halted:
            print(f"{run_id}: halted ({guard.halted}) after {len(out)} items", flush=True)
            break
    harness.save(run_id, "w2", out)
    (d / "run-w2.json").write_text(
        json.dumps(guard.summary() | {"wall_s": round(time.monotonic() - t_start)}, indent=1)
    )
    runner.report(SimpleNamespace(arg=run_id))
    errs = sum(1 for r in out if r.get("error"))
    print(f"{run_id}: {len(out)}/{len(items)} results, {errs} errors, list-price ${guard.spent:.4f}", flush=True)
    return run_id


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini-3.5-flash-lite", "gemini-3.8-flash"])
    ap.add_argument("--repeats", type=int, default=3)
    a = ap.parse_args()
    for m in a.models:
        for rep in range(1, a.repeats + 1):
            run(m, rep)


if __name__ == "__main__":
    main()
