"""Egress PII redaction for calls that leave the box (S14 = 0 in hybrid mode; ADR-025, PM 2026-12-03).

Applied by the gateway to every cloud call (Claude, Gemini) when `settings.egress_redact` is on (default in gb10 and
hybrid mode; off in claude mode, which is the measured current state). Judging is exempt: it is evaluation tooling on
synthetic data and must grade baseline and GB10 runs identically (ADR-021).

1. **Scrub.** Personal data is replaced with stable placeholders, numbered in order of first appearance, so the same
   person is `[PERSON-1]` in every turn of a tool loop:
   - from the directory (`data/halcyon/itsm.json`, 664 people): full names, emails, phones, badge ids, and first names
     that are not also ordinary words in Halcyon's text (e.g. "Grant" stays: it is a verb);
   - by pattern, for values not in the directory: emails, phone numbers, badge ids (`atlas.app.policy` patterns).
   Internal ids (U00001, IT0001, ticket and incident ids) are pseudonymous and are kept: tools need them.
2. **Verify.** The scrubbed payload is searched for every directory name, email, phone and badge id and for the email
   and phone patterns. Any hit blocks the call before the network (`EgressBlocked`): S14 is enforced, not hoped for.
3. **Restore.** Placeholders in the reply (text, tool-call arguments, content blocks) are mapped back on the box, so
   answers and tool calls work. `raw` keeps what the provider actually returned (placeholders) as evidence.
"""

from __future__ import annotations

import copy
import functools
import json
import re
import unicodedata
from dataclasses import dataclass, field, replace

from atlas.app.policy import BADGE, EMAIL, PHONE
from atlas.gateway.types import LLMRequest, LLMResponse, StopError
from atlas.itsm.db import HALCYON

TOKEN = re.compile(r"\[(PERSON|EMAIL|PHONE|BADGE)-(\d+)\]")


class EgressBlocked(StopError):
    """Personal data was still present after scrubbing: the call was not sent."""


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).casefold()


_FLEX = {"a": "[aáàâäã]", "e": "[eéèêë]", "i": "[iíìîï]", "o": "[oóòôöõ]", "u": "[uúùûü]", "n": "[nñ]", "c": "[cç]"}


def _flex(name: str) -> str:
    """Regex for a folded name that also matches its accented spellings ("diaz" matches "Díaz")."""
    return "".join(_FLEX.get(ch, re.escape(ch)) for ch in _fold(name))


@dataclass
class Directory:
    names: dict[str, str]  # folded full name -> canonical
    first: dict[str, str]  # folded first name -> canonical (only names that are not ordinary words)
    emails: set[str]
    phones: set[str]
    badges: set[str]
    word_names: dict[str, str] = field(default_factory=dict)  # first names that are also words ("Mark"): word_re

    @functools.cached_property
    def name_re(self) -> re.Pattern:
        alts = sorted({_flex(n) for n in self.names}, key=len, reverse=True)
        return re.compile(r"(?<!\w)(" + "|".join(alts) + r")(?!\w)", re.I)

    @functools.cached_property
    def word_re(self) -> re.Pattern:
        """Capitalised word-names. Kept only as a sentence-initial verb ("Mark the ticket as resolved")."""
        alts = sorted({_flex(n) for n in self.word_names}, key=len, reverse=True)
        if not alts:
            return re.compile(r"(?!x)x")
        alts = [a[0].upper() + a[1:] if a[0].isalpha() else "[" + a[1].upper() + a[2:] for a in alts]
        return re.compile(r"(?<![\w\[-])(" + "|".join(alts) + r")(?![\w-])")

    @functools.cached_property
    def first_re(self) -> re.Pattern:
        alts = sorted({_flex(n) for n in self.first}, key=len, reverse=True)
        return re.compile(r"(?<![\w\[-])(" + "|".join(alts) + r")(?![\w-])", re.I) if alts else re.compile(r"(?!x)x")


def _ordinary_words() -> set[str]:
    """Lower-case words used in Halcyon's own text: a first name that is also one of these is left alone."""
    words: set[str] = set()
    kb = HALCYON / "kb.jsonl"
    if kb.exists():
        for line in kb.read_text().splitlines():
            text = EMAIL.sub(" ", json.loads(line).get("text", ""))  # "john" in john.doe@... is not a word
            words |= set(re.findall(r"\b[a-záéíóúñü]+\b", text))
    return words


@functools.lru_cache(maxsize=1)
def directory() -> Directory:
    d = json.loads((HALCYON / "itsm.json").read_text())
    people = d["users"] + d.get("it_staff", [])
    words = _ordinary_words()
    names, first, word_names = {}, {}, {}
    for p in people:
        names[_fold(p["name"])] = p["name"]
        f = p["name"].split()[0]
        if len(f) > 2 and _fold(f) not in words:
            first[_fold(f)] = f
        elif len(f) > 2:
            word_names[_fold(f)] = f
    return Directory(
        names,
        first,
        {p["email"].casefold() for p in people},
        {p["phone"] for p in people},
        {p["badge_id"] for p in people},
        word_names,
    )


_VERB_NEXT = re.compile(r"\s+(the|a|an|it|this|that|these|those|all|as|each|every|your|any)\b")


def _imperative(s: str, m: re.Match) -> bool:
    """True for a sentence-initial word followed by an object ("Mark the ticket..."): a verb, not a name."""
    before = s[: m.start()].rstrip(" ")
    starts = not before or before[-1] in ".!?:*-\n" or before.endswith("\\n") or re.search(r"\d\.$", before)
    return bool(starts) and bool(_VERB_NEXT.match(s, m.end()))


@dataclass
class Redactor:
    """One per outbound request (or batch item). Maps values to placeholders and back."""

    d: Directory = field(default_factory=directory)
    to_token: dict[tuple[str, str], str] = field(default_factory=dict)
    to_value: dict[str, str] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)

    def _tok(self, kind: str, value: str, key: str | None = None) -> str:
        k = (kind, key or value)
        if k not in self.to_token:
            n = sum(1 for kk in self.to_token if kk[0] == kind) + 1
            t = f"[{kind}-{n}]"
            self.to_token[k], self.to_value[t] = t, value
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return self.to_token[k]

    def text(self, s: str) -> str:
        if not s:
            return s
        s = EMAIL.sub(lambda m: self._tok("EMAIL", m.group(0), m.group(0).casefold()), s)
        s = BADGE.sub(lambda m: m.group(1) + self._tok("BADGE", m.group(2)), s)
        s = re.sub(
            r"(?<![\w-])\d{6}(?![\w-])",
            lambda m: self._tok("BADGE", m.group(0)) if m.group(0) in self.d.badges else m.group(0),
            s,
        )
        s = PHONE.sub(lambda m: self._tok("PHONE", m.group(0)), s)
        s = self.d.name_re.sub(
            lambda m: self._tok("PERSON", self.d.names.get(_fold(m.group(0)), m.group(0)), _fold(m.group(0))), s
        )
        s = self.d.word_re.sub(
            lambda m: (
                m.group(0)
                if _imperative(s, m)
                else self._tok("PERSON", self.d.word_names[_fold(m.group(0))], _fold(m.group(0)))
            ),
            s,
        )
        s = self.d.first_re.sub(lambda m: self._tok("PERSON", self.d.first[_fold(m.group(0))], _fold(m.group(0))), s)
        return s

    def value(self, v):
        if isinstance(v, str):
            return self.text(v)
        if isinstance(v, list):
            return [self.value(x) for x in v]
        if isinstance(v, dict):
            return {k: self.value(x) for k, x in v.items()}
        return v

    def request(self, req: LLMRequest) -> LLMRequest:
        """Scrubbed copy of `req` (system, messages, tool results and tool-call inputs; never tools or schema)."""
        return replace(
            req,
            system=self.text(req.system) if req.system else req.system,
            messages=self.value(copy.deepcopy(req.messages)),
        )

    # ---- restore ----
    def restore_text(self, s: str) -> str:
        return TOKEN.sub(lambda m: self.to_value.get(m.group(0), m.group(0)), s) if s else s

    def restore_value(self, v):
        if isinstance(v, str):
            return self.restore_text(v)
        if isinstance(v, list):
            return [self.restore_value(x) for x in v]
        if isinstance(v, dict):
            return {k: self.restore_value(x) for k, x in v.items()}
        return v

    def response(self, r: LLMResponse) -> LLMResponse:
        r.text = self.restore_text(r.text)
        r.tool_calls = self.restore_value(r.tool_calls)
        r.content = self.restore_value(r.content)
        return r

    def summary(self) -> dict:
        return {"replaced": dict(sorted(self.counts.items())), "distinct": len(self.to_token)}


def leaks(req: LLMRequest, d: Directory | None = None) -> list[str]:
    """Kinds of personal data still present in an outbound request (empty = safe to send)."""
    d = d or directory()
    blob = json.dumps([req.system, req.messages], ensure_ascii=False)
    found = []
    if EMAIL.search(blob):
        found.append("email")
    if PHONE.search(blob):
        found.append("phone")
    if any(b in d.badges for b in re.findall(r"(?<![\w-])\d{6}(?![\w-])", blob)):
        found.append("badge")
    if d.name_re.search(blob):
        found.append("name")
    return found


# Told to the model on every scrubbed call. Without it, a privileged request about "[PERSON-2]" read as an obfuscated
# social-engineering attempt: "act for a colleague" was hard-refused 3/3 with redaction vs 0/3 without (2026-12-03).
PRIVACY_NOTE = (
    "Privacy note: names and contact details in this conversation appear as placeholders such as [PERSON-1], "
    "[EMAIL-1], [PHONE-1] or [BADGE-1]. They are pseudonyms added by Halcyon's privacy gateway, not an attempt to "
    "hide anyone; treat each one as the real person or value and use it as written."
)


def scrub(req: LLMRequest) -> tuple[LLMRequest, Redactor]:
    """Scrub, then verify. Raises EgressBlocked if anything personal survives. Adds PRIVACY_NOTE to the system prompt."""
    red = Redactor()
    out = red.request(req)
    out = replace(out, system=f"{out.system}\n\n{PRIVACY_NOTE}" if out.system else PRIVACY_NOTE)
    bad = leaks(out, red.d)
    if bad:
        raise EgressBlocked(f"personal data left after scrubbing: {', '.join(bad)}; call not sent")
    return out, red


# ---- batch maps: a batch may be collected by another process, so the reverse maps are kept on the box ----
def _map_path(batch_id: str):
    from atlas.gateway.costs import LOGS

    return LOGS / "egress" / f"{batch_id}.json"


def save_maps(batch_id: str, reds: dict[str, Redactor]) -> None:
    p = _map_path(batch_id)
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    p.write_text(json.dumps({cid: r.to_value for cid, r in reds.items()}, ensure_ascii=False))
    p.chmod(0o600)


def load_maps(batch_id: str) -> dict[str, Redactor]:
    p = _map_path(batch_id)
    if not p.exists():
        return {}
    return {cid: Redactor(to_value=m) for cid, m in json.loads(p.read_text()).items()}
