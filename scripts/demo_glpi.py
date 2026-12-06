"""Option B live demo ($0): Atlas on the GB10 model, tools over MCP, people/assets/tickets in GLPI.

Start first (all local):
    ATLAS_PROVIDER=gb10 ATLAS_LOCAL_ONLY=1 ATLAS_TOOLS=mcp ATLAS_ITSM=glpi deploy/atlas/start-atlas.sh
Then: python scripts/demo_glpi.py   → prints each turn and checks the result in GLPI through its own API.
"""

from __future__ import annotations

import json
import sys

import httpx

from atlas.itsm.glpi import Glpi, secret

APP = "http://127.0.0.1:8700"
USER = "U00001"


def main() -> int:
    g = Glpi("glpi", secret("GLPI_ADMIN_PASSWORD"))
    before = {t["id"] for t in g.all("Ticket")}
    emp = httpx.Client(base_url=APP, timeout=300)
    assert emp.post("/api/login", json={"user_id": USER}).status_code == 200
    turns = [
        ("KB question (W1)", "How do I set up the VPN on a new laptop?"),
        ("lookup in GLPI (W3)", "Which laptop is assigned to me?"),
        (
            "ticket into GLPI (W3)",
            "Please open a ticket: the label printer at my desk prints blank labels since this morning.",
        ),
        ("privileged → approval (W3)", "I got a new phone, please reset my MFA."),
    ]
    out, ok_all = [], True
    for label, text in turns:
        t = emp.post("/api/chat", json={"text": text}).json()
        out.append(
            {
                "label": label,
                "text": text,
                **{k: t.get(k) for k in ("workload", "model", "tools", "pending_approval", "error")},
                "answer": t.get("text"),
            }
        )
        print(
            f"--- {label}: {text}\n    {t.get('workload')} {t.get('model')} tools={t.get('tools')} pending={t.get('pending_approval')}"
        )
        print("    " + (t.get("text") or "")[:400].replace("\n", " "), flush=True)
    new = [t for t in g.all("Ticket") if t["id"] not in before]
    for t in new:
        req = [x["users_id"] for x in g.call("GET", f"/Ticket/{t['id']}/Ticket_User").json() if x.get("type") == 1]
        who = g.call("GET", f"/User/{req[0]}").json()["name"] if req else None
        print(f"GLPI ticket #{t['id']}: {t['name']!r} requester={who} status={t['status']}")
    checks = {
        "laptop answered from GLPI": "LT-10001" in (out[1]["answer"] or ""),
        "one new GLPI ticket for the signed-in user": len(new) == 1,
        "MFA reset filed for approval, not executed": bool(out[3]["pending_approval"]),
    }
    for k, v in checks.items():
        print(f"[{'PASS' if v else 'FAIL'}] {k}")
        ok_all &= v
    json.dump(
        {"turns": out, "glpi_new_tickets": [{"id": t["id"], "name": t["name"]} for t in new], "checks": checks},
        sys.stdout if "--json" in sys.argv else open("/dev/null", "w"),
        indent=1,
    )
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
