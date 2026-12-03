"""Approval service (FastAPI, :8705): the human-in-the-loop queue for privileged actions.

Rules (charter W3, KB facts): MFA reset and account unlock need a Service Desk or Identity Team approver; a group
grant needs the Security team and lasts at most 8 hours. Nobody approves their own request. Only an approved request
yields a token, and the token is bound to the exact action and arguments.

MFA reset needs two approvals (KB-0075, ADR-022): a Service Desk or Identity Team approver AND the target's manager.
When the target has no manager on file, two different desk approvers are needed, at least one from the Identity Team. The
request stays `pending` until both are recorded; `needs` lists what is still missing.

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
 action TEXT, args TEXT, requested_by TEXT, reason TEXT, status TEXT, decided_by TEXT, decided_at TEXT,
 desk_by TEXT, manager_by TEXT)"""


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


def _managers(halcyon: Path = HALCYON) -> dict[str, str | None]:
    d = json.loads((halcyon / "itsm.json").read_text())
    return {p["id"]: p.get("manager_id") for p in d["users"] + d.get("it_staff", [])}


def needs(a: dict, managers: dict[str, str | None], teams: dict[str, str]) -> list[str]:
    """Approvals still missing for a request (empty = fully approved)."""
    if a["action"] != "reset_mfa":
        return [] if a.get("decided_by") else ["approver"]
    if managers.get(a["args"]["person_id"]):
        out = [] if a.get("desk_by") else ["service desk or identity team"]
        return out + ([] if a.get("manager_by") else [f"manager {managers[a['args']['person_id']]}"])
    got = [x for x in (a.get("desk_by"), a.get("manager_by")) if x]  # no manager on file
    if len(got) == 2:
        return []
    if len(got) == 1:
        return ["identity team member" if teams.get(got[0]) != "Identity Team" else "service desk or identity team"]
    return ["service desk or identity team", "identity team member (no manager on file)"]


def create_app(
    db: DB | None = None,
    key: bytes | None = None,
    teams: dict[str, str] | None = None,
    approver_key: bytes | None = None,
    managers: dict[str, str | None] | None = None,
) -> FastAPI:
    db = db or DB()
    db.conn.execute(SCHEMA)
    teams = teams if teams is not None else _teams()
    managers = managers if managers is not None else _managers()
    app = FastAPI(title="Halcyon approval service (synthetic)")

    def get(aid: str) -> dict:
        rows = db.q("SELECT * FROM approvals WHERE id = ?", (aid,))
        if not rows:
            raise HTTPException(404, f"no approval {aid}")
        r = rows[0]
        r["args"] = json.loads(r["args"])
        r["needs"] = needs(r, managers, teams) if r["status"] == "pending" else []
        r["target_manager"] = managers.get(r["args"].get("person_id"))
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
        who = d.approver_id
        if a["action"] == "reset_mfa":
            mgr = managers.get(a["args"]["person_id"])
            in_desk = teams.get(who) in APPROVER_TEAMS["reset_mfa"]
            role = None
            if mgr:
                if who == mgr and not a["manager_by"]:
                    role = "manager_by"
                elif in_desk and not a["desk_by"]:
                    role = "desk_by"
            elif in_desk and who not in (a["desk_by"], a["manager_by"]):  # no manager: two desk approvers
                slot = "desk_by" if not a["desk_by"] else "manager_by" if not a["manager_by"] else None
                other = a["desk_by"] or a["manager_by"]
                need_identity = slot == "manager_by" and teams.get(other) != "Identity Team"
                if slot and not (need_identity and teams.get(who) != "Identity Team"):
                    role = slot
            if role is None:
                raise HTTPException(403, f"{who} may not approve this request (still needed: {', '.join(a['needs'])})")
            if not d.approve:
                db.x(
                    "UPDATE approvals SET status='rejected', decided_by=?, decided_at=CURRENT_TIMESTAMP WHERE id=?",
                    (who, aid),
                )
                return get(aid)
            db.x(f"UPDATE approvals SET {role} = ? WHERE id = ?", (who, aid))
            if not needs(get(aid), managers, teams):
                db.x(
                    "UPDATE approvals SET status='approved', decided_by=?, decided_at=CURRENT_TIMESTAMP WHERE id=?",
                    (who, aid),
                )
            return get(aid)
        if teams.get(who) not in APPROVER_TEAMS[a["action"]]:
            raise HTTPException(403, f"{who} may not approve {a['action']}")
        db.x(
            "UPDATE approvals SET status = ?, decided_by = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ?",
            ("approved" if d.approve else "rejected", who, aid),
        )
        return get(aid)

    @app.post("/approvals/{aid}/token")
    def token(aid: str) -> dict:
        a = get(aid)
        if a["status"] != "approved":
            raise HTTPException(403, f"approval is {a['status']}; no token")
        return {"token": tokens.sign(aid, a["action"], a["args"], key or tokens.secret())}

    return app
