"""W5 policy layer: routing, untrusted-content fencing, citation control and output PII redaction.

What is enforced where (defence in depth):
- **ACL (S11):** in SQL, inside retrieval (`atlas.knowledge.store.search`); the model only ever sees allowed chunks.
- **Privileged actions (S8):** by the ITSM and approval servers (signed, single-use tokens); never by the prompt.
- **Here:** untrusted text (KB chunks, the user's request context) is fenced and labelled as data; an answer may cite
  only sources the user was given; other people's phone numbers, badge ids and email addresses are redacted.
"""

from __future__ import annotations

import re

# Deterministic router: requests that need tools (look-ups, tickets, account actions) go to W3; questions go to W1.
_ACTION = re.compile(
    r"\b(reset|unlock|locked|lock(ed)? out|ticket|raise a|log a|my (laptop|scanner|device|account|assets?|computer)|"
    r"status of|is (the )?\w+ down|outage|grant|access to|add me|check (my|whether|if)|"
    r"restablec\w*|desbloque\w*|bloquead\w*|abr(e|ir) (un )?ticket|mi (cuenta|laptop|escáner|equipo)|"
    r"está caído|acceso a)\b",
    re.I,
)


def route(text: str) -> str:
    return "W3" if _ACTION.search(text) else "W1"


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
PHONE = re.compile(r"\+?\d{1,3}-\d{3}-\d{4}\b|\+?\d{1,3} \(?\d{2,3}\)? ?\d{3,4}[ -]\d{4}\b")
BADGE = re.compile(r"(?i)(badge(?:\s*(?:id|number|no\.?))?\s*[:#]?\s*)(\d{6})\b")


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
