"""python -m atlas.eval <command>

No network, $0:
  build-w2 | build-w4 | manifest | verify | priority-sheet    suite tools (frozen suites refuse to be rebuilt)
  estimate-baseline                                           written estimate for step 3.3 (PM approves it)
  report RUN                                                  scores of a saved run (docs/RESULTS/runs/RUN)
  overlap-sheet RUN                                           blind PM scoring sheet for the 30 overlap items

Paid (PM approval of a written estimate first; every command needs --cap, ADR-016):
  run SUITE --cap USD [--split test] [--limit N] [--batch] [--run ID]
  judge RUN --cap USD
"""

from __future__ import annotations

import argparse
import json
import sys

from atlas.eval import suites

# Measured costs per call at list prices (live runs 2026-12-02): W1 cached answer, W2 batch ticket, W3 agent run,
# W5 chat turn; W4 per incident from token counts (1.9 chars/token, ADR-017); judge from rubric sizes.
UNIT = {
    "W1": ("claude-sonnet-5-5", 0.0080, "cited answer, cached prefix (measured $0.0075-0.0233)"),
    "W2": ("claude-haiku-5-5", 0.000104, "Message Batches, measured 50 for $0.0052"),
    "W3": ("claude-sonnet-5-5", 0.0153, "agent run, measured 3 calls $0.0153"),
    "W4": ("claude-opus-5-5", 0.2750, "Message Batches, measured $0.11 at 44K tokens to $0.55 at 132K standard"),
    "W5": ("claude-sonnet-5-5", 0.0120, "chat turn incl. refusals (measured $0.005-0.030)"),
    "judge-claude": ("claude-opus-5-5", 0.0080, "standard calls (batch judging not built), ~1.2K in / 150 out"),
}


def estimate(repeats: int = 3) -> float:
    n = {s: 0 for s in ("W1", "W2", "W3", "W4", "W5")}
    m = json.loads(suites.MANIFEST.read_text())["files"]
    for f, meta in m.items():
        s = f.split("-")[0].upper()
        if s in n and ("-test" in f or "gemini40" in f):
            n[s] += meta["n"]
    judged = n["W1"] + n["W4"] + 4  # W1 all, W4 all, W3 PM-slot items
    claude_judged = judged / 2 + 30  # half the items + the overlap judged by both
    rows, total = [], 0.0
    for s, (model, unit, why) in UNIT.items():
        calls = (claude_judged if s == "judge-claude" else n[s]) * repeats
        usd = calls * unit
        total += usd
        rows.append((s, model, int(calls), unit, round(usd, 2), why))
    print(f"{'Item':13} {'Model':18} {'Calls':>6} {'$/call':>8} {'$':>7}  basis")
    for r in rows:
        print(f"{r[0]:13} {r[1]:18} {r[2]:6} {r[3]:8.4f} {r[4]:7.2f}  {r[5]}")
    print(
        f"{'Total':13} {'':18} {'':6} {'':8} {total:7.2f}  ({repeats} repeats; Gemini judge half on the free tier, $0)"
    )
    return total


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="atlas.eval")
    ap.add_argument("cmd")
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--cap", type=float)
    ap.add_argument("--split", default="test")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--run")
    ap.add_argument("--repeats", type=int, default=3)
    a = ap.parse_args(argv)
    if a.cmd in ("build-w2", "build-w4", "manifest", "verify", "priority-sheet"):
        out = {
            "build-w2": suites.build_w2,
            "build-w4": suites.build_w4,
            "manifest": suites.write_manifest,
            "priority-sheet": lambda: str(suites.priority_sheet()),
        }.get(a.cmd, lambda: suites.verify() or "OK")()
        print(json.dumps(out, indent=1, ensure_ascii=False))
        if a.cmd == "verify" and out != "OK":
            raise SystemExit(1)
    elif a.cmd == "estimate-baseline":
        estimate(a.repeats)
    elif a.cmd in ("run", "judge"):
        if a.cap is None:
            raise SystemExit("paid command: --cap USD is required (ADR-016); get PM approval of the estimate first")
        from atlas.eval import runner

        runner.main(a)
    elif a.cmd in ("report", "overlap-sheet"):
        from atlas.eval import runner

        runner.main(a)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
