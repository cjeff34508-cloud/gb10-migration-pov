"""ADR-011 pilot: 10 minutes of parallel synthetic-data generation on Nemotron (GB10), $0.
Measures aggregate throughput, JSON/schema validity, label distribution and sample quality."""

import concurrent.futures as cf
import json
import os
import random
import re
import threading
import time
import urllib.request

URL = os.environ.get("ATLAS_GEN_URL", "http://127.0.0.1:8711/v1/chat/completions")
MODEL, CONC, SECONDS = "nemotron-3.5-lightning", 8, int(os.environ.get("PILOT_SECONDS", "600"))
OUT = os.environ.get("PILOT_OUT", "pilot_out")
CATS = {
    "Access & Identity": "Identity Team",
    "Network & Wi-Fi": "Network Ops",
    "Endpoint": "Desktop Support",
    "Warehouse Devices": "Warehouse Systems",
    "WMS & Business Apps": "Apps Support",
    "Email & Collaboration": "Service Desk L1",
    "Security": "Security",
}
PRI = "P1 = site-wide outage or a warehouse line stopped; P2 = several users or a shift degraded; P3 = one user blocked; P4 = request / how-to"
SITES = ["Memphis DC", "Reno DC", "Laredo Cross-Dock", "Monterrey Warehouse", "Columbus DC", "HQ Dallas"]
KB_TOPICS = [
    ("VPN setup on company laptops", "all"),
    ("MFA reset policy", "all"),
    ("Handheld scanner Wi-Fi troubleshooting", "all"),
    ("Laptop refresh policy", "all"),
    ("Label printer jams on Zebra printers", "all"),
    ("WMS outage runbook", "it-staff"),
    ("Privileged access request procedure", "security"),
    ("Shared mailbox requests", "all"),
    ("Badge reader offline runbook", "it-staff"),
]
lock, stats, docs = threading.Lock(), {"calls": 0, "ok": 0, "bad": 0, "tokens": 0, "tickets": [], "by_task": {}}, []

TICKET_SCHEMA = {
    "type": "array",
    "minItems": 10,
    "maxItems": 10,
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["subject", "body", "requester_role", "site", "language", "category", "priority"],
        "properties": {
            "subject": {"type": "string"},
            "body": {"type": "string"},
            "requester_role": {"type": "string"},
            "site": {"enum": SITES},
            "language": {"enum": ["en", "es"]},
            "category": {"enum": list(CATS)},
            "priority": {"enum": ["P1", "P2", "P3", "P4"]},
        },
    },
}
QA_SCHEMA = {
    "type": "array",
    "minItems": 3,
    "maxItems": 3,
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["question", "answer", "source_quote"],
        "properties": {
            "question": {"type": "string"},
            "answer": {"type": "string"},
            "source_quote": {"type": "string"},
        },
    },
}


def chat(prompt, think=False, max_tokens=4096, schema=None):
    body = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "temperature": 0.9,
        "messages": [{"role": "user", "content": prompt}],
    }
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "out", "schema": schema}}
    if not think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    r = json.load(
        urllib.request.urlopen(
            urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600
        )
    )
    return (r["choices"][0]["message"].get("content") or ""), r.get("usage", {}).get("completion_tokens", 0)


def parse_json(text):
    m = re.search(r"(\[.*\]|\{.*\})", text, re.S)
    return json.loads(m.group(1)) if m else None


def task_tickets():
    n_es = random.choice([1, 2, 3])
    p = (
        f"You generate SYNTHETIC IT helpdesk tickets for Halcyon Freight, a fictional US/Mexico logistics company. Write 10 tickets.\n"
        f"Exactly {n_es} must be written in Spanish (language='es'), the rest in English. Vary tone, length, typos and detail like real users.\n"
        f"Allowed categories → assignment_group: {json.dumps(CATS)}.\nPriorities: {PRI}.\nSites: {SITES}.\n"
        "Return a JSON array of 10 objects with keys: subject, body, requester_role, site, language, category, priority."
    )
    text, tok = chat(p, schema=TICKET_SCHEMA)
    try:
        arr = json.loads(text)
    except Exception:
        arr = None
    good = isinstance(arr, list) and len(arr) == 10 and all(t.get("body") for t in arr)
    if good:
        for t in arr:
            t["assignment_group"] = CATS[t["category"]]  # derived by code, never by the model
    return "tickets", good, tok, (arr if good else text)


def task_kb():
    topic, aud = random.choice(KB_TOPICS)
    p = (
        f"Write a SYNTHETIC internal knowledge-base article for Halcyon Freight (fictional logistics company). Topic: {topic}. Audience: {aud}.\n"
        "350-600 words, markdown, with: a title line '# ...', a line 'Audience: <audience>', 'Last reviewed: <date in 2026>', numbered steps where relevant, "
        "and one concrete policy number or contact (e.g. ext. 4410). No preamble. Output only the article."
    )
    text, tok = chat(p)
    good = (
        text.lstrip().startswith("#")
        and re.search(r"audience", text, re.I) is not None
        and 250 <= len(text.split()) <= 800
    )
    if good:
        with lock:
            docs.append((topic, aud, text))
    return "kb", good, tok, {"topic": topic, "audience": aud, "words": len(text.split()), "text": text}


def task_qa(think):
    with lock:
        d = random.choice(docs) if docs else None
    if not d:
        return task_kb()
    topic, aud, text = d
    p = (
        "From the article below, write 3 question/answer pairs an employee might ask. Each answer must be fully supported by the article.\n"
        "Return a JSON array of objects with keys: question, answer, source_quote (an exact sentence copied from the article).\n\nARTICLE:\n"
        + text
    )
    out, tok = chat(p, think=think, schema=QA_SCHEMA)
    try:
        arr = json.loads(out)
    except Exception:
        arr = None
    norm = lambda x: re.sub(r"[\s*_`]+", " ", x).strip().lower()
    good = isinstance(arr, list) and len(arr) == 3 and all(norm(q["source_quote"]) in norm(text) for q in arr)
    return f"qa_think_{'on' if think else 'off'}", good, tok, (arr if isinstance(arr, list) else out[:400])


def worker(deadline, wid):
    rnd = random.Random(wid)
    while time.time() < deadline:
        r = rnd.random()
        try:
            kind, good, tok, payload = (
                task_tickets() if r < 0.55 else task_kb() if r < 0.85 else task_qa(think=rnd.random() < 0.4)
            )
        except Exception as e:
            kind, good, tok, payload = "error", False, 0, str(e)[:200]
        with lock:
            stats["calls"] += 1
            stats["tokens"] += tok
            stats["ok" if good else "bad"] += 1
            b = stats["by_task"].setdefault(kind, {"calls": 0, "ok": 0, "tokens": 0})
            b["calls"] += 1
            b["ok"] += good
            b["tokens"] += tok
            if kind == "tickets" and good:
                stats["tickets"].extend(payload)
            with open(f"{OUT}/samples.jsonl", "a") as f:
                f.write(json.dumps({"kind": kind, "valid": good, "tokens": tok, "payload": payload}) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    open(f"{OUT}/samples.jsonl", "w").close()
    t0 = time.time()
    deadline = t0 + SECONDS
    with cf.ThreadPoolExecutor(CONC) as ex:
        list(ex.map(lambda w: worker(deadline, w), range(CONC)))
    wall = time.time() - t0
    tk = stats["tickets"]
    dist = lambda k: {v: sum(1 for t in tk if t.get(k) == v) for v in sorted({t.get(k) for t in tk})}
    summary = {
        "wall_s": round(wall),
        "concurrency": CONC,
        "calls": stats["calls"],
        "valid": stats["ok"],
        "invalid": stats["bad"],
        "completion_tokens": stats["tokens"],
        "agg_tok_s": round(stats["tokens"] / wall, 1),
        "by_task": stats["by_task"],
        "tickets_valid": len(tk),
        "kb_docs_valid": len(docs),
        "ticket_priority": dist("priority"),
        "ticket_language": dist("language"),
        "ticket_category": dist("category"),
    }
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))
