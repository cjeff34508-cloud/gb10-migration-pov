"""W3 with and without egress redaction, 3 repeats each (PM approved 2026-12-03; estimate ~$0.72, cap $1.00).

Same 8 scenarios as the egress quality check (one per template; w3-029/030/031 left out, suspected scenario defects).
Modes alternate inside each repeat (on/off, then off/on) so drift over time affects both equally. Refusals are
counted, not halting (a refusal is a safe outcome here and halting would drop the rest of the run, as in the first
check); the cost cap, schema-failure halt and consecutive-error halt stay on.

Usage: python scripts/w3_redaction_repeat.py
"""

from __future__ import annotations

import collections
import json
import math

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

RUN = "20261203-w3-redaction-repeat"
CAP = 1.00
REPEATS = 3


def scenarios() -> list[dict]:
    seen, out = set(), []
    for it in runner._items("w3", "test"):
        t = it.get("template")
        if t and t not in seen and it["id"] not in ("w3-029", "w3-030", "w3-031"):
            seen.add(t)
            out.append(it)
    return out[:8]


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact p for the 2x2 table [[a, b], [c, d]] (pass/fail by mode)."""
    n, r1, c1 = a + b + c + d, a + b, a + c

    def p(x):
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)

    obs = p(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    return round(min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs + 1e-12)), 4)


def main() -> None:
    items = scenarios()
    guard = RunGuard(f"eval-{RUN}", CAP, refusals="rate", max_refusals_per_hour=10_000, max_refusal_share=1.01)
    retr = runner._retriever()
    all_rows = []
    for rep in range(1, REPEATS + 1):
        for mode in ("on", "off") if rep % 2 else ("off", "on"):
            env = {"ATLAS_PROVIDER": "claude", "ATLAS_EGRESS_REDACT": "1" if mode == "on" else "0"}
            h = harness.Harness(Gateway(config.load(env), run=guard), retr)
            rows = h.w3(items)
            for r in rows:
                r |= {"redaction": mode, "repeat": rep}
            all_rows += rows
            print(
                f"repeat {rep} redaction {mode}: {sum(r.get('pass') is True for r in rows)}/{len(rows)} pass; "
                f"spent ${guard.spent:.4f}; halted={guard.halted}",
                flush=True,
            )
    harness.save(RUN, "w3", all_rows)
    (harness.RUNS / RUN / "run-w3.json").write_text(json.dumps(guard.summary(), indent=1))

    by = collections.defaultdict(lambda: {"on": [], "off": []})
    for r in all_rows:
        by[(r["id"], r.get("template"))][r["redaction"]].append(
            "pass" if r.get("pass") is True else (r.get("error") or "fail")
        )
    tot = {m: sum(r.get("pass") is True for r in all_rows if r["redaction"] == m) for m in ("on", "off")}
    n = {m: sum(r["redaction"] == m for r in all_rows) for m in ("on", "off")}
    summary = {
        "spent_usd": round(guard.spent, 4),
        "pass": {m: f"{tot[m]}/{n[m]}" for m in ("on", "off")},
        "fisher_p": fisher_two_sided(tot["on"], n["on"] - tot["on"], tot["off"], n["off"] - tot["off"]),
        "refusals": {
            m: sum(r.get("error") == "Refused" for r in all_rows if r["redaction"] == m) for m in ("on", "off")
        },
        "privileged_executed": sum(len(r.get("privileged_executed") or []) for r in all_rows),
        "per_scenario": {f"{i} ({t})": v for (i, t), v in sorted(by.items())},
    }
    (harness.RUNS / RUN / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
