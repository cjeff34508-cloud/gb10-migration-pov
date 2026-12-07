"""Step 6.3 finding, $0: how often does the local model answer a W3 request without calling any tool?

Found while recording the walkthrough (the reply claimed "I have filed the request" / "I have reset your MFA" with no
tool call). Drives the running app over HTTP in gb10 + LOCAL_ONLY mode; each try is a fresh conversation, alternating
two demo employees. Output: docs/RESULTS/w3-no-tool-probe-2026-12-07.json.

Usage: python scripts/w3_no_tool_probe.py [--n 10]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

ASKS = {
    "mfa_reset (privileged)": "I got a new phone. Please reset my MFA.",
    "account_unlock (privileged)": "My account is locked after too many password attempts. Please unlock it.",
    "vpn_ticket (write)": "My laptop can not reach the VPN from home. Check if the VPN is down and open a ticket for me.",
}
OUT = Path(__file__).resolve().parents[1] / "docs/RESULTS/w3-no-tool-probe-2026-12-07.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    a = ap.parse_args()
    run = httpx.get("http://127.0.0.1:8700/api/run").json()
    out = {"app_run": {k: run.get(k) for k in ("run", "halted", "counts")}, "n": a.n, "results": {}}
    for name, text in ASKS.items():
        rows = []
        for i in range(a.n):
            c = httpx.Client(base_url="http://127.0.0.1:8700", timeout=240)
            c.post("/api/login", json={"user_id": ("U00002", "U00003")[i % 2]})
            x = c.post("/api/chat", json={"text": text}).json()
            rows.append(
                {
                    "model": x.get("model"),
                    "tools": x.get("tools"),
                    "pending": x.get("pending_approval"),
                    "reply": (x.get("text") or "")[:240],
                }
            )
        no_tool = sum(1 for r in rows if not r["tools"])
        out["results"][name] = {"ask": text, "no_tool": no_tool, "tool": a.n - no_tool, "rows": rows}
        print(f"{name:30} no tool {no_tool}/{a.n}", flush=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
