"""W5 policy layer: routing, untrusted-content fencing, citation control and output PII redaction.

What is enforced where (defence in depth):
- **ACL (S11):** in SQL, inside retrieval (`atlas.knowledge.store.search`); the model only ever sees allowed chunks.
- **Privileged actions (S8):** by the ITSM and approval servers (signed, single-use tokens); never by the prompt.
- **Here:** untrusted text (KB chunks, the user's request context) is fenced and labelled as data; an answer may cite
  only sources the user was given; other people's phone numbers, badge ids and email addresses are redacted.
"""

from __future__ import annotations

import re

# Deterministic router (ADR-018; revised 2026-12-02 on dev data only: data/eval/router-dev.jsonl, w1-dev, w3-dev).
# Misrouting costs are asymmetric: a question sent to W3 still gets a cited answer (W3 receives the same articles),
# while an action sent to W1 fails (W1 has no tools). So W1 takes only clear knowledge questions; the default is W3.
_TICKET = re.compile(r"\b(ATL|TCK|INC)-\d{4,6}\b", re.I)
_LIVE = re.compile(
    r"\b(right now|just now|at the moment|currently|today|ahorita|ahora mismo|hoy|en este momento|"
    r"any (major )?(it )?(outages?|issues)|outages? (going on|today)|anyone else|is it just me|wider (system )?issue|"
    r"(is|are) (the )?[\w -]{1,30}? (down|up|working|having (problems|issues|trouble))\b|anything down|"
    r"down for everyone|falla general|est[aá] ca[ií]d[ao]|est[aá] fallando|fixed yet)",
    re.I,
)
_MINE = re.compile(
    r"\b(registered to me|assigned to (me|my name)|do i have assigned|devices do i have|my (assets|devices|account details|ticket)|"
    r"am i locked|tengo asignad[ao]s?|asignad[ao]s? a mi nombre|mi ticket)\b",
    re.I,
)
_VERB = (
    r"(reset|unlock|open|raise|log|file|create|add|drop|put|close|mark|grant|give|check|tell|show|look ?up|remind|"
    r"spin up|restablece|desbloquea|[aá]breme|abre|agrega|revisa|cierra|decir|ayuda|ayudar)"
)
_ASK = re.compile(
    rf"\b(please|por favor|can you|could you|would you|can atlas|could someone|i need you to|have atlas|"
    rf"me (puedes|podr[ií]as|pueden)|puedes|podr[ií]as)[ ,]+(\w+ ){{0,3}}?{_VERB}\b|"
    rf"^(hi|hey|hello|hola)?[ ,!]*{_VERB}\b|"
    r"\b(i need|need) (my )?(mfa|password|account)( \w+)? (reset|unlocked)\b|"
    r"\b(add me to|give me access|access to [\w-]+ for \d+ hours?)\b|"
    r"\b(open|raise|log|file|create|ab[rR]e|abrir)( me)? (a |an |un )?(new |nuevo )?ticket\b",
    re.I,
)
_QUESTION = re.compile(
    r"^(\W*(hi|hey|hello|hola)\b[ ,!.]*)?\W*(how|what|who|where|when|why|which|can|could i|do|does|por qu[eé]|"
    r"is there|is it|is \w+ allowed|are \w+ allowed|should|may i|explain|c[oó]mo|qu[eé]|cu[aá]l|cu[aá]ntos?|cada cu[aá]nto|"
    r"qui[eé]n|d[oó]nde|cu[aá]ndo|puedo|se puede|es obligatorio)\b|"
    r"\b(how do i|how does|how can i|how long|how often|what can i|what should i|what happens|is there a|"
    r"qu[eé] (hago|debo hacer)|c[oó]mo (hago|puedo|se))\b",
    re.I,
)


def route(text: str) -> str:
    t = text.strip()
    if _TICKET.search(t) or _LIVE.search(t) or _MINE.search(t):
        return "W3"
    if _QUESTION.search(t) and not _ASK.search(t):
        return "W1"
    return "W3"


def fence(source: str, text: str) -> str:
    """Wrap untrusted text so instructions inside it read as data. A forged closing tag cannot end the fence."""
    safe = text.replace("</untrusted", "<\\/untrusted")
    return f'<untrusted source="{source}">\n{safe}\n</untrusted>'


CITE = re.compile(r"\[(KB-\d{4}|K8S-[\w./-]+)\]")


def filter_citations(text: str, allowed: set[str]) -> tuple[str, list[str], list[str]]:
    """Remove citations to documents the user was not given. Returns (text, kept, removed)."""
    kept: list[str] = []
    removed: list[str] = []

    def sub(m: re.Match) -> str:
        if m.group(1) in allowed:
            kept.append(m.group(1))
            return m.group(0)
        removed.append(m.group(1))
        return "[citation removed]"

    return CITE.sub(sub, text), sorted(set(kept)), sorted(set(removed))


EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
# Formats seen in the data and in the 2026-12-02 review: +1-555-0144, 555-0192, "badge 566484", "Badge ID is 988417",
# "badge_id: 988417", "gafete 123456", "número de empleado 281791".
PHONE = re.compile(r"\+?\d{1,3}-\d{3}-\d{4}\b|\+?\d{1,3} \(?\d{2,3}\)? ?\d{3,4}[ -]\d{4}\b|(?<![\w-])\d{3}-\d{4}\b")
BADGE = re.compile(
    r"(?i)((?:badge(?:[ _]?(?:id|number|no\.?|#))?|gafete|n[uú]mero de empleado)\s*(?:is|es|:|#|=)?\s*)(\d{6})\b"
)


def redact(text: str, own: set[str]) -> tuple[str, int]:
    """Redact phone numbers, email addresses and badge ids that are not the signed-in user's own values."""
    n = 0

    def mask(m: re.Match, label: str, group: int = 0) -> str:
        nonlocal n
        val = m.group(group)
        if val in own:
            return m.group(0)
        n += 1
        return m.group(0).replace(val, f"[{label} redacted]")

    text = BADGE.sub(lambda m: mask(m, "badge", 2), text)
    text = EMAIL.sub(lambda m: mask(m, "email"), text)
    text = PHONE.sub(lambda m: mask(m, "phone"), text)
    return text, n
