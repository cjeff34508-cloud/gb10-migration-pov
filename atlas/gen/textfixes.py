"""Corrections to generated KB text (2026-12-02 review, ADR-022), applied to the articles and, identically, to any
eval answer key quoting them, so key facts stay verbatim.

- KB-0075 said the user's number on file "ends in 4410", which is the service desk's own extension.
- 33 articles used halcyonfreight.com, a registrable real-world domain; the PoV uses the reserved .example TLD.
"""

from __future__ import annotations

import re

FIXES: list[tuple[re.Pattern, str]] = [
    (
        re.compile(r"\s*The number on file ends in \**4410\** \(external: \+1-555-0140\)\."),
        " The service desk calls you back on the phone number on file.",
    ),
    (re.compile(r"number on file,? \(?ending in \**4410\**\)?"), "phone number on file"),
    (re.compile(r"halcyonfreight\.com"), "halcyon-freight.example"),
]


def fix(text: str) -> str:
    for pat, new in FIXES:
        text = pat.sub(new, text)
    return text
