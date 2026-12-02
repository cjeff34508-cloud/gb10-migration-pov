"""Workers CLI. Every command that calls Claude needs an explicit --cap (USD): it runs under a RunGuard (ADR-016)
with halt-on-first-refusal, so no paid run starts without a stated ceiling. PM approval of a written estimate first.

    python -m atlas.workers triage poll --cap 0.05 [--every 300]      # new tickets (needs ITSM :8704)
    python -m atlas.workers triage backlog --limit 50 --cap 0.05       # Message Batches
    python -m atlas.workers triage collect BATCH_ID --cap 0.05
    python -m atlas.workers incident summarise INC-260022 --cap 1.00   # Opus, streamed
    python -m atlas.workers incident batch INC-260001 INC-260002 --cap 1.00
    python -m atlas.workers incident collect BATCH_ID --cap 1.00
"""

from __future__ import annotations

import argparse
import json
import os

from atlas import config
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="atlas.workers")
    ap.add_argument("worker", choices=["triage", "incident"])
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--cap", type=float, required=True, help="per-run cap in USD (required for any paid command)")
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--every", type=int, default=0, help="poll interval in seconds (0 = once)")
    a = ap.parse_args(argv)
    run = RunGuard(f"workers-{a.worker}-{a.cmd}", a.cap)
    gw = Gateway(config.load(), run=run)
    if a.worker == "triage":
        import httpx

        from atlas.workers import triage

        itsm = httpx.Client(base_url=os.environ.get("ATLAS_ITSM_URL", "http://127.0.0.1:8704"), timeout=30)
        if a.cmd == "poll":
            out = triage.poll_forever(gw, itsm, a.every) if a.every else triage.poll_once(gw, itsm)
        elif a.cmd == "backlog":
            out = triage.submit_backlog(gw, itsm, a.limit)
        elif a.cmd == "collect":
            out = triage.collect(gw, itsm, a.args[0])
        else:
            raise SystemExit(f"unknown triage command {a.cmd}")
    else:
        from atlas.workers import incident

        if a.cmd == "summarise":
            out = [incident.summarise(gw, i) for i in a.args]
        elif a.cmd == "batch":
            out = incident.submit_batch(gw, a.args)
        elif a.cmd == "collect":
            out = incident.collect(gw, a.args[0])
        else:
            raise SystemExit(f"unknown incident command {a.cmd}")
    print(json.dumps({"result": out, "run": run.summary() | {"events": len(run.events)}}, indent=1, default=str))


if __name__ == "__main__":
    main()
