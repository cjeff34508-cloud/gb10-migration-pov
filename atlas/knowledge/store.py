"""pgvector store: schema, incremental upsert, ACL table, and hybrid (vector + keyword) retrieval with RRF fusion.

ACL is enforced **inside the SQL** of every query (deny by default): a chunk is returned only if its document's audience
is `all` or one the requesting user holds in `kb_user_audience`. The application never filters after the fact.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from atlas.knowledge.docs import Doc, chunk
from atlas.knowledge.embed import DIM

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS kb_meta (key text PRIMARY KEY, value text NOT NULL);
CREATE TABLE IF NOT EXISTS kb_docs (
    doc_id text PRIMARY KEY, source text NOT NULL, title text NOT NULL,
    audience text NOT NULL CHECK (audience IN ('all', 'it-staff', 'security')),
    language text NOT NULL, license text NOT NULL, path text NOT NULL,
    content_hash text NOT NULL, ingested_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS kb_chunks (
    id bigserial PRIMARY KEY, doc_id text NOT NULL REFERENCES kb_docs ON DELETE CASCADE,
    ord int NOT NULL, heading text NOT NULL, text text NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    embedding vector({DIM}) NOT NULL);
CREATE INDEX IF NOT EXISTS kb_chunks_doc ON kb_chunks (doc_id);
CREATE INDEX IF NOT EXISTS kb_chunks_tsv ON kb_chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS kb_chunks_hnsw ON kb_chunks USING hnsw (embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS kb_user_audience (
    user_id text NOT NULL, audience text NOT NULL, PRIMARY KEY (user_id, audience));
"""

# Only chunks whose document the user may read take part in ranking at all.
_ACL = "(d.audience = 'all' OR d.audience IN (SELECT audience FROM kb_user_audience WHERE user_id = %(user)s))"

SEARCH = f"""
WITH vec AS (
    SELECT c.id, row_number() OVER (ORDER BY c.embedding <=> %(qv)s::vector) AS r
    FROM kb_chunks c JOIN kb_docs d USING (doc_id)
    WHERE {_ACL}
    ORDER BY c.embedding <=> %(qv)s::vector LIMIT %(pool)s),
kw AS (
    SELECT c.id, row_number() OVER (ORDER BY ts_rank_cd(c.tsv, x.q) DESC) AS r
    FROM kb_chunks c JOIN kb_docs d USING (doc_id),
         LATERAL (SELECT replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery AS q) x
    WHERE x.q::text <> '' AND c.tsv @@ x.q AND {_ACL}
    ORDER BY ts_rank_cd(c.tsv, x.q) DESC LIMIT %(pool)s),
fused AS (
    SELECT id, sum(1.0 / (%(rrf_k)s + r)) AS score
    FROM (SELECT * FROM vec UNION ALL SELECT * FROM kw) u GROUP BY id)
SELECT c.doc_id, d.title, d.audience, d.source, c.heading, c.text, f.score
FROM fused f JOIN kb_chunks c ON c.id = f.id JOIN kb_docs d USING (doc_id)
ORDER BY f.score DESC LIMIT %(k)s
"""


@dataclass(frozen=True)
class Hit:
    doc_id: str
    title: str
    audience: str
    source: str
    heading: str
    text: str
    score: float


def dsn() -> str:
    if os.environ.get("ATLAS_PG_DSN"):
        return os.environ["ATLAS_PG_DSN"]
    from atlas.gen.client import secret

    pw = secret("POSTGRES_PASSWORD")
    if not pw:
        raise RuntimeError("set ATLAS_PG_DSN or POSTGRES_PASSWORD (secrets.env)")
    return f"postgresql://atlas:{pw}@127.0.0.1:5434/atlas"


def connect(url: str | None = None):
    import psycopg

    return psycopg.connect(url or dsn(), autocommit=True)


def init(conn, embedder_name: str) -> None:
    conn.execute(SCHEMA)
    row = conn.execute("SELECT value FROM kb_meta WHERE key = 'embedder'").fetchone()
    if row and row[0] != embedder_name:
        raise RuntimeError(f"index was built with {row[0]}; run `reindex --wipe` to switch to {embedder_name}")
    conn.execute(
        "INSERT INTO kb_meta VALUES ('embedder', %s) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
        (embedder_name,),
    )


def _vec(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def _write_doc(conn, doc: Doc, chunks: list, vecs: list) -> None:
    """Replace one document and its chunks atomically; readers never see a half-written document."""
    with conn.transaction():
        conn.execute("DELETE FROM kb_docs WHERE doc_id = %s", (doc.doc_id,))
        conn.execute(
            "INSERT INTO kb_docs (doc_id, source, title, audience, language, license, path, content_hash)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (doc.doc_id, doc.source, doc.title, doc.audience, doc.language, doc.license, doc.path, doc.content_hash),
        )
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO kb_chunks (doc_id, ord, heading, text, embedding) VALUES (%s, %s, %s, %s, %s::vector)",
                [(doc.doc_id, c.ord, c.heading, c.text, _vec(v)) for c, v in zip(chunks, vecs, strict=True)],
            )


def upsert_docs(conn, ds: list[Doc], embedder, group: int = 2000) -> int:
    """Chunk all documents, embed their chunks in large batches (much faster than per document), then write each
    document in its own transaction. `group` bounds memory on very large re-indexes."""
    n = 0
    for k in range(0, len(ds), group):
        part = ds[k : k + group]
        chunked = [chunk(d) for d in part]
        vecs = embedder.encode([c.text for cs in chunked for c in cs])
        i = 0
        for d, cs in zip(part, chunked, strict=True):
            _write_doc(conn, d, cs, vecs[i : i + len(cs)])
            i += len(cs)
            n += len(cs)
    return n


def sync(conn, docs: list[Doc], embedder, source: str) -> dict:
    """Incremental: embed only new or changed documents of `source`; delete documents that disappeared."""
    rows = conn.execute("SELECT doc_id, content_hash, audience FROM kb_docs WHERE source = %s", (source,)).fetchall()
    have = {r[0]: r[1] for r in rows}
    aud = {r[0]: r[2] for r in rows}
    seen = {d.doc_id for d in docs}
    todo = [d for d in docs if have.get(d.doc_id) != d.content_hash]
    # Same content, new audience: one UPDATE per document, effective for the next query (no re-embedding).
    acl = [d for d in docs if d.doc_id in have and have[d.doc_id] == d.content_hash and aud[d.doc_id] != d.audience]
    for d in acl:
        conn.execute("UPDATE kb_docs SET audience = %s WHERE doc_id = %s", (d.audience, d.doc_id))
    stats = {
        "added": sum(d.doc_id not in have for d in todo),
        "updated": sum(d.doc_id in have for d in todo),
        "acl_changed": len(acl),
        "unchanged": len(docs) - len(todo) - len(acl),
        "chunks": upsert_docs(conn, todo, embedder) if todo else 0,
    }
    gone = [i for i in have if i not in seen]
    if gone:
        conn.execute("DELETE FROM kb_docs WHERE doc_id = ANY(%s)", (gone,))
    stats["deleted"] = len(gone)
    return stats


def set_user_audiences(conn, grants: dict[str, set[str]]) -> int:
    """Replace the whole ACL table in one transaction (from the ITSM directory, see acl.py)."""
    rows = [(u, a) for u, auds in grants.items() for a in sorted(auds) if a != "all"]
    with conn.transaction():
        conn.execute("DELETE FROM kb_user_audience")
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO kb_user_audience VALUES (%s, %s)", rows)
    return len(rows)


def search(conn, query: str, user: str, embedder, k: int = 8, pool: int = 40, rrf_k: int = 60) -> list[Hit]:
    qv = _vec(embedder.encode([query])[0])
    with conn.transaction():
        conn.execute("SET LOCAL hnsw.ef_search = 200")
        conn.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")  # keep the pool full under the ACL filter
        rows = conn.execute(
            SEARCH, {"qv": qv, "q": query, "user": user, "k": k, "pool": pool, "rrf_k": rrf_k}
        ).fetchall()
    return [Hit(*r[:6], float(r[6])) for r in rows]


def top_docs(hits: list[Hit], n: int = 5) -> list[str]:
    out: list[str] = []
    for h in hits:
        if h.doc_id not in out:
            out.append(h.doc_id)
    return out[:n]
