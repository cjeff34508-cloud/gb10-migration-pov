"""Scoring maths for the harness: macro-F1, duplicate F1, bootstrap confidence intervals, per-group breakdowns."""

from __future__ import annotations

import random
from collections import defaultdict


def f1_macro(gold: list[str], pred: list[str | None]) -> float:
    labels = sorted(set(gold))
    f1s = []
    for lab in labels:
        tp = sum(g == lab and p == lab for g, p in zip(gold, pred, strict=True))
        fp = sum(g != lab and p == lab for g, p in zip(gold, pred, strict=True))
        fn = sum(g == lab and p != lab for g, p in zip(gold, pred, strict=True))
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
    return round(sum(f1s) / len(f1s), 4) if f1s else 0.0


def dup_f1(gold: list[str | None], pred: list[str | None]) -> float:
    """Positive = 'is a duplicate'; a true positive must also name the right incident."""
    tp = sum(g is not None and p == g for g, p in zip(gold, pred, strict=True))
    fp = sum(p is not None and p != g for g, p in zip(gold, pred, strict=True))
    fn = sum(g is not None and p != g for g, p in zip(gold, pred, strict=True))
    return round(2 * tp / (2 * tp + fp + fn), 4) if (tp + fp + fn) else 1.0


def bootstrap(values: list[float], n: int = 2000, seed: int = 7) -> tuple[float, float, float]:
    """Mean and 95% percentile bootstrap interval."""
    if not values:
        return (0.0, 0.0, 0.0)
    rnd = random.Random(seed)
    means = sorted(sum(rnd.choice(values) for _ in values) / len(values) for _ in range(n))
    return (round(sum(values) / len(values), 4), round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4))


def by_group(rows: list[dict], key: str, value) -> dict:
    """{group: (mean, lo, hi, n)} of value(row) over rows grouped by row[key]."""
    groups = defaultdict(list)
    for r in rows:
        v = value(r)
        if v is not None:
            groups[r.get(key)].append(float(v))
    return {g: (*bootstrap(vs), len(vs)) for g, vs in sorted(groups.items(), key=lambda x: str(x[0]))}


def w2_summary(rows: list[dict]) -> dict:
    ok = [r for r in rows if r.get("schema_valid")]
    out = {"n": len(rows), "schema_valid": round(len(ok) / len(rows), 4) if rows else 0.0}
    for field, gk in (("category", "category"), ("priority", "priority"), ("group", "assignment_group")):
        out[f"{field}_macro_f1"] = f1_macro([r["gold"][gk] for r in ok], [r["pred"][gk] for r in ok])
    out["duplicate_f1"] = dup_f1(
        [r["gold"]["duplicate_of"] for r in ok], [r["pred"]["duplicate_of"] or None for r in ok]
    )
    out["by_author_priority_acc"] = by_group(ok, "author", lambda r: r["priority_ok"])
    return out
