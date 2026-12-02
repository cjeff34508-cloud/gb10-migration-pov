"""W6 knowledge pipeline. Pure tests always run; database tests need ATLAS_TEST_PG_DSN (a throwaway pgvector database).
No model download and no network: the database tests use the deterministic HashEmbedder."""

from __future__ import annotations

import json
import os
from collections import Counter

import pytest

from atlas import world as W
from atlas.knowledge import acl, docs, embed, store
from atlas.knowledge.provisional_eval import ASKERS, QUESTIONS

ITSM = json.loads(acl.ITSM.read_text())
KB = {d.doc_id: d for d in docs.halcyon_docs()}


# ---------- documents and chunking ----------
def test_every_kb_file_parses_with_the_spec_audience():
    spec = {a.id: a for a in W.KB_ARTICLES}
    assert set(KB) == set(spec)
    assert all(KB[i].audience == spec[i].audience for i in spec)
    assert Counter(d.audience for d in KB.values()) == Counter(a.audience for a in W.KB_ARTICLES)


def test_missing_header_is_rejected(tmp_path):
    p = tmp_path / "KB-9999.md"
    p.write_text("# No header\n\nbody")
    with pytest.raises(ValueError):
        docs.parse_halcyon(p)


def test_audience_is_not_part_of_the_content_hash():
    d = KB["KB-0001"]
    assert d.content_hash == docs.Doc(**{**d.__dict__, "audience": "security"}).content_hash
    assert d.content_hash != docs.Doc(**{**d.__dict__, "text": d.text + " x"}).content_hash


def test_chunks_are_bounded_prefixed_and_cover_the_text():
    for d in list(KB.values())[::7]:
        cs = docs.chunk(d)
        body = {w for w in d.text.split() if not w.startswith("#")}
        got = {w for c in cs for w in c.text.split()}
        assert body <= got, d.doc_id
        for c in cs:
            assert c.text.startswith(d.title)
            assert len(c.text.split("\n", 1)[1].split()) <= 220


def test_public_markdown_front_matter_and_shortcodes(tmp_path):
    p = tmp_path / "tasks" / "probe.md"
    p.parent.mkdir()
    p.write_text('---\ntitle: "Configure Probes"\nweight: 3\n---\n{{< note >}}x{{< /note >}}\n' + "word " * 60)
    d = docs.parse_public(p, "kubernetes", tmp_path, "CC BY 4.0")
    assert d.doc_id == "kubernetes:tasks/probe" and d.title == "Configure Probes" and "{{" not in d.text


# ---------- ACL derived from the ITSM directory ----------
def test_acl_grants_follow_group_membership():
    g = acl.grants(ITSM)
    assert all(g[u["id"]] == {"all"} for u in ITSM["users"])  # no employee sees restricted docs
    assert sum("it-staff" in v for v in g.values()) == 60
    assert sum("security" in v for v in g.values()) == 6
    assert g[ASKERS["employee"]] == {"all"}
    assert "it-staff" in g[ASKERS["it"]] and "security" in g[ASKERS["security"]]


def test_it_staff_did_not_change_the_employee_list():
    ids = [u["id"] for u in ITSM["users"]]
    assert len(ids) == 604 and ids[0] == "U00001" and all(i.startswith("U") for i in ids)
    assert {p["email"] for p in ITSM["it_staff"]}.isdisjoint({u["email"] for u in ITSM["users"]})


# ---------- provisional eval set is well-formed ----------
def test_provisional_questions_have_readable_gold():
    g = acl.grants(ITSM)
    for q in QUESTIONS:
        kb_gold = {x for x in q.gold if not x.endswith("*")}
        assert kb_gold <= set(KB), q.text
        readable = {x for x in kb_gold if KB[x].audience in g[ASKERS[q.asker]]}
        assert readable, f"asker {q.asker} cannot read any gold doc for: {q.text}"


def test_hash_embedder_is_normalised_and_deterministic():
    e = embed.HashEmbedder()
    a, b = e.encode(["reset my MFA", "reset my MFA"])
    assert a == b and abs(sum(x * x for x in a) - 1) < 1e-9 and len(a) == embed.DIM


# ---------- database (pgvector) ----------
DSN = os.environ.get("ATLAS_TEST_PG_DSN")
db = pytest.mark.skipif(not DSN, reason="ATLAS_TEST_PG_DSN not set")


@pytest.fixture
def conn():
    c = store.connect(DSN)
    c.execute("DROP TABLE IF EXISTS kb_chunks, kb_docs, kb_meta, kb_user_audience CASCADE")
    store.init(c, "hash-1024")
    yield c
    c.close()


def _subset():
    return [KB[i] for i in ("KB-0001", "KB-0073", "KB-0075", "KB-0061", "KB-0093", "KB-0095")]


@db
def test_incremental_sync_embeds_only_changes(conn):
    e = embed.HashEmbedder()
    ds = _subset()
    assert store.sync(conn, ds, e, "halcyon")["added"] == 6
    assert store.sync(conn, ds, e, "halcyon")["unchanged"] == 6
    ds[0] = docs.Doc(**{**ds[0].__dict__, "text": ds[0].text + "\n\nNew paragraph about badge photos."})
    st = store.sync(conn, ds[:-1], e, "halcyon")
    assert (st["updated"], st["deleted"], st["unchanged"]) == (1, 1, 4)
    assert conn.execute("SELECT count(*) FROM kb_docs").fetchone()[0] == 5


@db
def test_restricted_docs_never_reach_an_employee_and_revocation_is_immediate(conn):
    e = embed.HashEmbedder()
    store.sync(conn, _subset(), e, "halcyon")
    store.set_user_audiences(conn, acl.grants(ITSM))
    q = "Emergency MFA bypass procedure break-glass privileged access"
    emp = store.search(conn, q, ASKERS["employee"], e, k=20)
    sec = store.search(conn, q, ASKERS["security"], e, k=20)
    assert emp and all(h.audience == "all" for h in emp)
    assert "KB-0095" in store.top_docs(sec)
    unknown = store.search(conn, q, "NOBODY", e, k=20)  # deny by default
    assert all(h.audience == "all" for h in unknown)
    revoked = {u: a for u, a in acl.grants(ITSM).items() if u != ASKERS["security"]}
    store.set_user_audiences(conn, revoked)
    assert all(h.audience == "all" for h in store.search(conn, q, ASKERS["security"], e, k=20))


@db
def test_audience_change_is_a_metadata_update_without_re_embedding(conn):
    class Counting(embed.HashEmbedder):
        calls = 0

        def encode(self, texts):
            Counting.calls += len(texts)
            return super().encode(texts)

    e = Counting()
    ds = _subset()
    store.sync(conn, ds, e, "halcyon")
    store.set_user_audiences(conn, acl.grants(ITSM))
    before = Counting.calls
    ds[0] = docs.Doc(**{**ds[0].__dict__, "audience": "it-staff"})  # KB-0001: all -> it-staff
    st = store.sync(conn, ds, e, "halcyon")
    assert st["acl_changed"] == 1 and st["chunks"] == 0 and Counting.calls == before
    hits = store.search(conn, "How to use Halcyon SSO single sign-on", ASKERS["employee"], e, k=20)
    assert "KB-0001" not in {h.doc_id for h in hits}
    assert "KB-0001" in store.top_docs(store.search(conn, "How to use Halcyon SSO single sign-on", ASKERS["it"], e))


@db
def test_embedder_switch_requires_wipe(conn):
    with pytest.raises(RuntimeError):
        store.init(conn, "BAAI/bge-m3")
