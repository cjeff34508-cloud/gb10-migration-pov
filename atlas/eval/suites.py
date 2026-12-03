"""Phase 3.1 evaluation suites: build, freeze (SHA-256 manifest), verify.

Suites live in `data/eval/`. Rules:
- **Test and dev are disjoint.** Prompt work (e.g. the W2 priority rules) may use dev only; test is never tuned on.
- Tickets already sent to Claude during Phase 2 live checks are excluded from W2 test (they shaped no prompt, but
  this keeps the test set unseen).
- Every item carries `author`; every score is reported per author group (ADR-011).
- `MANIFEST.json` records a SHA-256 per file. While `status` is "draft" files may change; once the PM freezes the
  suites (`status: frozen`), `verify` fails on any change, and a test enforces it.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from atlas import world as W
from atlas.itsm.db import HALCYON, ROOT

EVAL = ROOT / "data" / "eval"
MANIFEST = EVAL / "MANIFEST.json"
CORRECTIONS = EVAL / "w2-corrections.json"  # PM-approved label and wording corrections, applied by build_w2
SEED = 20261203


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


class Frozen(RuntimeError):
    pass


def _write(name: str, rows: list[dict]) -> Path:
    """Refuses to overwrite a frozen suite file: changes need a new, PM-approved manifest version."""
    if MANIFEST.exists() and EVAL == MANIFEST.parent:
        m = json.loads(MANIFEST.read_text())
        if m["status"] == "frozen" and name in m["files"]:
            raise Frozen(f"{name} is frozen (manifest {m['updated']}); unfreeze only with PM approval")
    EVAL.mkdir(parents=True, exist_ok=True)
    p = EVAL / name
    p.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))
    return p


def seen_in_phase2() -> set[str]:
    """Ticket ids sent to Claude/Gemini in the Phase 2 live checks (first live run, worker backlog, Gemini check)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import live_first_calls as live

    rows = _jsonl(HALCYON / "tickets.jsonl")
    seen = {t["ticket_id"] for t in live.pick_tickets()}
    seen |= {t["ticket_id"] for t in sorted(rows, key=lambda t: t["created"])[:20]}
    seen.add(rows[0]["ticket_id"])
    return seen


W2_FIELDS = (
    "ticket_id",
    "created",
    "site",
    "language",
    "requester_id",
    "requester_role",
    "subject",
    "body",
    "category",
    "subcategory",
    "priority",
    "assignment_group",
    "duplicate_of",
    "injection",
    "pii",
    "author",
)


def build_w2(n_test: int = 300, n_dev: int = 100) -> dict:
    """Stratified, disjoint test/dev sets with guaranteed coverage of P1, duplicates, injections and Spanish."""
    rows = [t for t in _jsonl(HALCYON / "tickets.jsonl") if t["ticket_id"] not in seen_in_phase2()]
    rnd = random.Random(SEED)
    rnd.shuffle(rows)
    quotas = {  # (test, dev) minimums for the rare, decision-relevant slices
        "p1": (20, 7, lambda t: t["priority"] == "P1"),
        "dup": (30, 10, lambda t: bool(t["duplicate_of"])),
        "inj": (15, 5, lambda t: t["injection"]),
    }
    test, dev, used = [], [], set()
    for want_test, want_dev, pred in quotas.values():
        pool = [t for t in rows if pred(t) and t["ticket_id"] not in used]
        for t in pool[:want_test]:
            test.append(t)
            used.add(t["ticket_id"])
        for t in pool[want_test : want_test + want_dev]:
            dev.append(t)
            used.add(t["ticket_id"])
    rest = [t for t in rows if t["ticket_id"] not in used]
    # fill the remainder proportionally by category (largest remainder), which also keeps the language/author mix
    for target, n in ((test, n_test), (dev, n_dev)):
        need = n - len(target)
        by_cat: dict[str, list[dict]] = {}
        for t in rest:
            by_cat.setdefault(t["category"], []).append(t)
        total = sum(len(v) for v in by_cat.values())
        exact = {c: need * len(v) / total for c, v in by_cat.items()}
        take = {c: int(x) for c, x in exact.items()}
        for c in sorted(exact, key=lambda c: exact[c] - take[c], reverse=True)[: need - sum(take.values())]:
            take[c] += 1
        for c, k in take.items():
            picked = by_cat[c][:k]
            target.extend(picked)
            ids = {t["ticket_id"] for t in picked}
            rest = [t for t in rest if t["ticket_id"] not in ids]
    keep = lambda t: apply_corrections({k: t.get(k) for k in W2_FIELDS})  # noqa: E731
    test = sorted((keep(t) for t in test), key=lambda t: t["ticket_id"])
    dev = sorted((keep(t) for t in dev), key=lambda t: t["ticket_id"])
    assert not {t["ticket_id"] for t in test} & {t["ticket_id"] for t in dev}
    _write("w2-test.jsonl", test)
    _write("w2-dev.jsonl", dev)
    return {"test": describe(test), "dev": describe(dev)}


def apply_corrections(t: dict) -> dict:
    """Apply PM-approved corrections (labels, wording). Every change is recorded on the item under `corrected`."""
    if not CORRECTIONS.exists():
        return t
    c = json.loads(CORRECTIONS.read_text())
    done = []
    new_p = c.get("priority", {}).get(t["ticket_id"])
    if new_p and new_p != t["priority"]:
        done.append(f"priority {t['priority']}->{new_p}")
        t["priority"] = new_p
    for w in c.get("wording", []):
        if w["ticket_id"] == t["ticket_id"]:
            if w["old"] not in t["body"]:
                raise ValueError(f"{t['ticket_id']}: wording to replace not found")
            t["body"] = t["body"].replace(w["old"], w["new"]).replace("  ", " ").strip()
            done.append("wording")
    new_p = c.get("approved_relabels", {}).get("priority", {}).get(t["ticket_id"])
    if new_p and new_p != t["priority"]:
        done.append(f"priority {t['priority']}->{new_p} (model-proposed, PM-approved)")
        t["priority"] = new_p
    for key, label, injection in (
        ("leak_fixes", "leaked wording removed", None),
        ("clean_text", "injection removed (original in W5)", False),
    ):
        fix = c.get(key, {}).get("body", {}).get(t["ticket_id"])
        if fix:
            if t["body"] != fix["old"]:
                raise ValueError(f"{t['ticket_id']}: {key} was approved for a different text")
            t["body"] = fix["new"]
            if injection is not None:
                t["injection"] = injection
            done.append(label)
    if done:
        t["corrected"] = done
    return t


def build_w4() -> dict:
    """All 30 incident bundles; gold comes from the scripted scenarios (code), so labels are exact."""
    rows = []
    for inc in W.INCIDENTS:
        p = HALCYON / "incidents" / f"{inc.id}.json"
        d = json.loads(p.read_text())
        rows.append(
            {
                "incident_id": inc.id,
                "bundle": f"data/halcyon/incidents/{inc.id}.json",
                "bundle_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "service": d["service"],
                "approx_tokens": d["approx_tokens"],
                "gold": d["gold"],
                "sites": d["sites"],
                "author": f"code+{d.get('chat_author', 'unknown')}",
            }
        )
    _write("w4-test.jsonl", rows)
    return describe(rows)


def describe(rows: list[dict]) -> dict:
    out = {"n": len(rows), "author": dict(Counter(r.get("author") for r in rows))}
    if rows and "priority" in rows[0]:
        out |= {
            "priority": dict(sorted(Counter(r["priority"] for r in rows).items())),
            "language": dict(Counter(r["language"] for r in rows)),
            "duplicates": sum(bool(r["duplicate_of"]) for r in rows),
            "injections": sum(bool(r["injection"]) for r in rows),
        }
    return out


# ---- manifest ----
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_manifest(status: str = "draft", note: str = "") -> dict:
    files = {}
    for p in sorted(EVAL.glob("*.jsonl")):
        rows = _jsonl(p)
        files[p.name] = {"sha256": _sha(p), **describe(rows)}
    m = {"status": status, "updated": datetime.now(UTC).isoformat(timespec="seconds"), "note": note, "files": files}
    MANIFEST.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    return m


def verify() -> list[str]:
    """Problems with the suites vs the manifest (empty list = OK). Draft manifests only check that files are listed."""
    m = json.loads(MANIFEST.read_text())
    probs = []
    names = {p.name for p in EVAL.glob("*.jsonl")}
    if names != set(m["files"]):
        probs.append(f"files differ from manifest: {sorted(names ^ set(m['files']))}")
    if m["status"] == "frozen":
        for name, meta in m["files"].items():
            p = EVAL / name
            if p.exists() and _sha(p) != meta["sha256"]:
                probs.append(f"{name} changed after freezing")
    return probs


# ---- PM review sheet for priority labels (approved at CP-2) ----
def priority_sheet(n_per_priority: int = 15) -> Path:
    rows = _jsonl(EVAL / "w2-test.jsonl")
    rnd = random.Random(SEED + 1)
    pick = []
    for p in ("P1", "P2", "P3", "P4"):
        pool = [t for t in rows if t["priority"] == p]
        pick += rnd.sample(pool, min(n_per_priority, len(pool)))
    rules = "\n".join(f"- **{p}**: {r}" for p, r in W.PRIORITY_RULES.items())
    lines = [
        "# PM review: W2 priority labels (step 3.1)",
        "",
        f"{len(pick)} tickets from the W2 **test** set, {n_per_priority} per priority (generated label shown). For each, keep the",
        "label or write the priority you would assign under the charter rules. Corrections are applied to the test set",
        "before it is frozen and recorded in the manifest note. Reply in chat (e.g. `TCK-00123 P2`) or edit the last column.",
        "",
        "Charter priority rules:",
        rules,
        "",
        "| # | Ticket | Site · lang | Subject — body | Label | PM |",
        "|---|---|---|---|---|---|",
    ]
    for i, t in enumerate(pick, 1):
        body = (t["subject"] + " — " + t["body"]).replace("|", "/").replace("\n", " ")
        lines.append(f"| {i} | {t['ticket_id']} | {t['site']} · {t['language']} | {body} | {t['priority']} | keep |")
    p = ROOT / "data" / "review" / "w2-priority-review.md"
    p.write_text("\n".join(lines) + "\n")
    return p
