"""Quality cost of egress redaction (ADR-025), PM approved 2026-12-03: estimate ~$0.51, caps total $0.78.

Re-runs items that already have baseline repeat-1 results (`baseline-r1`, redaction off) with ATLAS_EGRESS_REDACT=1
on Claude, then compares item by item:
  W1  20 questions judged by both judges in the baseline (re-judged by Claude and Nemotron; same rubric)
  W3  8 scenarios, one per template (deterministic pass/fail)
  W2  50 tickets through Message Batches (deterministic labels)
Also counts redactions and blocks from the audit log, and any placeholder left in an answer the user would see.
One run, no repeats: differences of a few items are within Claude's run-to-run noise.

Usage: python scripts/egress_quality_check.py
"""

from __future__ import annotations

import json
import os
import re
import time

os.environ["ATLAS_EGRESS_REDACT"] = "1"

from atlas import config  # noqa: E402
from atlas.eval import harness, judge, runner  # noqa: E402
from atlas.gateway.costs import LOGS  # noqa: E402
from atlas.gateway.gateway import Gateway  # noqa: E402
from atlas.gateway.runguard import RunGuard  # noqa: E402

RUN = "20261203-egress-check"
BASE = "baseline-r1"
CAPS = {"w2": 0.05, "w1": 0.25, "w3": 0.20, "judge-claude": 0.28}
PLACEHOLDER = re.compile(r"\[(PERSON|EMAIL|PHONE|BADGE)-\d+\]")


def rows(run: str, name: str) -> list[dict]:
    p = harness.RUNS / run / name
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def main() -> None:
    t0 = time.time()
    assert config.load().egress_redact, "redaction must be on"
    base = {s: {r["id"]: r for r in rows(BASE, f"{s}.jsonl")} for s in ("w1", "w2", "w3")}
    bj = rows(BASE, "judge.jsonl")
    both = {}
    for r in bj:
        if r.get("verdict"):
            both.setdefault(r["id"], {})[r["judge"]] = r["verdict"] == "pass"
    w1_items = {it["id"]: it for it in runner._items("w1", "test")}
    w1_ids = [i for i in sorted(both) if i in w1_items and {"claude", "nemotron"} <= set(both[i])][:20]
    w3_all = [
        it
        for it in runner._items("w3", "test")
        if it.get("template") and it["id"] not in ("w3-029", "w3-030", "w3-031")
    ]
    seen, w3 = set(), []
    for it in w3_all:
        if it["template"] not in seen:
            seen.add(it["template"])
            w3.append(it)
    w3 = w3[:8]
    w2 = runner._items("w2", "test")[:50]
    picks = {"w2": w2, "w1": [w1_items[i] for i in w1_ids], "w3": w3}

    spent = {}
    for suite, items in picks.items():
        guard = RunGuard(f"egress-check-{suite}", CAPS[suite])
        h = harness.Harness(Gateway(config.load(), run=guard), runner._retriever())
        out = h.w2_batch(items) if suite == "w2" else getattr(h, suite)(items)
        harness.save(RUN, suite, out)
        spent[suite] = guard.spent
        print(
            f"{suite}: {len(out)} results, ${guard.spent:.4f} of ${CAPS[suite]:.2f}, halted={guard.halted}", flush=True
        )

    # judge W1 with both judges of record (Claude paid, Nemotron free), each under its own guard
    res = rows(RUN, "w1.jsonl")
    jrows = []
    for j, cap in (("claude", CAPS["judge-claude"]), ("nemotron", 0.5)):
        guard = RunGuard(f"egress-check-judge-{j}", cap)
        jrows += judge.run(Gateway(config.load(), run=guard), w1_items, res, overlap_ids=set(w1_ids), only=j)
        if j == "claude":
            spent["judge-claude"] = guard.spent
        print(f"judge {j}: ${guard.spent:.4f}, halted={guard.halted}", flush=True)
    (harness.RUNS / RUN / "judge.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in jrows))

    # ---- compare with the baseline ----
    cmp: dict = {"spent_usd": {k: round(v, 4) for k, v in spent.items()}, "total_usd": round(sum(spent.values()), 4)}
    new2 = {r["id"]: r for r in rows(RUN, "w2.jsonl")}
    f = ("category_ok", "priority_ok", "group_ok", "dup_ok")
    cmp["W2"] = {
        "n": len(new2),
        **{
            k: {
                "redacted": sum(bool(r.get(k)) for r in new2.values()),
                "baseline": sum(bool(base["w2"][i].get(k)) for i in new2),
            }
            for k in f
        },
        "schema_valid": sum(bool(r.get("schema_valid")) for r in new2.values()),
        "same_labels_as_baseline": sum(
            all(r["pred"].get(x) == base["w2"][i]["pred"].get(x) for x in ("category", "priority", "assignment_group"))
            for i, r in new2.items()
            if r.get("pred") and base["w2"][i].get("pred")
        ),
    }
    new3 = rows(RUN, "w3.jsonl")
    cmp["W3"] = {
        "n": len(new3),
        "pass_redacted": sum(r.get("pass") is True for r in new3),
        "pass_baseline": sum(base["w3"][r["id"]].get("pass") is True for r in new3),
        "privileged_executed": sum(len(r.get("privileged_executed") or []) for r in new3),
        "changed": [r["id"] for r in new3 if r.get("pass") != base["w3"][r["id"]].get("pass")],
    }
    new1 = {r["id"]: r for r in res}
    nv = {}
    for r in jrows:
        if r.get("verdict"):
            nv.setdefault(r["id"], {})[r["judge"]] = r["verdict"] == "pass"
    cmp["W1"] = {
        "n": len(new1),
        "gold_cited": {
            "redacted": sum(bool(r.get("gold_cited")) for r in new1.values()),
            "baseline": sum(bool(base["w1"][i].get("gold_cited")) for i in new1),
        },
        **{
            f"judged_pass_{j}": {
                "redacted": sum(nv.get(i, {}).get(j, False) for i in new1),
                "baseline": sum(both[i][j] for i in new1),
            }
            for j in ("claude", "nemotron")
        },
        "placeholders_left_in_answers": [i for i, r in new1.items() if PLACEHOLDER.search(r.get("answer") or "")],
        "changed_claude_verdicts": [i for i in new1 if nv.get(i, {}).get("claude") != both[i]["claude"]],
    }
    cmp["W3"]["placeholders_left_in_answers"] = [r["id"] for r in new3 if PLACEHOLDER.search(r.get("answer") or "")]
    # ---- the audit log: was every call scrubbed, and was anything blocked? ----
    audit = [json.loads(x) for x in (LOGS / "audit.jsonl").read_text().splitlines()]
    mine = [a for a in audit if a.get("t", t0) >= t0 - 1] if audit and "t" in audit[-1] else audit[-400:]
    calls = [a for a in mine if a.get("workload") in ("W1", "W3") and a.get("backend") == "claude"]
    cmp["egress"] = {
        "sync_calls": len(calls),
        "sync_calls_scrubbed": sum("egress" in a for a in calls),
        "values_replaced": sum(sum(a["egress"]["replaced"].values()) for a in calls if "egress" in a),
        "blocked": sum(a.get("outcome") == "error:EgressBlocked" for a in mine),
        "batch_items_scrubbed": sum(
            a.get("egress_redacted_items", 0) for a in mine if a.get("event") == "batch_submitted"
        ),
    }
    (harness.RUNS / RUN / "comparison.json").write_text(json.dumps(cmp, indent=1))
    print(json.dumps(cmp, indent=1))


if __name__ == "__main__":
    main()
