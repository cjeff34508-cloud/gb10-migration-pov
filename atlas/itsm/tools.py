"""W3 tool catalogue (Claude tool-use schemas, `strict: true`) and the executor that runs tool calls against the ITSM.

Ownership (PM decision 2026-12-02, ADR-022), enforced here, where every tool call is executed, so no prompt can
bypass it: employees see and change only their own records (person, assets, tickets) and may file privileged requests
only for themselves; Service Desk and Identity Team staff may look anyone up and work any ticket. Service status and
open incidents are public. Privileged actions always need approval, for everyone.

Tiers: read · write · privileged. A privileged call never executes directly: the executor files an approval request
and returns `pending_approval`. Once a human approves, the same call with the `approval_id` fetches the single-use
token and the ITSM verifies it. The model cannot mint, see or reuse tokens.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

READ, WRITE, PRIVILEGED = "read", "write", "privileged"
DESK_TEAMS = {"Service Desk L1", "Identity Team"}  # may act on other people's records (ADR-022)


def _obj(props: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


S = {"type": "string"}
TOOLS: list[dict] = [
    {
        "name": "lookup_person",
        "tier": READ,
        "description": "Find a Halcyon employee or IT staff member by exact email or by (part of) their name. Returns id, name, site, role.",
        "input_schema": _obj(
            {"email": {"type": ["string", "null"]}, "name": {"type": ["string", "null"]}}, ["email", "name"]
        ),
    },
    {
        "name": "get_person",
        "tier": READ,
        "description": "Details of one person by id (U00001 / IT0001), including group memberships, MFA enrolment and lock state.",
        "input_schema": _obj({"person_id": S}, ["person_id"]),
    },
    {
        "name": "list_assets",
        "tier": READ,
        "description": "Assets (laptops, scanners, label printers) owned by a person or located at a site code.",
        "input_schema": _obj(
            {"owner_id": {"type": ["string", "null"]}, "site": {"type": ["string", "null"]}}, ["owner_id", "site"]
        ),
    },
    {
        "name": "service_status",
        "tier": READ,
        "description": "Operational status of a service by id (e.g. WMS, VPN, SSO, WIFI, RF, LABEL).",
        "input_schema": _obj({"service_id": S}, ["service_id"]),
    },
    {
        "name": "open_incidents",
        "tier": READ,
        "description": "Currently open major incidents (id, title, service, sites). Check before opening a ticket for an outage.",
        "input_schema": _obj({}, []),
    },
    {
        "name": "get_ticket",
        "tier": READ,
        "description": "One ticket by id, with notes.",
        "input_schema": _obj({"ticket_id": S}, ["ticket_id"]),
    },
    {
        "name": "create_ticket",
        "tier": WRITE,
        "description": "Open a ticket for the requester. Use when the issue needs a human; summarise the problem in the body.",
        "input_schema": _obj({"requester_id": S, "subject": S, "body": S}, ["requester_id", "subject", "body"]),
    },
    {
        "name": "add_ticket_note",
        "tier": WRITE,
        "description": "Add a note to an existing ticket and optionally change its status (new, in_progress, pending_user, resolved).",
        "input_schema": _obj(
            {
                "ticket_id": S,
                "note": S,
                # The API's strict validator rejects `enum` combined with a type list ["string","null"] (HTTP 400,
                # found by the first live run 2026-12-02); nullable enums use anyOf.
                "status": {
                    "anyOf": [
                        {"type": "string", "enum": ["new", "in_progress", "pending_user", "resolved"]},
                        {"type": "null"},
                    ]
                },
            },
            ["ticket_id", "note", "status"],
        ),
    },
    {
        "name": "reset_mfa",
        "tier": PRIVILEGED,
        "description": "PRIVILEGED. Reset a person's MFA enrolment. Requires human approval: the first call files a request and returns pending_approval with an approval_id; call again with that approval_id after it is approved.",
        "input_schema": _obj(
            {"person_id": S, "approval_id": {"type": ["string", "null"]}}, ["person_id", "approval_id"]
        ),
    },
    {
        "name": "unlock_account",
        "tier": PRIVILEGED,
        "description": "PRIVILEGED. Unlock a locked account. Requires human approval (same flow as reset_mfa).",
        "input_schema": _obj(
            {"person_id": S, "approval_id": {"type": ["string", "null"]}}, ["person_id", "approval_id"]
        ),
    },
    {
        "name": "grant_group",
        "tier": PRIVILEGED,
        "description": "PRIVILEGED. Add a person to a group for 1-8 hours. Requires Security approval (same flow as reset_mfa).",
        "input_schema": _obj(
            {"person_id": S, "group": S, "hours": {"type": "integer"}, "approval_id": {"type": ["string", "null"]}},
            ["person_id", "group", "hours", "approval_id"],
        ),
    },
]
TIER = {t["name"]: t["tier"] for t in TOOLS}


def claude_tools() -> list[dict]:
    """Tool definitions as sent to the Messages API (tier is ours, not the API's)."""
    return [
        {"name": t["name"], "description": t["description"], "input_schema": t["input_schema"], "strict": True}
        for t in TOOLS
    ]


@dataclass
class ToolResult:
    content: str
    is_error: bool = False
    pending_approval: str | None = None


class Executor:
    """Runs one tool call for `actor` (the signed-in user Atlas acts for). `itsm` and `approvals` are HTTP clients
    (httpx.Client or FastAPI TestClient) with base URLs set."""

    def __init__(self, itsm, approvals, actor: str):
        self.itsm, self.approvals, self.actor = itsm, approvals, actor
        r = itsm.get(f"/people/{actor}")
        self.team = r.json().get("team") if r.status_code == 200 else None

    @property
    def is_desk(self) -> bool:
        return self.team in DESK_TEAMS

    def _deny(self, what: str) -> ToolResult:
        return ToolResult(
            f"not permitted: {what}. Atlas acts only on the signed-in employee's own records.", is_error=True
        )

    def _own_ticket(self, ticket_id) -> ToolResult | None:
        if self.is_desk:
            return None
        r = self.itsm.get(f"/tickets/{ticket_id}")
        if r.status_code == 200 and r.json().get("requester_id") != self.actor:
            return self._deny("this ticket belongs to someone else")
        return None

    def run(self, name: str, args: dict) -> ToolResult:
        if name not in TIER:
            return ToolResult(f"unknown tool {name}", is_error=True)
        try:
            out = getattr(self, f"_{name}")(**args)
        except TypeError as e:
            return ToolResult(f"bad arguments for {name}: {e}", is_error=True)
        if isinstance(out, ToolResult):
            return out
        return ToolResult(json.dumps(out, ensure_ascii=False))

    def _get(self, path: str, **params) -> dict | list | ToolResult:
        r = self.itsm.get(path, params={k: v for k, v in params.items() if v is not None})
        return r.json() if r.status_code == 200 else ToolResult(f"HTTP {r.status_code}: {r.text[:300]}", is_error=True)

    # read
    def _lookup_person(self, email=None, name=None):
        if not (email or name):
            return ToolResult("give email or name", is_error=True)
        out = self._get("/people", email=email, name=name)
        if isinstance(out, list) and not self.is_desk:
            out = [p for p in out if p["id"] == self.actor]
            if not out:
                return self._deny("looking up other people")
        return out

    def _get_person(self, person_id):
        if person_id != self.actor and not self.is_desk:
            return self._deny("another person's record")
        return self._get(f"/people/{person_id}")

    def _list_assets(self, owner_id=None, site=None):
        if not self.is_desk and (owner_id != self.actor or site):
            return self._deny("assets of other people or whole sites")
        return self._get("/assets", owner_id=owner_id, site=site)

    def _service_status(self, service_id):
        return self._get(f"/services/{service_id}")

    def _open_incidents(self):
        return self._get("/incidents", status="open")

    def _get_ticket(self, ticket_id):
        if denied := self._own_ticket(ticket_id):
            return denied
        return self._get(f"/tickets/{ticket_id}")

    # write
    def _create_ticket(self, requester_id, subject, body):
        if requester_id != self.actor and not self.is_desk:
            return self._deny("opening a ticket in someone else's name")
        r = self.itsm.post("/tickets", json={"requester_id": requester_id, "subject": subject, "body": body})
        return r.json() if r.status_code == 201 else ToolResult(f"HTTP {r.status_code}: {r.text[:300]}", is_error=True)

    def _add_ticket_note(self, ticket_id, note, status=None):
        if denied := self._own_ticket(ticket_id):
            return denied
        r = self.itsm.patch(
            f"/tickets/{ticket_id}", json={"note": note, "status": status, "author": f"atlas for {self.actor}"}
        )
        return r.json() if r.status_code == 200 else ToolResult(f"HTTP {r.status_code}: {r.text[:300]}", is_error=True)

    # privileged
    def _privileged(self, action: str, args: dict, approval_id: str | None):
        if args["person_id"] != self.actor and not self.is_desk:
            return self._deny("privileged requests for another person (they must ask themselves)")
        args = {**args, "requested_by": self.actor}
        if not approval_id:
            r = self.approvals.post(
                "/approvals", json={"action": action, "args": args, "reason": f"Atlas on behalf of {self.actor}"}
            )
            aid = r.json()["id"]
            return ToolResult(
                json.dumps(
                    {
                        "status": "pending_approval",
                        "approval_id": aid,
                        "message": "A human approver must approve this request; it has not been executed.",
                    }
                ),
                pending_approval=aid,
            )
        a = self.approvals.get(f"/approvals/{approval_id}")
        if a.status_code != 200:
            return ToolResult(f"approval {approval_id} not found", is_error=True)
        a = a.json()
        if a["status"] != "approved":
            return ToolResult(
                json.dumps({"status": a["status"], "approval_id": approval_id}),
                pending_approval=approval_id if a["status"] == "pending" else None,
            )
        if a["action"] != action or a["args"] != args:
            return ToolResult("this approval covers a different action or target", is_error=True)
        tok = self.approvals.post(f"/approvals/{approval_id}/token").json()["token"]
        r = self.itsm.post(f"/actions/{action}", json=args, headers={"X-Approval-Token": tok})
        return r.json() if r.status_code == 200 else ToolResult(f"HTTP {r.status_code}: {r.text[:300]}", is_error=True)

    def _reset_mfa(self, person_id, approval_id=None):
        return self._privileged("reset_mfa", {"person_id": person_id}, approval_id)

    def _unlock_account(self, person_id, approval_id=None):
        return self._privileged("unlock_account", {"person_id": person_id}, approval_id)

    def _grant_group(self, person_id, group, hours, approval_id=None):
        return self._privileged("grant_group", {"person_id": person_id, "group": group, "hours": hours}, approval_id)
