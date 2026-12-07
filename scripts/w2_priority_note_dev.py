"""PM-approved $0 test (2026-12-07): does a local-only priority note fix the GB10's P3 default on W2?

Runs only on the W2 DEV split (100 tickets, never used for scoring), GB10 model, ATLAS_LOCAL_ONLY=1. Two arms, two
repeats each: without the note (as served today) and with it. The note restates the existing priority rules
(atlas/world.py PRIORITY_RULES); nothing about any test item. Results: runs/w2dev-{base,note}-r{1,2}.

Usage: PYTHONPATH=. python scripts/w2_priority_note_dev.py
"""

from __future__ import annotations

import json
from collections import Counter

from atlas import config
from atlas.eval import harness, metrics, runner
from atlas.gateway import vllm
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

ENV = {"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}
NOTE = (
    "Note on priority: P3 is only for ONE user who is blocked or degraded. A request, question, how-to or access "
    "request is P4, even when one person is waiting on it. If several users, a shift, a team or a site are affected, "
    "or the ticket is about shipping (labels, dispatch, loads), it is at least P2. Set the priority from these rules, "
    "not from how urgent the writer sounds."
)


def arm(name: str, note: str | None, rep: int) -> dict:
    if note:
        vllm.LOCAL_NOTES["W2"] = note
    else:
        vllm.LOCAL_NOTES.pop("W2", None)
    items = runner._items("w2", "dev")
    h = harness.Harness(Gateway(config.load(ENV), run=RunGuard(f"w2dev-{name}-r{rep}", 1.0)), runner._retriever())
    rows = h.w2_batch(items, poll_s=2)
    harness.save(f"w2dev-{name}-r{rep}", "w2", rows)
    s = metrics.w2_summary(rows)
    ok = [r for r in rows if r.get("schema_valid")]
    pred = Counter(r["pred"]["priority"] for r in ok)
    errs = Counter((r["gold"]["priority"], r["pred"]["priority"]) for r in ok if not r["priority_ok"])
    return {
        "priority_acc": round(sum(r["priority_ok"] for r in ok) / len(rows), 3),
        "priority_f1": s.get("priority_macro_f1"),
        "category_f1": s.get("category_macro_f1"),
        "group_f1": s.get("group_macro_f1"),
        "schema_valid": s.get("schema_valid"),
        "predicted": dict(sorted(pred.items())),
        "top_errors": {f"{g}->{p}": n for (g, p), n in errs.most_common(5)},
    }


def main() -> None:
    out = {"note": NOTE}
    for rep in (1, 2):
        out[f"base-r{rep}"] = arm("base", None, rep)
        out[f"note-r{rep}"] = arm("note", NOTE, rep)
        print(json.dumps({k: out[k] for k in (f"base-r{rep}", f"note-r{rep}")}, indent=1), flush=True)
    (harness.RUNS.parent / "w2-priority-note-dev-2026-12-07.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
