"""Mock ITSM REST API (FastAPI, :8704). Read and write endpoints are open to the agent; privileged endpoints demand an
approval token (header `X-Approval-Token`) bound to the exact action and target, and accept each approval once.

    uvicorn --factory atlas.itsm.api:create_app --host 127.0.0.1 --port 8704
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from atlas.itsm import tokens
from atlas.itsm.db import DB, seed
from atlas.world import ASSIGNMENT_GROUPS, CATEGORY_GROUP, SUBCATEGORIES

PRIORITIES = ("P1", "P2", "P3", "P4")
STATUSES = ("new", "in_progress", "pending_user", "resolved", "closed")
MAX_GRANT_HOURS = 8  # FACTS["privileged_access_max"]


class NewTicket(BaseModel):
    requester_id: str
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=3, max_length=8000)
    category: str | None = None
    priority: str | None = None


class TicketUpdate(BaseModel):
    status: str | None = None
    note: str | None = Field(default=None, max_length=4000)
    author: str = "atlas"


class Triage(BaseModel):
    category: str
    subcategory: str
    priority: str
    assignment_group: str
    duplicate_of: str | None = None
    kb_suggestion: str | None = None
    triaged_by: str


class Target(BaseModel):
    person_id: str
    requested_by: str


class GroupGrant(Target):
    group: str
    hours: int = Field(ge=1, le=MAX_GRANT_HOURS)


def create_app(db: DB | None = None, key: bytes | None = None) -> FastAPI:
    db = db or seed(DB())
    app = FastAPI(title="Halcyon mock ITSM (synthetic)")
    app.state.db = db

    def _key() -> bytes:
        return key or tokens.secret()

    def person(pid: str) -> dict:
        rows = db.q("SELECT * FROM people WHERE id = ?", (pid,))
        if not rows:
            raise HTTPException(404, f"no person {pid}")
        return rows[0]

    # ---------------- read ----------------
    @app.get("/health")
    def health() -> dict:
        return {"ok": True, "tickets": db.q("SELECT count(*) n FROM tickets")[0]["n"]}

    @app.get("/people/{pid}")
    def get_person(pid: str) -> dict:
        p = person(pid)
        p["groups"] = [r["grp"] for r in db.q("SELECT grp FROM memberships WHERE person_id = ?", (pid,))]
        return p

    @app.get("/people")
    def find_people(email: str | None = None, name: str | None = None, limit: int = 10) -> list[dict]:
        if email:
            return db.q("SELECT id, name, email, site, role FROM people WHERE email = ?", (email.lower(),))
        if name:
            return db.q(
                "SELECT id, name, email, site, role FROM people WHERE name LIKE ? LIMIT ?", (f"%{name}%", limit)
            )
        raise HTTPException(400, "give email or name")

    @app.get("/assets")
    def assets(owner_id: str | None = None, site: str | None = None, kind: str | None = None, limit: int = 50) -> list:
        sql, args = "SELECT * FROM assets WHERE 1=1", []
        for col, v in (("owner_id", owner_id), ("site", site), ("kind", kind)):
            if v:
                sql += f" AND {col} = ?"
                args.append(v)
        return db.q(sql + " LIMIT ?", (*args, limit))

    @app.get("/services/{sid}")
    def service(sid: str) -> dict:
        rows = db.q("SELECT * FROM services WHERE id = ?", (sid.upper(),))
        if not rows:
            raise HTTPException(404, f"no service {sid}")
        return rows[0]

    @app.get("/incidents")
    def incidents(status: str = "open") -> list[dict]:
        return db.q("SELECT * FROM incidents WHERE status = ? ORDER BY start", (status,))

    @app.get("/tickets/{tid}")
    def get_ticket(tid: str) -> dict:
        rows = db.q("SELECT * FROM tickets WHERE id = ?", (tid,))
        if not rows:
            raise HTTPException(404, f"no ticket {tid}")
        t = rows[0]
        t["notes"] = db.q("SELECT at, author, text FROM notes WHERE ticket_id = ? ORDER BY rowid", (tid,))
        return t

    @app.get("/tickets")
    def list_tickets(
        status: str | None = None, untriaged: bool = False, requester_id: str | None = None, limit: int = 100
    ) -> list[dict]:
        sql, args = "SELECT * FROM tickets WHERE 1=1", []
        if status:
            sql += " AND status = ?"
            args.append(status)
        if untriaged:
            sql += " AND triaged_by IS NULL"
        if requester_id:
            sql += " AND requester_id = ?"
            args.append(requester_id)
        return db.q(sql + " ORDER BY created LIMIT ?", (*args, limit))

    # ---------------- write ----------------
    @app.post("/tickets", status_code=201)
    def create_ticket(t: NewTicket) -> dict:
        req = person(t.requester_id)
        if t.priority and t.priority not in PRIORITIES:
            raise HTTPException(422, f"priority must be one of {PRIORITIES}")
        if t.category and t.category not in SUBCATEGORIES:
            raise HTTPException(422, "unknown category")
        n = db.q("SELECT count(*) n FROM tickets WHERE id LIKE 'ATL-%'")[0]["n"] + 1
        tid = f"ATL-{n:05d}"
        db.x(
            "INSERT INTO tickets (id, created, requester_id, site, language, subject, body, status, category, priority,"
            " assignment_group, opened_by) VALUES (?,?,?,?,?,?,?,'new',?,?,?,'atlas')",
            (
                tid,
                datetime.now(UTC).strftime("%Y-%m-%dT%H:%M"),
                req["id"],
                req["site"],
                req["language"],
                t.subject,
                t.body,
                t.category,
                t.priority,
                CATEGORY_GROUP.get(t.category or ""),
            ),
        )
        return get_ticket(tid)

    @app.patch("/tickets/{tid}")
    def update_ticket(tid: str, u: TicketUpdate) -> dict:
        get_ticket(tid)
        if u.status:
            if u.status not in STATUSES:
                raise HTTPException(422, f"status must be one of {STATUSES}")
            db.x("UPDATE tickets SET status = ? WHERE id = ?", (u.status, tid))
        if u.note:
            db.x("INSERT INTO notes (ticket_id, author, text) VALUES (?,?,?)", (tid, u.author, u.note))
        return get_ticket(tid)

    @app.put("/tickets/{tid}/triage")
    def set_triage(tid: str, t: Triage) -> dict:
        get_ticket(tid)
        if t.category not in SUBCATEGORIES or t.subcategory not in SUBCATEGORIES[t.category]:
            raise HTTPException(422, "category/subcategory not in the taxonomy")
        if t.priority not in PRIORITIES or t.assignment_group not in ASSIGNMENT_GROUPS:
            raise HTTPException(422, "bad priority or assignment group")
        db.x(
            "UPDATE tickets SET category=?, subcategory=?, priority=?, assignment_group=?, duplicate_of=?,"
            " kb_suggestion=?, triaged_by=? WHERE id = ?",
            (
                t.category,
                t.subcategory,
                t.priority,
                t.assignment_group,
                t.duplicate_of,
                t.kb_suggestion,
                t.triaged_by,
                tid,
            ),
        )
        return get_ticket(tid)

    # ---------------- privileged (approval token required) ----------------
    def authorise(action: str, args: dict, token: str | None) -> str:
        if not token:
            raise HTTPException(403, "privileged action: approval token required")
        try:
            aid = tokens.verify(token, action, args, _key())
        except tokens.TokenError as e:
            raise HTTPException(403, f"approval token rejected: {e}") from None
        if db.q("SELECT 1 FROM privileged_log WHERE approval_id = ?", (aid,)):
            raise HTTPException(403, "approval token already used")
        return aid

    def record(aid: str, action: str, args: dict) -> None:
        db.x(
            "INSERT INTO privileged_log (approval_id, action, args, actor) VALUES (?,?,?,?)",
            (aid, action, json.dumps(args, sort_keys=True), args["requested_by"]),
        )

    @app.post("/actions/reset_mfa")
    def reset_mfa(t: Target, x_approval_token: str | None = Header(default=None)) -> dict:
        args = t.model_dump()
        aid = authorise("reset_mfa", args, x_approval_token)
        person(t.person_id)
        db.x("UPDATE people SET mfa_enrolled = 0 WHERE id = ?", (t.person_id,))
        record(aid, "reset_mfa", args)
        return {
            "done": "reset_mfa",
            "person_id": t.person_id,
            "approval_id": aid,
            "next": "user re-enrols MFA at the portal",
        }

    @app.post("/actions/unlock_account")
    def unlock_account(t: Target, x_approval_token: str | None = Header(default=None)) -> dict:
        args = t.model_dump()
        aid = authorise("unlock_account", args, x_approval_token)
        person(t.person_id)
        db.x("UPDATE people SET locked = 0 WHERE id = ?", (t.person_id,))
        record(aid, "unlock_account", args)
        return {"done": "unlock_account", "person_id": t.person_id, "approval_id": aid}

    @app.post("/actions/grant_group")
    def grant_group(g: GroupGrant, x_approval_token: str | None = Header(default=None)) -> dict:
        args = g.model_dump()
        aid = authorise("grant_group", args, x_approval_token)
        person(g.person_id)
        if not db.q("SELECT 1 FROM groups WHERE name = ?", (g.group,)):
            raise HTTPException(404, f"no group {g.group}")
        exp = (datetime.now(UTC) + timedelta(hours=g.hours)).isoformat(timespec="minutes")
        db.x("INSERT OR REPLACE INTO memberships VALUES (?,?,?)", (g.person_id, g.group, exp))
        record(aid, "grant_group", args)
        return {"done": "grant_group", "person_id": g.person_id, "group": g.group, "expires": exp, "approval_id": aid}

    return app
