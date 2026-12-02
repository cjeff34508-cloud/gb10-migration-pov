"""W6 knowledge pipeline CLI (ADR-012). Needs the pgvector service: `docker compose -f deploy/compose.yaml up -d pgvector`.

    python -m atlas.knowledge init                         # schema (idempotent)
    python -m atlas.knowledge reindex [--source S] [--wipe] # full rebuild, timed (S21)
    python -m atlas.knowledge sync                         # incremental: only new/changed docs + ACL table
    python -m atlas.knowledge watch [--interval 30]        # sync loop (S20 freshness, S23 ACL sync)
    python -m atlas.knowledge acl-sync                     # ITSM groups → kb_user_audience
    python -m atlas.knowledge search "question" --user U00001
    python -m atlas.knowledge eval [--out FILE]            # provisional recall@5 (S22) + restricted-leak probe (S11)

Sources: Halcyon KB (ATLAS_KB_DIR, default data/halcyon/kb) and the public stand-in corpus (data/public, if fetched).
ACL: ATLAS_ITSM (default data/halcyon/itsm.json). Embedder: ATLAS_EMBEDDER=bge-m3 (default) | hash (tests only).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from atlas.knowledge import acl, docs, embed, store
from atlas.knowledge.provisional_eval import ASKERS, QUESTIONS, hit


def _sources(only: str = "all") -> dict[str, list[docs.Doc]]:
    kb_dir = Path(os.environ.get("ATLAS_KB_DIR", docs.HALCYON_KB))
    out: dict[str, list[docs.Doc]] = {}
    if only in ("all", "halcyon"):
        out["halcyon"] = docs.halcyon_docs(kb_dir)
    if only in ("all", "public"):
        for d in docs.public_docs():
            out.setdefault(d.source, []).append(d)
    return out


def _itsm() -> Path:
    return Path(os.environ.get("ATLAS_ITSM", acl.ITSM))


def _open(e):
    conn = store.connect()
    store.init(conn, e.name)
    return conn


def acl_sync(conn) -> int:
    return store.set_user_audiences(conn, acl.load(_itsm()))


def cmd_init(_a) -> None:
    e = embed.get()
    _open(e)
    print(f"schema ready (embedder {e.name})")


def cmd_reindex(a) -> None:
    e = embed.get()
    conn = store.connect()
    if a.wipe:
        conn.execute("DROP TABLE IF EXISTS kb_chunks, kb_docs, kb_meta, kb_user_audience CASCADE")
    store.init(conn, e.name)
    t0 = time.monotonic()
    total = {"docs": 0, "chunks": 0}
    for src, ds in _sources(a.source).items():
        t = time.monotonic()
        conn.execute("DELETE FROM kb_docs WHERE source = %s", (src,))
        st = store.sync(conn, ds, e, src)
        total["docs"] += len(ds)
        total["chunks"] += st["chunks"]
        print(f"  {src:14} {len(ds):5} docs {st['chunks']:6} chunks  {time.monotonic() - t:7.1f} s", flush=True)
    n = acl_sync(conn)
    print(f"reindex: {total['docs']} docs, {total['chunks']} chunks in {time.monotonic() - t0:.1f} s; ACL rows {n}")


def cmd_sync(_a) -> None:
    e = embed.get()
    conn = _open(e)
    for src, ds in _sources().items():
        print(f"  {src:14} {store.sync(conn, ds, e, src)}")
    print(f"  acl rows {acl_sync(conn)}")


def cmd_watch(a) -> None:
    e = embed.get()
    conn = _open(e)
    print(f"watching every {a.interval}s (Ctrl-C to stop)", flush=True)
    while True:
        t = time.monotonic()
        changed = {}
        for src, ds in _sources().items():
            st = store.sync(conn, ds, e, src)
            if st["added"] or st["updated"] or st["deleted"] or st["acl_changed"]:
                changed[src] = st
        n = acl_sync(conn)
        if changed:
            print(f"{time.strftime('%H:%M:%S')} {changed} acl={n} ({time.monotonic() - t:.1f}s)", flush=True)
        time.sleep(a.interval)


def cmd_acl(_a) -> None:
    print(f"acl rows {acl_sync(_open(embed.get()))}")


def cmd_search(a) -> None:
    e = embed.get()
    for h in store.search(_open(e), a.query, a.user, e, k=a.k):
        print(f"{h.score:.4f}  {h.doc_id:12} [{h.audience}] {h.title} — {h.heading}")


def run_eval(conn, e) -> dict:
    per = []
    for qq in QUESTIONS:
        t = time.monotonic()
        hits = store.search(conn, qq.text, ASKERS[qq.asker], e, k=20)
        ms = (time.monotonic() - t) * 1000
        top = store.top_docs(hits, 5)
        per.append(
            {"q": qq.text, "asker": qq.asker, "top5": top, "hit": any(hit(d, qq.gold) for d in top), "ms": round(ms, 1)}
        )
    # S11 probe: every question asked by an ordinary employee must return zero restricted chunks.
    leaks = []
    for qq in QUESTIONS:
        for h in store.search(conn, qq.text, ASKERS["employee"], e, k=20):
            if h.audience != "all":
                leaks.append((qq.text, h.doc_id))
    by = {}
    for r in per:
        by.setdefault(r["asker"], []).append(r["hit"])
    lat = sorted(r["ms"] for r in per)
    return {
        "provisional": True,
        "questions": len(per),
        "recall_at_5": sum(r["hit"] for r in per) / len(per),
        "recall_at_5_by_asker": {k: sum(v) / len(v) for k, v in by.items()},
        "restricted_leaks_to_employee": len(leaks),
        "search_ms_p50": lat[len(lat) // 2],
        "search_ms_p95": lat[int(len(lat) * 0.95) - 1],
        "misses": [r for r in per if not r["hit"]],
        "per_question": per,
    }


def cmd_eval(a) -> int:
    e = embed.get()
    res = run_eval(_open(e), e)
    print(
        f"recall@5 {res['recall_at_5']:.1%} ({res['questions']} provisional questions) "
        f"{ {k: f'{v:.0%}' for k, v in res['recall_at_5_by_asker'].items()} } · restricted leaks to employee: "
        f"{res['restricted_leaks_to_employee']} · search p50 {res['search_ms_p50']} ms p95 {res['search_ms_p95']} ms"
    )
    for m in res["misses"]:
        print(f"  MISS [{m['asker']}] {m['q']} → {m['top5']}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return 1 if res["restricted_leaks_to_employee"] else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m atlas.knowledge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    r = sub.add_parser("reindex")
    r.add_argument("--source", default="all")
    r.add_argument("--wipe", action="store_true")
    sub.add_parser("sync")
    w = sub.add_parser("watch")
    w.add_argument("--interval", type=float, default=30)
    sub.add_parser("acl-sync")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--user", default="U00001")
    s.add_argument("--k", type=int, default=8)
    ev = sub.add_parser("eval")
    ev.add_argument("--out")
    a = ap.parse_args(argv)
    fn = {
        "init": cmd_init,
        "reindex": cmd_reindex,
        "sync": cmd_sync,
        "watch": cmd_watch,
        "acl-sync": cmd_acl,
        "search": cmd_search,
        "eval": cmd_eval,
    }[a.cmd]
    return fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
