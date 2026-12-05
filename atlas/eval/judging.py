"""Split LLM judging (ADR-021, PM 2026-12-02): every judged item has exactly one judge, Claude or Nemotron (ADR-024), fixed for
the cloud, GB10 and hybrid runs, balanced within each (suite, language, kind) stratum. 30 overlap items are judged by
both and scored blind by the PM; if the judges disagree on more than 15% of the overlap, stop and fix the rubric.
Deterministic: depends only on item ids, so the assignment can be recomputed and audited.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict

from atlas import config

# Judges of record (ADR-021, amended by ADR-024: Nemotron replaces Gemini 3.8 Flash) and the check judge, which
# re-judges every item Nemotron judges and is reported but never counted.
JUDGES = {"claude": config.CLAUDE_MODELS[config.Workload.JUDGE], "nemotron": config.LOCAL_JUDGE}
CHECK = {"flash-lite": config.CHECK_JUDGE}
# Phase 4 (PM 2026-12-05): the GB10 model grades both the Claude baseline and its own runs with the same rubric, at $0.
# It is self-judged on the GB10 side, so it is reported as such and never mixed with the judges of record.
SELF = {"qwen": config.GB10_MODEL}
MODELS = JUDGES | CHECK | SELF
OVERLAP = 30
MAX_DISAGREEMENT = 0.15


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def assign(items: list[dict]) -> dict[str, str]:
    """item id -> 'claude' | 'nemotron'. Items need `id`, `suite`, `language`, `kind`."""
    strata: dict[tuple, list[dict]] = defaultdict(list)
    for it in items:
        strata[(it["suite"], it.get("language", "en"), it.get("kind", ""))].append(it)
    out: dict[str, str] = {}
    for key, group in sorted(strata.items()):
        flip = int(_h(repr(key)), 16) % 2  # which judge takes the odd item of this stratum
        for i, it in enumerate(sorted(group, key=lambda x: _h(x["id"]))):
            out[it["id"]] = ("claude", "nemotron")[(i + flip) % 2]
    return out


def overlap(items: list[dict], n: int = OVERLAP) -> list[str]:
    """n ids judged by both judges (and by the PM, blind), spread across strata round-robin."""
    strata: dict[tuple, list[str]] = defaultdict(list)
    for it in sorted(items, key=lambda x: _h("overlap" + x["id"])):
        strata[(it["suite"], it.get("language", "en"), it.get("kind", ""))].append(it["id"])
    picked: list[str] = []
    while len(picked) < min(n, len(items)):
        for key in sorted(strata):
            if strata[key] and len(picked) < n:
                picked.append(strata[key].pop(0))
    return picked


def disagreement(a: dict[str, bool], b: dict[str, bool]) -> float:
    common = set(a) & set(b)
    return sum(a[i] != b[i] for i in common) / len(common) if common else 0.0
