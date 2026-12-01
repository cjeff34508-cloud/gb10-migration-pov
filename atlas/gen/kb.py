"""Knowledge-base articles: the spec (title, audience, facts) comes from world.py; the model writes the prose.

Every required fact is given verbatim and checked afterwards, so articles never contradict the
company facts register and Q&A gold answers can be verified against it.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from atlas import world as W
from atlas.gen.tickets import language_of

WORDS = {
    "policy": (300, 650),
    "how-to": (220, 550),
    "troubleshooting": (280, 650),
    "runbook": (380, 800),
    "known-error": (200, 500),
}
OWNER = {"security": "Security", "it-staff": "IT Operations", "all": "IT Service Desk"}


def prompt(a: W.KBArticle, reviewed: str) -> str:
    svc = W.SERVICE_BY_ID.get(a.service) if a.service else None
    lang = "Spanish (Mexico)" if a.language == "es" else "English"
    facts = (
        "\n".join(f"- {W.FACTS[k]}" for k in a.facts) or "- (no fixed facts; stay consistent with normal IT practice)"
    )
    lo, hi = WORDS[a.kind]
    reader = {
        "all": "any Halcyon employee, including warehouse staff on handheld devices",
        "it-staff": "IT support engineers (L2)",
        "security": "the Security team only",
    }[a.audience]
    return (
        f"Write an internal knowledge-base article for Halcyon Freight, a FICTIONAL US/Mexico logistics company. "
        f"This is SYNTHETIC training data.\n"
        f"Title: {a.title}\nType: {a.kind}\nReader: {reader}\nLanguage: {lang}\n"
        + (f"System: {svc.name} (tier {svc.tier}, owned by {svc.owner_group})\n" if svc else "")
        + f"Length: {lo}-{hi} words.\n"
        f"These company facts MUST appear, stated exactly as written (you may translate them if the article is Spanish):\n{facts}\n"
        "Format (markdown, no preamble, nothing after the article):\n"
        f"# {a.title}\nAudience: {a.audience}\nOwner: {OWNER[a.audience]}\nLast reviewed: {reviewed}\n\n"
        "then sections with headings; numbered steps where the reader must do something; a short 'When to contact IT' "
        "section for employee-facing articles. Use realistic, specific details (screens, menu names, error messages) but "
        "invent no new policies, numbers or phone extensions beyond the facts above."
    )


def _norm(s: str) -> str:
    return re.sub(r"[\s*_`>#-]+", " ", s.lower()).strip()


_STOP = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "at",
    "for",
    "by",
    "with",
    "is",
    "are",
    "be",
    "it",
    "their",
    "its",
    "after",
    "within",
    "otherwise",
    "only",
    "every",
    "plus",
    "if",
    "than",
    "from",
    "then",
}


def _words(s: str) -> list[str]:
    return [w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower()) if w not in _STOP and len(w) > 2]


_NUMBER_WORDS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
}


def _digits(text: str) -> str:
    return re.sub(
        r"\b(" + "|".join(_NUMBER_WORDS) + r")\b", lambda m: _NUMBER_WORDS[m.group(1).lower()], text, flags=re.I
    )


def fact_present(fact: str, text: str, threshold: float = 0.85, coverage: float = 0.75) -> bool:
    """True if the fact is stated in the article.

    Accepts (a) the fact verbatim or near-verbatim in one window, or (b) a reworded/reordered statement:
    every number in the fact appears AND >= `coverage` of its content words appear in the article.
    Pilot lesson (2026-12-01): Nemotron states compound facts across two sentences; window matching
    alone rejected correct articles.
    """
    text = _digits(text).replace("\u2013", "-").replace("\u2014", "-")  # spelled numbers, en/em dashes
    f, t = _norm(fact), _norm(text)
    if f in t:
        return True
    # Numbers are the part of a policy that must never drift (a wrong lockout window is a wrong policy),
    # so every number in the fact must appear before any fuzzy match is accepted.
    numbers = re.findall(r"\d+", fact)
    if not all(re.search(rf"(?<!\d){x}(?!\d)", text) for x in numbers):
        return False
    n = len(f)
    for i in range(0, max(1, len(t) - n + 1), max(1, n // 4)):
        if SequenceMatcher(None, f, t[i : i + n + n // 5]).ratio() >= threshold:
            return True
    need = set(_words(fact))
    have = set(_words(text))
    if len(need) <= 4 and numbers:
        # Short, number-heavy facts ("24x7 for P1/P2; 6:00-22:00 Central ...") carry their meaning in the
        # numbers already verified above; require at least one of the few remaining words (2026-12-01 run fix).
        coverage = 1 / len(need)
    return bool(need) and len(need & have) / len(need) >= coverage


def validator(a: W.KBArticle, reviewed: str):
    lo, hi = WORDS[a.kind]

    def check(text: str):
        body = text.strip()
        if body.startswith("```"):
            body = body.strip("`").removeprefix("markdown").strip()
        if not body.startswith("# "):
            return False, "missing '# title' first line"
        if not re.search(rf"^\W*audience\W*:\W*{re.escape(a.audience)}", body, re.I | re.M):
            return False, "audience header missing or wrong"
        words = len(body.split())
        if not int(lo * 0.8) <= words <= int(hi * 1.3):
            return False, f"length {words} words (want {lo}-{hi})"
        if a.language == "en" and language_of(body) != "en":
            return False, "wrong language"
        if a.language == "es" and language_of(body) != "es":
            return False, "wrong language"
        if a.language == "en":
            missing = [k for k in a.facts if not fact_present(W.FACTS[k], body)]
        else:  # translated facts can't be matched verbatim; their numbers and names must survive translation
            missing = [
                k
                for k in a.facts
                if not all(tok in body for tok in re.findall(r"\d+|HLC-[A-Z]+|MC3300|ZT411", W.FACTS[k]))
            ]
        if missing:
            return False, f"facts missing: {missing}"
        return True, {
            "id": a.id,
            "title": a.title,
            "kind": a.kind,
            "service": a.service,
            "category": a.category,
            "audience": a.audience,
            "language": a.language,
            "facts": list(a.facts),
            "last_reviewed": reviewed,
            "words": words,
            "text": body,
        }

    return check
