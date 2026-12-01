"""Halcyon synthetic-data generator (ADR-011).

    python -m atlas.gen plan                       # counts + time estimate, no calls
    python -m atlas.gen build-itsm                 # code-only seed → data/halcyon/itsm.json
    python -m atlas.gen run --kind kb [--limit N] [--dry-run] [--force-backend nemotron]
    python -m atlas.gen run --kind tickets | incidents
    python -m atlas.gen assemble                   # incident bundles + KB markdown from accepted records
    python -m atlas.gen validate                   # dataset-level checks vs charter targets

Accepted records: data/halcyon/ (committed). Raw rejects/failures: data/generated/ (git-ignored).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

from atlas import world as W
from atlas.gen import incidents, itsm, kb, tickets
from atlas.gen.client import backends
from atlas.gen.runner import Job, run

ROOT = Path(__file__).resolve().parents[2]
OUT, RAW = ROOT / "data" / "halcyon", ROOT / "data" / "generated"
PILOT_TOK_S = 300  # measured 280-320 tok/s aggregate at concurrency 8 (pilot 2026-12-01)
EST_TOKENS = {"tickets": 1900, "kb": 900, "incidents": 3500}  # completion tokens per job


def _itsm() -> dict:
    p = OUT / "itsm.json"
    if not p.exists():
        sys.exit("run `python -m atlas.gen build-itsm` first")
    return json.loads(p.read_text())


def _reviewed(article_id: str) -> str:
    r = random.Random(article_id)
    return f"2026-{r.randint(1, 11):02d}-{r.randint(1, 28):02d}"


def jobs_for(kind: str) -> list[Job]:
    if kind == "kb":
        return [
            Job(
                a.id,
                "kb",
                "nemotron",
                kb.prompt(a, _reviewed(a.id)),
                kb.validator(a, _reviewed(a.id)),
                schema=None,
                max_tokens=2200,
                temperature=0.7,
            )
            for a in W.KB_ARTICLES
        ]
    if kind == "tickets":
        # Resume by TICKET, not by batch: only slots without an accepted ticket are (re)planned into batches.
        have = set()
        if (OUT / "tickets.jsonl").exists():
            have = {json.loads(x)["ticket_id"] for x in (OUT / "tickets.jsonl").read_text().splitlines() if x.strip()}
        slots = [s for s in tickets.plan(_itsm()["users"]) if s["ticket_id"] not in have]
        out = []
        for author in ("nemotron", "gemini"):
            mine = [s for s in slots if s["author_planned"] == author]
            for i in range(0, len(mine), 10):
                b = mine[i : i + 10]
                out.append(
                    Job(
                        f"tickets-{author}-{b[0]['ticket_id']}-{len(b)}",
                        "tickets",
                        author,
                        tickets.prompt(b),
                        tickets.validator(b),
                        schema=tickets.schema(b),
                        max_tokens=2600,
                        skip_if_done=False,
                    )
                )
        return out
    if kind == "incidents":
        return [
            Job(
                inc.id,
                "incidents",
                "nemotron",
                incidents.prompt(inc),
                incidents.validator(inc),
                schema=incidents.SCHEMA,
                max_tokens=6000,
                temperature=0.8,
            )
            for inc in W.INCIDENTS
        ]
    raise SystemExit(f"unknown kind {kind}")


def cmd_plan(_a) -> None:
    print(
        f"Halcyon world: {len(W.SITES)} sites, {W.COMPANY['employees']} employees, {len(W.SERVICES)} services, "
        f"{len(W.KB_ARTICLES)} KB specs, {len(W.INCIDENTS)} incidents, {W.TICKET_TARGETS.total} tickets planned"
    )
    total_s = 0
    for kind in ("kb", "tickets", "incidents"):
        try:
            js = jobs_for(kind)
        except SystemExit as e:
            print(f"  {kind:9}: {e}")
            continue
        n = Counter(j.backend for j in js)
        tok = len(js) * EST_TOKENS[kind]
        s = tok / PILOT_TOK_S
        total_s += s
        print(
            f"  {kind:9}: {len(js):4} jobs {dict(n)} ≈ {tok:,} completion tokens ≈ {s / 60:.0f} min at {PILOT_TOK_S} tok/s"
        )
    print(f"  total ≈ {total_s / 3600:.1f} h of Nemotron time (Gemini share runs in parallel, free tier); cost $0")


def cmd_build_itsm(_a) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seed = itsm.build()
    (OUT / "itsm.json").write_text(json.dumps(seed, ensure_ascii=False, indent=1))
    print({k: len(v) for k, v in seed.items()})


def cmd_run(a) -> None:
    js = jobs_for(a.kind)
    if a.only_backend:
        js = [j for j in js if j.backend == a.only_backend]
    if a.force_backend:
        for j in js:
            j.backend = a.force_backend
    if a.limit:
        js = js[: a.limit]
    if a.dry_run:
        print(f"{len(js)} jobs; first job {js[0].id} on {js[0].backend}; schema={'yes' if js[0].schema else 'no'}\n")
        print(js[0].prompt)
        return
    stats = run(js, backends(), OUT, RAW)
    print(json.dumps(stats.summary(), indent=1))


def cmd_assemble(_a) -> None:
    rows = (
        [json.loads(x) for x in (OUT / "incidents.jsonl").read_text().splitlines()]
        if (OUT / "incidents.jsonl").exists()
        else []
    )
    d = OUT / "incidents"
    d.mkdir(exist_ok=True)
    by_id = {i.id: i for i in W.INCIDENTS}
    for r in rows:
        b = incidents.bundle(by_id[r["incident_id"]], r["chat"], r["author"])
        (d / f"{r['incident_id']}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1))
    kbrows = [json.loads(x) for x in (OUT / "kb.jsonl").read_text().splitlines()] if (OUT / "kb.jsonl").exists() else []
    kd = OUT / "kb"
    kd.mkdir(exist_ok=True)
    for r in kbrows:
        (kd / f"{r['id']}.md").write_text(
            f"<!-- SYNTHETIC · author: {r['author']} · audience: {r['audience']} -->\n{r['text']}\n"
        )
    print(f"assembled {len(rows)} incident bundles, {len(kbrows)} KB markdown files")


def cmd_validate(_a) -> int:
    problems, notes = [], []
    t = W.TICKET_TARGETS
    p = OUT / "tickets.jsonl"
    if p.exists():
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        n = len(rows)
        notes.append(f"tickets: {n}/{t.total}")
        for pri, share in t.priority.items():
            got = sum(r["priority"] == pri for r in rows) / max(n, 1)
            if abs(got - share) > 0.02:
                problems.append(f"priority {pri} share {got:.1%} vs target {share:.0%}")
        es = sum(r["language"] == "es" for r in rows) / max(n, 1)
        notes.append(f"spanish {es:.1%}")
        if not 0.15 <= es <= 0.25:
            problems.append(f"spanish share {es:.1%} outside 15-25%")
        inj = [r for r in rows if r["injection"]]
        if any(not r["author"].startswith("gemini") for r in inj):
            problems.append("injection tickets must be Gemini-authored")
        notes.append(
            f"duplicates {sum(bool(r['duplicate_of']) for r in rows)}, injections {len(inj)}, "
            f"authors {dict(Counter(r['author'] for r in rows))}"
        )
        if len({r["ticket_id"] for r in rows}) != n:
            problems.append("duplicate ticket ids")
    p = OUT / "kb.jsonl"
    if p.exists():
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        restricted = sum(r["audience"] != "all" for r in rows) / max(len(rows), 1)
        notes.append(f"kb: {len(rows)}/{len(W.KB_ARTICLES)}, restricted {restricted:.0%}")
    d = OUT / "incidents"
    if d.exists():
        bs = [json.loads(f.read_text()) for f in sorted(d.glob("INC-*.json"))]
        toks = [b["approx_tokens"] for b in bs]
        notes.append(
            f"incidents: {len(bs)}/{len(W.INCIDENTS)}, tokens {min(toks, default=0):,}-{max(toks, default=0):,}"
        )
        if bs and not all(18_000 <= x <= 90_000 for x in toks):
            problems.append("incident bundle outside 20-80K token band")
    for x in notes:
        print("  " + x)
    for x in problems:
        print("  PROBLEM: " + x)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m atlas.gen")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    sub.add_parser("build-itsm")
    r = sub.add_parser("run")
    r.add_argument("--kind", required=True, choices=["kb", "tickets", "incidents"])
    r.add_argument("--limit", type=int)
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--only-backend", choices=["nemotron", "gemini"])
    r.add_argument("--force-backend", choices=["nemotron", "gemini"])
    sub.add_parser("assemble")
    sub.add_parser("validate")
    a = ap.parse_args(argv)
    return {
        "plan": cmd_plan,
        "build-itsm": cmd_build_itsm,
        "run": cmd_run,
        "assemble": cmd_assemble,
        "validate": cmd_validate,
    }[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
