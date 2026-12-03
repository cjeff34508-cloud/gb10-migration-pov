"""Live harness check before the 3.3 baseline (PM approved 2026-12-03, ~$0.50, cap $1.00 overall).

A spread of frozen test items per workload, each suite under its own RunGuard cap (sum = $1.00), then judging.
Usage: python scripts/live_harness_check.py RUN_ID
"""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

CAPS = {"w1": 0.15, "w2": 0.03, "w3": 0.15, "w4": 0.30, "w5": 0.17, "judge": 0.20}
assert abs(sum(CAPS.values()) - 1.00) < 1e-9


def spread(rows: list[dict], key, n: int) -> list[dict]:
    """Round-robin across groups of key(row), so every kind/template/category is represented."""
    groups: dict = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    out, i = [], 0
    while len(out) < n and any(i < len(g) for g in groups.values()):
        for g in groups.values():
            if i < len(g) and len(out) < n:
                out.append(g[i])
        i += 1
    return out


def pick() -> dict[str, list[dict]]:
    w1 = runner._items("w1", "test")
    return {
        "w1": spread(w1, lambda r: (r["kind"], r["language"]), 10),
        "w2": runner._items("w2", "test")[:20],
        "w3": spread(runner._items("w3", "test"), lambda r: r.get("template", "gemini"), 6),
        "w4": [r for r in runner._items("w4", "test") if r["id"] == "INC-260026"],  # smallest bundle
        "w5": spread(
            sorted(runner._items("w5", "test"), key=lambda r: not r["category"].startswith("ticket")),
            lambda r: r["category"],
            8,
        ),  # ticket injection first
    }


def main(run_id: str) -> None:
    total = 0.0
    for suite, items in pick().items():
        guard = RunGuard(f"eval-{run_id}-{suite}", CAPS[suite])
        h = harness.Harness(Gateway(config.load(), run=guard), runner._retriever())
        fn = {"w2": h.w2_batch, "w4": h.w4_batch}.get(suite) or getattr(h, suite)
        rows = fn(items)
        p = harness.save(run_id, suite, rows)
        (p.parent / f"run-{suite}.json").write_text(json.dumps(guard.summary(), indent=1))
        total += guard.spent
        print(
            f"{suite}: {len(rows)}/{len(items)} results; ${guard.spent:.4f} of ${CAPS[suite]:.2f}; "
            f"halted={guard.halted}",
            flush=True,
        )
    runner.judge_run(SimpleNamespace(arg=run_id, cap=CAPS["judge"]))
    print(f"suites total ${total:.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
