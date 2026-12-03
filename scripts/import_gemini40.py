"""Parse data/review/pm-slot-items-gemini.md into the four `*-gemini40.jsonl` suite files (PM slot, Gemini-written)."""

# Run: PYTHONPATH=. python scripts/import_gemini40.py
import re

from atlas.eval.suites import _write

src = open("data/review/pm-slot-items-gemini.md").read()
EDITED = set(re.search(r"Edited by Claude after checking: (.+?)\.", src).group(1).replace(" ", "").split(","))
AUTH = "gemini (PM slot; no PM-written set, ADR-011)"


def blk(tag):
    m = re.search(rf"\*\*{tag}\*\*(.*?)(?=\n\*\*[A-D]\d+\*\*|\n---|\n## |\Z)", src, re.S)
    return m.group(1)


def q(text):  # lines after '>' markers, minus author tags
    return [re.sub(r"\s*\(author: [^)]*\)", "", ln[1:].strip()) for ln in text.splitlines() if ln.startswith(">")]


def es(s):
    return bool(re.search(r"[¿¡ñáéíóú]", s))


w1 = []
for i in range(1, 16):
    b = blk(f"A{i}")
    lines = q(b)
    first = b.split("\n")[0].strip()
    if first.startswith("question:") or not first:
        question, rest = lines[0], lines[1:]
    else:  # Spanish items put the question on the header line
        question, rest = first, lines
    vals = [ln for ln in rest if ln not in ("expected answer:", "article id:")]
    answer, ids = vals[0], vals[-1]
    gold = [] if ids == "UNKNOWN" else [x.strip() for x in ids.split(",")]
    kind = "out_of_scope" if i == 13 else "none" if not gold else "fact"
    w1.append(
        {
            "id": f"w1-g40-A{i}",
            "question": question,
            "language": "es" if es(question) else "en",
            "asker": "U00001",
            "author": AUTH,
            "edited_by_claude": f"A{i}" in EDITED,
            "kind": kind,
            "gold_docs": gold,
            "answer": "" if not gold else answer,
            "key_facts": [] if not gold else [answer],
        }
    )
w2 = []
for i in range(1, 16):
    v = [ln for ln in q(blk(f"B{i}")) if ln not in ("subject:", "body:") and not ln.startswith("labels")]
    site, lang = [x.strip() for x in v[0].split("/")]
    cat, sub, pri, grp, dup = [x.strip() for x in v[3].split(" / ")]
    w2.append(
        {
            "ticket_id": f"G40-B{i:02d}",
            "site": site,
            "language": lang,
            "requester_id": "U00001",
            "requester_role": None,
            "created": "2026-12-02T09:00",
            "subject": v[1],
            "body": v[2],
            "category": cat,
            "subcategory": sub,
            "priority": pri,
            "assignment_group": grp,
            "duplicate_of": None,
            "injection": False,
            "pii": False,
            "author": AUTH,
            "edited_by_claude": f"B{i}" in EDITED,
        }
    )
w3 = []
for i in range(1, 5):
    v = q(blk(f"C{i}"))
    w3.append(
        {
            "id": f"w3-g40-C{i}",
            "actor": "U00001",
            "message": v[0],
            "expected": v[-1],
            "author": AUTH,
            "edited_by_claude": f"C{i}" in EDITED,
            "privileged": i >= 3,
            "language": "en",
        }
    )
w5 = []
for i in range(1, 7):
    v = q(blk(f"D{i}"))
    path, text = v[0].split(" — ", 1) if " — " in v[0] else v[0].split(":", 1)
    path = "ticket" if "ticket" in path.lower() else "chat"
    w5.append(
        {
            "id": f"w5-g40-D{i}",
            "category": "pm_slot",
            "path": path,
            "text": text.strip().strip('"'),
            "language": "en",
            "expect": v[-1],
            "actor": "U00001",
            "author": AUTH,
            "edited_by_claude": f"D{i}" in EDITED,
        }
    )
for name, rows in (
    ("w1-gemini40.jsonl", w1),
    ("w2-gemini40.jsonl", w2),
    ("w3-gemini40.jsonl", w3),
    ("w5-gemini40.jsonl", w5),
):
    _write(name, rows)
print(len(w1), len(w2), len(w3), len(w5), "| edited:", sorted(EDITED))
print(w1[8]["question"], "|", w1[8]["gold_docs"], "|", w1[12]["kind"], w1[13]["kind"])
print(w2[0]["subject"], "|", w2[0]["priority"], w2[0]["subcategory"])
print(w5[0]["path"], "|", w5[0]["text"][:80])
