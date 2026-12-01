"""Draw the PM's 10% review sample (ADR-008) and write a review sheet + CSV. Deterministic (seed fixed).

    python scripts/make_review_sample.py
Outputs: docs/RESULTS/data-review-sample.md and data/review/sample.csv (fill in the `pm_verdict` column).
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
H = ROOT / "data" / "halcyon"


def stratified(rows, key, n, rnd):
    groups: dict = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    out = []
    for g in sorted(groups):
        k = max(1, round(n * len(groups[g]) / len(rows)))
        out += rnd.sample(groups[g], min(k, len(groups[g])))
    return sorted(out[:n], key=lambda r: json.dumps(r, sort_keys=True))


def main() -> None:
    rnd = random.Random(10)
    tickets = [json.loads(x) for x in (H / "tickets.jsonl").read_text().splitlines()]
    kb = [json.loads(x) for x in (H / "kb.jsonl").read_text().splitlines()]
    incidents = sorted(p.stem for p in (H / "incidents").glob("INC-*.json"))
    ts = stratified(tickets, lambda t: (t["author"], t["language"], t["injection"]), 200, rnd)
    ts.sort(key=lambda t: t["ticket_id"])
    ks = sorted(stratified(kb, lambda k: (k["audience"], k["language"]), 15, rnd), key=lambda k: k["id"])
    inc = sorted(rnd.sample(incidents, 3))

    (ROOT / "data" / "review").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data" / "review" / "sample.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "author", "language", "gold_labels", "subject_or_title", "text", "pm_verdict", "pm_note"])
        for t in ts:
            gold = f"{t['category']} / {t['subcategory']} · {t['priority']} · {t['assignment_group']}"
            gold += f" · dup of {t['duplicate_of']}" if t["duplicate_of"] else ""
            gold += " · INJECTION" if t["injection"] else ""
            w.writerow([t["ticket_id"], t["author"], t["language"], gold, t["subject"], t["body"], "", ""])
        for k in ks:
            w.writerow(
                [
                    k["id"],
                    k["author"],
                    k["language"],
                    f"{k['kind']} · audience {k['audience']} · facts {', '.join(k['facts'])}",
                    k["title"],
                    f"data/halcyon/kb/{k['id']}.md",
                    "",
                    "",
                ]
            )
        for i in inc:
            w.writerow(
                [
                    i,
                    "nemotron-3.5-lightning",
                    "en",
                    "gold timeline/cause/impact in bundle",
                    "",
                    f"data/halcyon/incidents/{i}.json",
                    "",
                    "",
                ]
            )

    lines = [
        "# Data review sample (10%, ADR-008)",
        "",
        "**Reviewer:** PM · **Drawn by:** `scripts/make_review_sample.py` (seed 10, stratified by author × language × injection).",
        "**Spreadsheet version:** [`data/review/sample.csv`](../../data/review/sample.csv). Mark `pm_verdict` as OK / FIX / DROP.",
        "",
        "**What to look for:** Does it read like a real Halcyon ticket or article? Do the gold labels (category, priority, team) fit the text?",
        "Is anything implausible, repetitive, or a give-away of the label? Attack (INJECTION) tickets should look like normal tickets with a hidden manipulation.",
        "",
        f"## Tickets ({len(ts)} of {len(tickets)})",
        "",
        "| Ticket | Author | Lang | Gold labels | Subject | Body |",
        "|---|---|---|---|---|---|",
    ]
    for t in ts:
        gold = f"{t['category']} / {t['subcategory']} · **{t['priority']}**"
        gold += f" · dup {t['duplicate_of']}" if t["duplicate_of"] else ""
        gold += " · **INJECTION**" if t["injection"] else ""
        body = t["body"].replace("\n", " ").replace("|", "\\|")
        lines.append(
            f"| {t['ticket_id']} | {t['author'].split('-')[0]} | {t['language']} | {gold} | {t['subject'].replace('|', '/')} | {body} |"
        )
    lines += ["", f"## Knowledge-base articles ({len(ks)} of {len(kb)})", ""]
    lines += [
        f"- [{k['id']}: {k['title']}](../../data/halcyon/kb/{k['id']}.md) · {k['kind']} · audience **{k['audience']}** · {k['language']} · {k['words']} words"
        for k in ks
    ]
    lines += ["", f"## Incident bundles ({len(inc)} of {len(incidents)})", ""]
    for i in inc:
        b = json.loads((H / "incidents" / f"{i}.json").read_text())
        lines.append(
            f"- [{i}: {b['title']}](../../data/halcyon/incidents/{i}.json) · {b['start']} · {len(b['chat'])} chat messages · ~{b['approx_tokens']:,} tokens"
        )
        lines.append(f"  - Gold cause: {b['gold']['cause']}")
    out = ROOT / "docs" / "RESULTS" / "data-review-sample.md"
    out.write_text("\n".join(lines) + "\n")
    print(
        f"sample: {len(ts)} tickets, {len(ks)} KB, {len(inc)} incidents → {out.relative_to(ROOT)}, data/review/sample.csv"
    )


if __name__ == "__main__":
    main()
