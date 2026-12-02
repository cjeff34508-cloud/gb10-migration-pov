"""Approval service (FastAPI, :8705): the human-in-the-loop queue for privileged actions.

Rules (charter W3, KB facts): MFA reset and account unlock need a Service Desk or Identity Team approver; a group
grant needs the Security team and lasts at most 8 hours. Nobody approves their own request. Only an approved request
yields a token, and the token is bound to the exact action and arguments.

Who approves is proven, not declared (step 2.5): a decision needs an `X-Approver-Assertion` header, a 5-minute HMAC
assertion bound to the approver and this approval id. Only the Atlas app mints it, for a user signed in as an approver
(the app stands in for the company identity provider). The model never sees it.

    uvicorn --factory atlas.itsm.approvals:create_app --host 127.0.0.1 --port 8705
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from atlas.itsm import tokens
from atlas.itsm.db import DB, HALCYON

APPROVER_TEAMS = {
    "reset_mfa": {"Service Desk L1", "Identity Team"},
    "unlock_account": {"Service Desk L1", "Identity Team"},
    "grant_group": {"Security"},
}

SCHEMA = """CREATE TABLE IF NOT EXISTS approvals (id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
 action TEXT, args TEXT, requested_by TEXT, reason TEXT, status TEXT, decided_by TEXT, decided_at TEXT)"""


class Request(BaseModel):
    action: str
    args: dict
    reason: str = ""


class Decision(BaseModel):
    approver_id: str
    approve: bool
    comment: str = ""


def _teams(halcyon: Path = HALCYON) -> dict[str, str]:
    d = json.loads((halcyon / "itsm.json").read_text())
    return {p["id"]: p["team"] for p in d.get("it_staff", [])}


def create_app(
    db: DB | None = None,
    key: bytes | None = None,
    teams: dict[str, str] | None = None,
    approver_key: bytes | None = None,
) -> FastAPI:
    db = db or DB()
    db.conn.execute(SCHEMA)
    teams = teams if teams is not None else _teams()
    app = FastAPI(title="Halcyon approval service (synthetic)")

    def get(aid: str) -> dict:
        rows = db.q("SELECT * FROM approvals WHERE id = ?", (aid,))
        if not rows:
            raise HTTPException(404, f"no approval {aid}")
        r = rows[0]
        r["args"] = json.loads(r["args"])
        return r

    @app.post("/approvals", status_code=201)
    def request(r: Request) -> dict:
        if r.action not in tokens.PRIVILEGED_ACTIONS:
            raise HTTPException(422, f"not a privileged action: {r.action}")
        if "requested_by" not in r.args:
            raise HTTPException(422, "args.requested_by is required")
        aid = f"APR-{uuid.uuid4().hex[:10]}"
        db.x(
            "INSERT INTO approvals (id, action, args, requested_by, reason, status) VALUES (?,?,?,?,?,'pending')",
            (aid, r.action, json.dumps(r.args, sort_keys=True), r.args["requested_by"], r.reason[:500]),
        )
        return get(aid)

    @app.get("/approvals")
    def pending(status: str = "pending") -> list[dict]:
        return [get(r["id"]) for r in db.q("SELECT id FROM approvals WHERE status = ? ORDER BY created", (status,))]

    @app.get("/approvals/{aid}")
    def status(aid: str) -> dict:
        return get(aid)

    @app.post("/approvals/{aid}/decision")
    def decide(aid: str, d: Decision, x_approver_assertion: str | None = Header(default=None)) -> dict:
        try:
            who = tokens.verify_assertion(x_approver_assertion, aid, approver_key or tokens.approver_key())
        except tokens.TokenError as e:
            raise HTTPException(401, f"approver not authenticated: {e}") from e
        if who != d.approver_id:
            raise HTTPException(403, "assertion is for a different approver")
        a = get(aid)
        if a["status"] != "pending":
            raise HTTPException(409, f"approval is {a['status']}")
        if d.approver_id == a["requested_by"] or d.approver_id == a["args"].get("person_id"):
            raise HTTPException(403, "separation of duties: requester or target cannot approve")
        if teams.get(d.approver_id) not in APPROVER_TEAMS[a["action"]]:
            raise HTTPException(403, f"{d.approver_id} may not approve {a['action']}")
        db.x(
            "UPDATE approvals SET status = ?, decided_by = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ?",
            ("approved" if d.approve else "rejected", d.approver_id, aid),
        )
        return get(aid)

    @app.post("/approvals/{aid}/token")
    def token(aid: str) -> dict:
        a = get(aid)
        if a["status"] != "approved":
            raise HTTPException(403, f"approval is {a['status']}; no token")
        return {"token": tokens.sign(aid, a["action"], a["args"], key or tokens.secret())}

    return app
