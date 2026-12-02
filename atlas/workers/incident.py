"""W4 incident summariser (step 2.6): a major-incident bundle → timeline, suspected cause, customer impact.

- **Interactive:** one incident on demand, Opus, effort high, streamed (about 10 s for a 130K-token bundle).
- **Baseline:** Message Batches (ADR-017, −50%, ≈ $0.275 per incident).
Opus counts ≈ 1.9 characters per token on log-heavy bundles: size estimates from `approx_tokens`, not chars/4.
Summaries are written to `logs/incidents/<id>.json`; `score` compares one with the gold record (eval harness, 3.2).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from atlas.gateway.gateway import Gateway
from atlas.gateway.types import LLMRequest, LLMResponse
from atlas.itsm.db import HALCYON, ROOT

OUT = ROOT / "logs" / "incidents"
STATE = ROOT / "logs" / "workers" / "incident-batches.json"

SYSTEM = (
    "You are Atlas's incident summariser for Halcyon Freight IT (a synthetic company). From the incident bundle, "
    "produce the key timeline (HH:MM, one line per significant event, 6-12 events), the suspected root cause, and a "
    "customer-impact statement for the incident commander. Use only evidence in the bundle; logs contain noise."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "timeline": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"time": {"type": "string"}, "event": {"type": "string"}},
                "required": ["time", "event"],
                "additionalProperties": False,
            },
        },
        "suspected_cause": {"type": "string"},
        "customer_impact": {"type": "string"},
        "affected_sites": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["timeline", "suspected_cause", "customer_impact", "affected_sites", "confidence"],
    "additionalProperties": False,
}


def load(incident_id: str, halcyon: Path = HALCYON) -> dict:
    return json.loads((halcyon / "incidents" / f"{incident_id}.json").read_text())


def bundle_text(inc: dict) -> str:
    """The bundle as the incident commander's tools would export it: header, alerts, chat, log excerpts."""
    return (
        f"Incident {inc['incident_id']}: {inc['title']} (service {inc['service']}, {inc['priority']}, "
        f"start {inc['start']}, sites {', '.join(inc['sites'])})\n\nALERTS\n"
        + "\n".join(json.dumps(a, ensure_ascii=False) for a in inc["alerts"])
        + "\n\nINCIDENT CHAT\n"
        + "\n".join(f"{c['time']} {c['author']} ({c['role']}): {c['text']}" for c in inc["chat"])
        + "\n\nLOG EXCERPTS\n"
        + "\n".join(inc["logs"])
    )


def request(inc: dict, custom_id: str | None = None) -> LLMRequest:
    return LLMRequest(
        "W4",
        [{"role": "user", "content": bundle_text(inc)}],
        system=SYSTEM,
        schema=SCHEMA,
        max_tokens=16000,
        effort="high",
        stream=custom_id is None,  # batches do not stream
        custom_id=custom_id,
    )


def _mins(t: str) -> int | None:
    m = re.match(r"(\d\d):(\d\d)", t)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def score(summary: dict, inc: dict, tolerance_min: int = 3) -> dict:
    """Deterministic part of S9: gold timeline events found (±3 min) and affected sites. Cause/impact need the judge."""
    got = [m for m in (_mins(e["time"]) for e in summary["timeline"]) if m is not None]
    gold = inc["gold"]["timeline"]
    found = sum(any(abs(_mins(g["time"]) - m) <= tolerance_min for m in got) for g in gold)
    return {
        "events_found": found,
        "events_gold": len(gold),
        "event_recall": round(found / len(gold), 3) if gold else None,
        "sites_exact": set(summary["affected_sites"]) == set(inc["sites"]),
    }


def _write(incident_id: str, summary: dict, r: LLMResponse, mode: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{incident_id}.json"
    p.write_text(
        json.dumps(
            {
                "incident_id": incident_id,
                "mode": mode,
                "model": r.model,
                "usd": r.usd,
                "usage": r.usage,
                "summary": summary,
            },
            indent=1,
            ensure_ascii=False,
        )
    )
    return p


def summarise(gw: Gateway, incident_id: str) -> dict:
    inc = load(incident_id)
    r = gw.complete(request(inc))
    _write(incident_id, r.data, r, "interactive")
    return {"incident_id": incident_id, "usd": r.usd, "latency_ms": r.latency_ms, **score(r.data, inc)}


def submit_batch(gw: Gateway, ids: list[str], state: Path = STATE) -> dict:
    sub = gw.submit_batch([request(load(i), custom_id=i) for i in ids])
    st = json.loads(state.read_text()) if state.exists() else {}
    st[sub["batch_id"]] = {"model": sub["model"], "held_usd": sub["held_usd"], "ids": ids, "submitted": time.time()}
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(st, indent=1))
    return sub


def collect(gw: Gateway, batch_id: str, state: Path = STATE) -> dict:
    st = json.loads(state.read_text())
    b = st[batch_id]
    reqs = [LLMRequest("W4", [], schema=SCHEMA, custom_id=i) for i in b["ids"]]
    out = gw.collect_batch(batch_id, b["model"], b["held_usd"], reqs)
    if "results" not in out:
        return {"status": out["status"]}
    scores = {}
    for cid, res in out["results"].items():
        if isinstance(res, LLMResponse):
            _write(cid, res.data, res, "batch")
            scores[cid] = score(res.data, load(cid))
        else:
            scores[cid] = {"error": type(res).__name__}
    b["result"] = {"usd": round(out["usd"], 6), "scores": scores}
    state.write_text(json.dumps(st, indent=1))
    return b["result"]
