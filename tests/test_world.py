"""The Halcyon world spec is the source of every gold label, so its invariants are tested."""

import re
from collections import Counter

from atlas import world as W


def test_company_shape():
    assert len(W.SITES) == 38 and W.COMPANY["employees"] == 4200
    assert len({s.code for s in W.SITES}) == 38
    assert {s.country for s in W.SITES} == {"US", "MX"}
    assert W.COMPANY["email_domain"].endswith(".example")  # reserved TLD, never a real company


def test_services_and_groups_resolve():
    for s in W.SERVICES:
        assert all(d in W.SERVICE_BY_ID for d in s.depends_on), s.id
        assert s.owner_group in W.ASSIGNMENT_GROUPS
        assert s.category in W.CATEGORY_GROUP
    assert set(W.CATEGORY_GROUP) == set(W.SUBCATEGORIES)


def test_every_subcategory_has_plausible_priorities():
    all_subs = {x for v in W.SUBCATEGORIES.values() for x in v}
    assert all_subs == set(W.SUBCATEGORY_PRIORITIES)
    for c, subs in W.SUBCATEGORIES.items():
        for p in ("P2", "P3", "P4"):
            assert any(p in W.SUBCATEGORY_PRIORITIES[s] for s in subs), (c, p)


def test_kb_spec_matches_charter():
    kb = W.KB_ARTICLES
    assert len(kb) == 150 and len({a.id for a in kb}) == 150
    restricted = sum(a.audience != "all" for a in kb) / len(kb)
    assert 0.12 <= restricted <= 0.20  # charter §2.4: ~15% ACL-restricted
    assert sum(a.language == "es" for a in kb) >= 10
    assert {f for a in kb for f in a.facts} <= set(W.FACTS)  # no article cites an undefined fact


def test_facts_register_is_consistent():
    assert "4410" in W.FACTS["service_desk_ext"]
    assert re.search(r"\b555-01\d\d\b", W.FACTS["service_desk_ext"])  # fictional number range


def test_incidents_are_scripted_and_deterministic():
    assert len(W.INCIDENTS) == 30 and len({i.id for i in W.INCIDENTS}) == 30
    assert Counter(i.template for i in W.INCIDENTS) == {t.key: 3 for t in W.INCIDENT_TEMPLATES}
    for t in W.INCIDENT_TEMPLATES:
        mins = [m for m, _, _ in t.timeline]
        assert mins == sorted(mins) and mins[0] == 0
        assert t.service in W.SERVICE_BY_ID and t.priority in ("P1", "P2")
        assert t.key in W.INCIDENT_SUBCATEGORY
    assert W._incidents() == W.INCIDENTS


def test_ticket_targets_sum():
    t = W.TICKET_TARGETS
    assert abs(sum(t.priority.values()) - 1) < 1e-9 and abs(sum(t.author_split.values()) - 1) < 1e-9


def test_world_doc_is_up_to_date():
    """docs/HALCYON-WORLD.md is generated; regenerate with `python scripts/render_world.py`."""
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("render_world", root / "scripts" / "render_world.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert (root / "docs" / "HALCYON-WORLD.md").read_text() == mod.render()
