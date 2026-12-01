"""Render docs/HALCYON-WORLD.md from atlas/world.py, so the human-readable spec can never drift from the code.

python scripts/render_world.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas import world as W  # noqa: E402
from atlas.gen import tickets  # noqa: E402


def table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def render() -> str:
    c = W.COMPANY
    kb = W.KB_ARTICLES
    parts = [
        "# The Halcyon Freight world (synthetic)",
        "",
        "> **Generated from [`atlas/world.py`](../atlas/world.py) by `scripts/render_world.py`. Do not edit by hand.**",
        "> Halcyon Freight is **fictional**. Names, numbers and incidents are invented; the email domain uses the reserved",
        "> `.example` TLD and phone numbers the fictional 555-01xx range.",
        "",
        "**Design rule:** code decides every label (ticket category, priority, team, duplicate-of, injection; KB facts; incident",
        "timelines and causes). The model only writes prose, so the gold answers are correct by construction.",
        "",
        "## Company",
        f"{c['name']}: {c['industry']}, HQ {c['hq']}, **{c['employees']:,} employees**, {len(W.SITES)} sites in "
        f"{' and '.join(c['countries'])}, IT staff of {c['it_staff']}. Internal AI assistant: **{c['assistant_name']}**.",
        "",
        "## Sites",
        table(
            ["Code", "Site", "City", "Region", "Type", "Headcount", "Language"],
            [(s.code, s.name, s.city, f"{s.region}, {s.country}", s.kind, s.headcount, s.language) for s in W.SITES],
        ),
        "",
        "## Services (ITSM catalogue)",
        table(
            ["ID", "Service", "Tier", "Owner", "Depends on"],
            [(s.id, s.name, s.tier, s.owner_group, ", ".join(s.depends_on) or "-") for s in W.SERVICES],
        ),
        "",
        "## Ticket taxonomy",
        table(
            ["Category", "Assignment group", "Subcategories (allowed priorities)"],
            [
                (
                    cat,
                    W.CATEGORY_GROUP[cat],
                    "; ".join(f"{s} ({'/'.join(W.SUBCATEGORY_PRIORITIES[s])})" for s in subs),
                )
                for cat, subs in W.SUBCATEGORIES.items()
            ],
        ),
        "",
        "**Priority rules:**",
        "",
        *[f"- **{p}**: {r}" for p, r in W.PRIORITY_RULES.items()],
        "",
        "## Company facts register",
        "Every KB article that touches a topic states these exactly; Q&A gold answers are checked against them.",
        "",
        table(["Key", "Fact"], list(W.FACTS.items())),
        "",
        "## Knowledge base (150 article specs)",
        f"{len(kb)} articles · restricted (it-staff / security): "
        f"**{sum(a.audience != 'all' for a in kb)} ({sum(a.audience != 'all' for a in kb) / len(kb):.0%})** · "
        f"Spanish: {sum(a.language == 'es' for a in kb)} · by type: "
        + ", ".join(f"{k} {v}" for k, v in Counter(a.kind for a in kb).most_common()),
        "",
        "<details><summary>All 150 article specs</summary>",
        "",
        table(
            ["ID", "Title", "Type", "Audience", "Lang", "Required facts"],
            [(a.id, a.title, a.kind, a.audience, a.language, ", ".join(a.facts) or "-") for a in kb],
        ),
        "",
        "</details>",
        "",
        "## Incident scenarios (10 templates × 3 = 30 incidents)",
        table(
            ["Template", "Title", "Service", "Pri", "Scope", "Cause (gold)"],
            [(t.key, t.title, t.service, t.priority, t.scope, t.cause) for t in W.INCIDENT_TEMPLATES],
        ),
        "",
        table(
            ["Incident", "Template", "Start", "Sites"],
            [
                (i.id, i.template, i.start, ", ".join(i.sites[:6]) + (" …" if len(i.sites) > 6 else ""))
                for i in W.INCIDENTS
            ],
        ),
        "",
        "## Ticket corpus targets",
    ]
    t = W.TICKET_TARGETS
    seed_path = ROOT / "data" / "halcyon" / "itsm.json"
    parts.append(
        f"{t.total:,} tickets · priority {', '.join(f'{k} {v:.0%}' for k, v in t.priority.items())} · Spanish ~{t.spanish:.0%} · "
        f"duplicates of incidents {t.duplicates:.0%} · prompt-injection {t.injections:.0%} (Gemini-authored) · PII {t.pii:.0%} · "
        f"authors {', '.join(f'{k} {v:.0%}' for k, v in t.author_split.items())}"
    )
    if seed_path.exists():
        slots = tickets.plan(json.loads(seed_path.read_text())["users"])
        n = len(slots)
        parts += [
            "",
            "**As planned (from the seeded users):** "
            + ", ".join(f"{k} {v / n:.1%}" for k, v in sorted(Counter(s["priority"] for s in slots).items()))
            + f" · Spanish {sum(s['language'] == 'es' for s in slots) / n:.1%}"
            + f" · duplicates {sum(bool(s['duplicate_of']) for s in slots)}"
            + f" · injections {sum(s['injection'] for s in slots)}"
            + " · categories "
            + ", ".join(f"{k} {v}" for k, v in Counter(s["category"] for s in slots).most_common()),
        ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    out = ROOT / "docs" / "HALCYON-WORLD.md"
    out.write_text(render())
    print(f"wrote {out.relative_to(ROOT)} ({len(out.read_text().splitlines())} lines)")
