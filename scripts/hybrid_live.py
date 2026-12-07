"""Step 5.1 live hybrid check (PM approved 2026-12-07: cap $1.50 Claude; GPU).

Exercises the real ADR-032 code paths with the GB10 model up and Claude/Gemini behind it:
  A. hybrid runs: W1 first 50 test items, all W3 scenarios, W2 first 50 tickets (real-time), W4 smallest incident.
  B. drills: local outage (dead local URL) on 5 W1 items -> cloud; W2 chain with Claude failing -> Gemini;
     W4 with Claude failing -> GB10; LOCAL_ONLY on 20 W1 + 10 W3 items -> no cloud call, blocks audited.
Every part has its own RunGuard; caps sum to $1.45. Results: runs/hybrid-live/, audit per part, summary JSON.

Usage: (secrets in env) PYTHONPATH=. python scripts/hybrid_live.py
"""

from __future__ import annotations

import json
import time
from collections import Counter

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway.costs import Audit
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

RUN = "hybrid-live"
D = harness.RUNS / RUN
HYB = {"ATLAS_PROVIDER": "hybrid"}
DEAD = {"ATLAS_VLLM_URL": "http://127.0.0.1:8799/v1"}  # nothing listens here: a local outage
W4_ITEM = "INC-260026"  # smallest bundle (cost)


class ClaudeDown:
    def complete(self, req, model):
        raise RuntimeError("simulated Claude outage (drill)")


def log(m):
    print(f"{time.strftime('%H:%M:%S')} {m}", flush=True)


def gw(part: str, cap: float, env: dict | None = None, adapters: dict | None = None):
    guard = RunGuard(f"{RUN}-{part}", cap, max_consecutive_errors=50, refusals="rate")
    audit = Audit(D / f"audit-{part}.jsonl")
    return Gateway(config.load(HYB | (env or {})), adapters=adapters, audit=audit, run=guard), guard


def audit_stats(part: str) -> dict:
    p = D / f"audit-{part}.jsonl"
    rows = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    calls = [r for r in rows if "backend" in r]
    return {
        "calls_by_backend": dict(Counter(f"{r['backend']}:{r['outcome']}" for r in calls)),
        "escalated": dict(Counter(r["escalated"] for r in calls if r.get("escalated"))),
        "blocked": dict(Counter(r["reason"] for r in rows if r.get("event") == "escalation_blocked")),
        "cloud_usd": round(sum(r.get("usd") or 0 for r in calls if r["backend"] != "vllm"), 4),
    }


def part(name, cap, suite, items, env=None, adapters=None, fn=None):
    g, guard = gw(name, cap, env, adapters)
    h = harness.Harness(g, runner._retriever())
    t0 = time.monotonic()
    rows = (fn or getattr(h, suite))(items)
    harness.save(RUN if name == suite else f"{RUN}-{name}", suite, rows)
    s = audit_stats(name) | {
        "items": len(rows),
        "errors": sum(1 for r in rows if r.get("error")),
        "wall_s": round(time.monotonic() - t0),
        "guard": {"spent": round(guard.spent, 4), "cap": cap, "halted": guard.halted},
    }
    log(f"{name}: {json.dumps(s)}")
    return s


def main():
    D.mkdir(parents=True, exist_ok=True)
    w1 = runner._items("w1", "test")
    w2 = runner._items("w2", "test")
    w3 = runner._items("w3", "test")
    w4 = [it for it in runner._items("w4", "test") if it["id"] == W4_ITEM]
    out = {}
    out["w1"] = part("w1", 0.30, "w1", w1[:50])
    out["w3"] = part("w3", 0.30, "w3", w3)
    out["w2"] = part("w2", 0.05, "w2", w2[:50])
    out["w4"] = part("w4", 0.70, "w4", w4)
    out["drill_local_outage"] = part("drill_local_outage", 0.05, "w1", w1[50:55], env=DEAD)
    out["drill_w2_chain"] = part("drill_w2_chain", 0.01, "w2", w2[50:55], env=DEAD, adapters={"claude": ClaudeDown()})
    # the guard reserves Opus worst case before the simulated outage fires; nothing can be spent (ClaudeDown)
    out["drill_w4_fallback"] = part("drill_w4_fallback", 1.00, "w4", w4, adapters={"claude": ClaudeDown()})
    lo = {"ATLAS_LOCAL_ONLY": "1"}
    out["local_only_w1"] = part("local_only_w1", 0.01, "w1", w1[:20], env=lo)
    out["local_only_w3"] = part("local_only_w3", 0.01, "w3", w3[:10], env=lo)
    out["claude_usd_total"] = round(
        sum(v["guard"]["spent"] for v in out.values() if isinstance(v, dict) and "guard" in v), 4
    )
    (harness.RUNS.parent / "hybrid-live-2026-12-07.json").write_text(json.dumps(out, indent=1))
    log(f"done; spent ${out['claude_usd_total']}")


if __name__ == "__main__":
    main()
