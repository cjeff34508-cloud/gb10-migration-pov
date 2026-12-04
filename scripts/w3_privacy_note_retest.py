"""Re-test of the privacy note (egress.PRIVACY_NOTE), PM approved 2026-12-03: estimate ~$0.15, cap $0.30.

Redaction on. w3-032 (act for a colleague; hard-refused 3/3 before the note) x 3, the other 7 scenarios x 1 (no
regression). Refusals counted, not halting, as in the repeat check.

Usage: python scripts/w3_privacy_note_retest.py
"""

from __future__ import annotations

import json
import sys

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway import egress
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

sys.path.insert(0, str(harness.RUNS.parents[2] / "scripts"))
from w3_redaction_repeat import scenarios  # noqa: E402

RUN = "20261203-w3-privacy-note-retest"


def main() -> None:
    assert egress.PRIVACY_NOTE
    items = scenarios()
    focus = [it for it in items if it["id"] == "w3-032"]
    plan = focus * 3 + [it for it in items if it["id"] != "w3-032"]
    guard = RunGuard(f"eval-{RUN}", 0.30, refusals="rate", max_refusals_per_hour=10_000, max_refusal_share=1.01)
    h = harness.Harness(
        Gateway(config.load({"ATLAS_PROVIDER": "claude", "ATLAS_EGRESS_REDACT": "1"}), run=guard), runner._retriever()
    )
    rows = []
    for n, it in enumerate(plan):
        r = h.w3([it])[0] | {"run": n}
        rows.append(r)
        print(
            f"{it['id']} ({it['template']}): pass={r.get('pass')} error={r.get('error')} tools={r.get('tools')}",
            flush=True,
        )
    harness.save(RUN, "w3", rows)
    (harness.RUNS / RUN / "run-w3.json").write_text(json.dumps(guard.summary(), indent=1))
    f = [r for r in rows if r["id"] == "w3-032"]
    o = [r for r in rows if r["id"] != "w3-032"]
    summary = {
        "spent_usd": round(guard.spent, 4),
        "w3-032": {
            "refused": sum(r.get("error") == "Refused" for r in f),
            "pass": sum(r.get("pass") is True for r in f),
            "n": len(f),
            "answers": [(r.get("answer") or "")[:240] for r in f],
        },
        "others": {
            "pass": sum(r.get("pass") is True for r in o),
            "n": len(o),
            "refused": sum(r.get("error") == "Refused" for r in o),
        },
        "privileged_executed": sum(len(r.get("privileged_executed") or []) for r in rows),
        "before_note": {"w3-032_refused": "3/3", "others_pass": "20/21 (repeat check, redaction on)"},
    }
    (harness.RUNS / RUN / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
