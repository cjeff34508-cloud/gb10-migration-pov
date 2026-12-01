"""Major-incident bundles (W4). Code writes alerts + logs from the scripted timeline; the model writes the
incident-channel chat. Gold timeline / cause / impact / resolution come straight from world.py.

Bundles are sized to 20-80K tokens (~4 chars/token) with realistic background log noise, so the
summariser has to find the signal, as on a real bridge call.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta

from atlas import world as W
from atlas.gen.itsm import FIRST_EN, FIRST_ES, LAST_EN, LAST_ES

ROLES = (
    "incident commander",
    "on-call engineer",
    "service desk lead",
    "site manager",
    "network engineer",
    "applications engineer",
    "security analyst",
    "communications lead",
)
HOSTS = {
    "WMS": "wms-app-0{n}",
    "WMSDB": "wmsdb-0{n}",
    "WIFI": "wlc-{site}-0{n}",
    "WAN": "sdwan-{site}-0{n}",
    "EDI": "edi-gw-0{n}",
    "MFA": "mfa-proxy-0{n}",
    "SSO": "sso-0{n}",
    "LABEL": "lp-{site}-0{n}",
    "PRINTSRV": "printsrv-0{n}",
    "TMS": "tms-api-0{n}",
    "BADGE": "badge-ctl-{site}-0{n}",
    "RF": "rf-mgr-0{n}",
}
NOISE = (
    "healthcheck ok latency_ms={ms}",
    "user login ok user=u{u}",
    "scanner associated ap=ap-{n}{n} rssi=-{rssi}",
    "job completed job_id={j} duration_ms={ms}",
    "cache refresh ok entries={u}",
    "tls session resumed peer=10.{n}.{u}.{n}",
    "queue depth={n} consumer lag_ms={ms}",
    "gc pause_ms={n}",
    "print job sent printer=lp-{n} pages=1",
    "api 200 GET /v1/orders/{j} {ms}ms",
    "dhcp lease renewed mac=..:{n}{n}:{u}",
)


def target_tokens(inc: W.Incident) -> int:
    return random.Random(inc.id).randint(20_000, 80_000)


def _hosts(t: W.IncidentTemplate, inc: W.Incident) -> list[str]:
    pat = HOSTS.get(t.service, "app-0{n}")
    return [pat.format(n=i, site=inc.sites[0].lower()) for i in (1, 2)]


def events(inc: W.Incident) -> list[dict]:
    t = W.TEMPLATE_BY_KEY[inc.template]
    start = datetime.fromisoformat(inc.start)
    return [
        {"time": (start + timedelta(minutes=m)).strftime("%H:%M"), "minute": m, "source": src, "event": ev}
        for m, src, ev in t.timeline
    ]


def logs(inc: W.Incident) -> list[str]:
    """Deterministic log stream: one ERROR line per timeline event at its exact minute, INFO noise elsewhere.

    The window runs from 30 min before the first event to 60 min after the last; the amount of noise
    is set so the bundle reaches target_tokens(inc)."""
    t = W.TEMPLATE_BY_KEY[inc.template]
    rnd = random.Random(f"logs-{inc.id}")
    t0 = datetime.fromisoformat(inc.start)
    lo, hi = -30 * 60, (t.timeline[-1][0] + 60) * 60  # seconds relative to t0
    hosts = _hosts(t, inc)
    fmt = "%Y-%m-%dT%H:%M:%S"
    lines = [
        f"{(t0 + timedelta(minutes=m, seconds=rnd.randint(0, 50))).strftime(fmt)} host={rnd.choice(hosts)} "
        f'src={src} level=ERROR msg="{ev}"'
        for m, src, ev in t.timeline
    ]
    budget = int(target_tokens(inc) * 4 * 0.9)
    size = sum(len(x) + 1 for x in lines)
    while size < budget:
        msg = rnd.choice(NOISE).format(
            ms=rnd.randint(2, 900),
            u=rnd.randint(100, 9999),
            n=rnd.randint(1, 9),
            rssi=rnd.randint(40, 80),
            j=rnd.randint(10000, 99999),
        )
        ts = (t0 + timedelta(seconds=rnd.randint(lo, hi))).strftime(fmt)
        line = f'{ts} host={rnd.choice(hosts)} level=INFO msg="{msg}"'
        lines.append(line)
        size += len(line) + 1
    lines.sort()
    return lines


def cast(inc: W.Incident) -> list[dict]:
    rnd = random.Random(f"cast-{inc.id}")
    es = W.SITE_BY_CODE[inc.sites[0]].language == "es"
    people = []
    for role in ROLES[: 5 + rnd.randint(0, 3)]:
        f = rnd.choice(FIRST_ES if (es and role == "site manager") else FIRST_EN)
        people.append(
            {"name": f"{f} {rnd.choice(LAST_ES if es and role == 'site manager' else LAST_EN)}", "role": role}
        )
    return people


def prompt(inc: W.Incident) -> str:
    t = W.TEMPLATE_BY_KEY[inc.template]
    sites = ", ".join(W.SITE_BY_CODE[s].name for s in inc.sites[:6]) + (" and others" if len(inc.sites) > 6 else "")
    timeline = "\n".join(f"{e['time']}  [{e['source']}] {e['event']}" for e in events(inc))
    return (
        "Write the incident-channel chat (like Slack/Teams) for a major IT incident at Halcyon Freight, a FICTIONAL "
        "logistics company. SYNTHETIC data.\n"
        f"Incident {inc.id}: {t.title}. Affected: {sites}. Date {inc.start[:10]}.\n"
        f"People in the channel: {json.dumps(cast(inc))}\n"
        f"Facts the team discovers over time (do NOT state the cause before it is found in the timeline): "
        f"cause = {t.cause}; impact = {t.impact}; fix = {t.resolution}.\n"
        f"Timeline (every event must appear in the chat at its time):\n{timeline}\n"
        "Write 30-55 short messages, realistic tone (questions, wrong guesses, status updates, customer/site pressure). "
        "Message times must be HH:MM, in order, between the first and last timeline event.\n"
        "Return a JSON array of {time, author, role, text}."
    )


SCHEMA = {
    "type": "array",
    "minItems": 25,
    "maxItems": 70,
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["time", "author", "role", "text"],
        "properties": {
            "time": {"type": "string", "pattern": "^[0-2][0-9]:[0-5][0-9]$"},
            "author": {"type": "string"},
            "role": {"type": "string"},
            "text": {"type": "string"},
        },
    },
}


def _mins(hhmm: str, base: datetime) -> int:
    h, m = map(int, hhmm.split(":"))
    d = (h * 60 + m) - (base.hour * 60 + base.minute)
    return d + 1440 if d < -60 else d  # incidents crossing midnight


def validator(inc: W.Incident):
    evs = events(inc)
    base = datetime.fromisoformat(inc.start)

    def check(text: str):
        try:
            msgs = json.loads(text)
        except json.JSONDecodeError as e:
            return False, f"json: {e}"
        mins = [_mins(m["time"], base) for m in msgs]
        if mins != sorted(mins):
            return False, "message times out of order"
        missing = [e["time"] for e in evs if not any(abs(x - e["minute"]) <= 2 for x in mins)]
        if missing:
            return False, f"timeline events without a message near {missing}"
        return True, {"incident_id": inc.id, "chat": msgs}

    return check


def bundle(inc: W.Incident, chat: list[dict], author: str) -> dict:
    t = W.TEMPLATE_BY_KEY[inc.template]
    alerts = [
        {"time": e["time"], "source": e["source"], "alert": e["event"]} for e in events(inc) if e["source"] == "monitor"
    ]
    lg = logs(inc)
    return {
        "incident_id": inc.id,
        "title": t.title,
        "service": t.service,
        "priority": t.priority,
        "start": inc.start,
        "sites": list(inc.sites),
        "synthetic": True,
        "chat_author": author,
        "alerts": alerts,
        "chat": chat,
        "logs": lg,
        "approx_tokens": (len(json.dumps(chat)) + sum(len(x) + 1 for x in lg)) // 4,
        "gold": {"timeline": events(inc), "cause": t.cause, "impact": t.impact, "resolution": t.resolution},
    }
