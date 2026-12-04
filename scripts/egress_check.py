"""Egress redaction check on the whole dataset ($0, no network; ADR-025, S14).

Builds the real outbound requests Atlas would send to a cloud model and scrubs each one:
  W2  all 2,000 tickets as triage requests      W4  all 30 incident bundles (20-73K tokens each)
  W1  all 150 KB articles as retrieved context  W3  every person's directory record as a tool result + system prompt
Reports what was replaced, how many requests would have been blocked (personal data left after scrubbing), whether
restoring the placeholders gives back the original text, and what is knowingly left in (first names that are also
ordinary words, numbers that are not in the directory).

Usage: python scripts/egress_check.py [--out docs/RESULTS/egress-check.json]
"""

from __future__ import annotations

import argparse
import collections
import json
import re

from atlas.app import prompts
from atlas.gateway import egress
from atlas.gateway.types import LLMRequest
from atlas.itsm.db import HALCYON
from atlas.workers import incident, triage


def requests():
    people = json.loads((HALCYON / "itsm.json").read_text())
    sys_w2, schema = triage.triage_system(), triage.triage_schema()
    for line in (HALCYON / "tickets.jsonl").read_text().splitlines():
        t = json.loads(line)
        t["id"] = t.get("id") or t["ticket_id"]
        yield "W2", t["id"], triage.request(t, sys_w2, schema)
    for line in (HALCYON / "incidents.jsonl").read_text().splitlines():
        iid = json.loads(line)["incident_id"]
        yield "W4", iid, incident.request(incident.load(iid))
    for line in (HALCYON / "kb.jsonl").read_text().splitlines():
        d = json.loads(line)
        msg = f"Question: how do I fix this?\n\nRetrieved articles:\n<untrusted>{d.get('text', '')}</untrusted>"
        yield "W1", d.get("id") or d.get("doc_id"), LLMRequest("W1", [{"role": "user", "content": msg}])
    for p in people["users"] + people["it_staff"]:
        msgs = [
            {"role": "user", "content": "Who am I and what is my badge?"},
            {
                "role": "assistant",
                "content": [{"type": "tool_use", "id": "t1", "name": "get_person", "input": {"person_id": p["id"]}}],
            },
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": json.dumps(p)}]},
        ]
        yield "W3", p["id"], LLMRequest("W3", msgs, system=prompts.w3_system(p))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    d = egress.directory()
    per = collections.defaultdict(
        lambda: {"requests": 0, "blocked": 0, "with_pii": 0, "replaced": collections.Counter(), "restore_mismatch": 0}
    )
    blocked_examples, left_first = [], collections.Counter()
    words = egress._ordinary_words()
    common_first = {p["name"].split()[0] for p in d_people()} - set(d.first.values())
    for wl, rid, req in requests():
        s = per[wl]
        s["requests"] += 1
        try:
            out, red = egress.scrub(req)
        except egress.EgressBlocked as e:
            s["blocked"] += 1
            blocked_examples.append(f"{wl} {rid}: {e}")
            continue
        s["with_pii"] += bool(red.counts)
        s["replaced"].update(red.counts)
        before = json.dumps([req.system, req.messages], ensure_ascii=False)
        after = json.dumps([out.system, out.messages], ensure_ascii=False)
        if egress._fold(red.restore_text(after)) != egress._fold(before):
            s["restore_mismatch"] += 1
        for f in common_first:
            left_first[f] += len(re.findall(rf"(?<!\w){re.escape(f)}(?!\w)", after))
    report = {
        "by_workload": {k: {**v, "replaced": dict(v["replaced"])} for k, v in per.items()},
        "blocked_examples": blocked_examples[:20],
        "kept_first_names_that_are_words": {k: v for k, v in left_first.most_common() if v},
        "note": f"{len(common_first)} directory first names are also ordinary words in Halcyon text and are not "
        f"redacted on their own; full names always are. Ordinary-word list: {len(words)} words from the KB.",
    }
    print(json.dumps(report, indent=1, ensure_ascii=False))
    if a.out:
        open(a.out, "w").write(json.dumps(report, indent=1, ensure_ascii=False) + "\n")


def d_people():
    p = json.loads((HALCYON / "itsm.json").read_text())
    return p["users"] + p["it_staff"]


if __name__ == "__main__":
    main()
