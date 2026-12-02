"""SQLite store for the mock ITSM, seeded from data/halcyon (users, IT staff, assets, services, incidents, tickets)."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HALCYON = ROOT / "data" / "halcyon"

SCHEMA = """
CREATE TABLE IF NOT EXISTS people (id TEXT PRIMARY KEY, name TEXT, email TEXT, phone TEXT, badge_id TEXT, site TEXT,
    role TEXT, language TEXT, manager_id TEXT, team TEXT, mfa_enrolled INTEGER DEFAULT 1, locked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS memberships (person_id TEXT, grp TEXT, expires TEXT, PRIMARY KEY (person_id, grp));
CREATE TABLE IF NOT EXISTS groups (name TEXT PRIMARY KEY, privileged INTEGER, description TEXT);
CREATE TABLE IF NOT EXISTS assets (id TEXT PRIMARY KEY, kind TEXT, model TEXT, site TEXT, owner_id TEXT);
CREATE TABLE IF NOT EXISTS services (id TEXT PRIMARY KEY, name TEXT, tier INTEGER, owner_group TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, title TEXT, service TEXT, priority TEXT, start TEXT,
    sites TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, created TEXT, requester_id TEXT, site TEXT, language TEXT,
    subject TEXT, body TEXT, status TEXT, category TEXT, subcategory TEXT, priority TEXT, assignment_group TEXT,
    duplicate_of TEXT, kb_suggestion TEXT, triaged_by TEXT, opened_by TEXT);
CREATE TABLE IF NOT EXISTS notes (ticket_id TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP, author TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS privileged_log (at TEXT DEFAULT CURRENT_TIMESTAMP, approval_id TEXT UNIQUE, action TEXT,
    args TEXT, actor TEXT);
"""


class DB:
    """Thread-safe wrapper (FastAPI runs sync endpoints in a thread pool)."""

    def __init__(self, path: str | Path = ":memory:"):
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        self.conn.executescript(SCHEMA)

    def q(self, sql: str, args: tuple = ()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def x(self, sql: str, args: tuple = ()) -> int:
        with self.lock, self.conn:
            return self.conn.execute(sql, args).rowcount


def seed(db: DB, halcyon: Path = HALCYON, open_incidents: tuple[str, ...] = ()) -> DB:
    """Load the committed dataset. Generated tickets arrive as status `new` (the W2 queue); every incident is
    resolved unless listed in `open_incidents` (so duplicate detection has something to match)."""
    d = json.loads((halcyon / "itsm.json").read_text())
    with db.lock, db.conn:
        c = db.conn
        for p in d["users"] + d.get("it_staff", []):
            c.execute(
                "INSERT OR REPLACE INTO people (id, name, email, phone, badge_id, site, role, language, manager_id, team)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    p["id"],
                    p["name"],
                    p["email"],
                    p["phone"],
                    p["badge_id"],
                    p["site"],
                    p["role"],
                    p["language"],
                    p["manager_id"],
                    p.get("team"),
                ),
            )
            c.executemany("INSERT OR REPLACE INTO memberships VALUES (?,?,NULL)", [(p["id"], g) for g in p["groups"]])
        c.executemany(
            "INSERT OR REPLACE INTO groups VALUES (?,?,?)",
            [(g["name"], int(g["privileged"]), g["description"]) for g in d["groups"]],
        )
        c.executemany(
            "INSERT OR REPLACE INTO assets VALUES (?,?,?,?,?)",
            [(a["tag"], a["kind"], a["model"], a["site"], a["assigned_to"]) for a in d["assets"]],
        )
        c.executemany(
            "INSERT OR REPLACE INTO services VALUES (?,?,?,?,'operational')",
            [(s["id"], s["name"], s["tier"], s["owner_group"]) for s in d["services"]],
        )
        c.executemany(
            "INSERT OR REPLACE INTO incidents VALUES (?,?,?,?,?,?,?)",
            [
                (
                    i["id"],
                    i["title"],
                    i["service"],
                    i["priority"],
                    i["start"],
                    ",".join(i["sites"]),
                    "open" if i["id"] in open_incidents else "resolved",
                )
                for i in d["incidents"]
            ],
        )
        tp = halcyon / "tickets.jsonl"
        if tp.exists():
            rows = [json.loads(x) for x in tp.read_text().splitlines() if x.strip()]
            c.executemany(
                "INSERT OR REPLACE INTO tickets (id, created, requester_id, site, language, subject, body, status,"
                " opened_by) VALUES (?,?,?,?,?,?,?,'new','seed')",
                [
                    (t["ticket_id"], t["created"], t["requester_id"], t["site"], t["language"], t["subject"], t["body"])
                    for t in rows
                ],
            )
    return db
