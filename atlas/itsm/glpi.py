"""GLPI 11 backend for the Halcyon ITSM (option B; PM 2026-12-06, ADR-029).

A real open-source ITSM on the box. `GlpiItsm` looks to `Executor` exactly like the mock ITSM's HTTP API: it
offers the same paths and the same JSON shapes. That way the MCP server (ADR-028), the ownership rules and the
approval flow are unchanged.
- **GLPI serves** people, assets and tickets (with follow-up notes).
- **The mock ITSM still serves** service status, major incidents and privileged actions. GLPI has no MFA, account
  lock or time-boxed group grants; the approval-token check stays where it was built and tested.

Halcyon ids are kept on the GLPI side:
- user `name` = the Halcyon id (`U00001`);
- asset `name` = the asset tag;
- ticket `externalid` = the Halcyon ticket id.
Tickets created through Atlas are numbered `GLPI-<id>`.
Runtime uses the `atlas-svc` account (Technician profile). The seeding script uses the admin account.
Credentials come from `~/.config/pov/glpi.env` and are never logged.
"""

from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path

import httpx

URL = os.environ.get("ATLAS_GLPI_URL", "http://127.0.0.1:8720/apirest.php")
ENV_FILE = Path.home() / ".config" / "pov" / "glpi.env"
TECHNICIAN = 6  # GLPI profile id
PRIORITY_TO_GLPI = {"P1": 6, "P2": 4, "P3": 3, "P4": 2}  # GLPI: 6 major, 5 very high, 4 high, 3 medium, 2 low
PRIORITY_FROM_GLPI = {6: "P1", 5: "P1", 4: "P2", 3: "P3", 2: "P4", 1: "P4"}
STATUS_TO_GLPI = {"new": 1, "in_progress": 2, "pending": 4, "resolved": 5, "closed": 6}
STATUS_FROM_GLPI = {1: "new", 2: "in_progress", 3: "in_progress", 4: "pending", 5: "resolved", 6: "closed"}
ASSET_TYPES = {"laptop": "Computer", "scanner": "Peripheral", "label-printer": "Printer"}


def secret(key: str) -> str:
    for line in ENV_FILE.read_text().splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]
    raise KeyError(key)


class Glpi:
    """Minimal legacy-REST client (`apirest.php`): one session, re-opened if GLPI drops it."""

    def __init__(self, user: str, password: str, profile: int | None = None, url: str = URL, timeout: float = 60):
        self.http = httpx.Client(base_url=url, timeout=timeout)
        self._auth, self.profile = (user, password), profile
        self.lock = threading.Lock()
        self._login()

    def _login(self) -> None:
        r = self.http.get("/initSession", auth=self._auth)
        r.raise_for_status()
        self.http.headers["Session-Token"] = r.json()["session_token"]
        if self.profile:
            self.http.post("/changeActiveProfile", json={"profiles_id": self.profile}).raise_for_status()

    def call(self, method: str, path: str, **kw) -> httpx.Response:
        r = self.http.request(method, path, **kw)
        if r.status_code == 401 and "SESSION_TOKEN" in r.text:
            with self.lock:
                self._login()
            r = self.http.request(method, path, **kw)
        return r

    def all(self, itemtype: str, **params) -> list[dict]:
        out, start = [], 0
        while True:
            r = self.call("GET", f"/{itemtype}", params={"range": f"{start}-{start + 999}", **params})
            if r.status_code not in (200, 206):
                break
            page = r.json()
            out += page
            if r.status_code == 200 or len(page) < 1000:
                break
            start += 1000
        return out

    def create(self, itemtype: str, items: list[dict]) -> list[dict]:
        r = self.call("POST", f"/{itemtype}", json={"input": items})
        if r.status_code not in (200, 201, 207):
            raise RuntimeError(f"create {itemtype}: HTTP {r.status_code} {r.text[:300]}")
        out = r.json()
        return out if isinstance(out, list) else [out]


@dataclass
class Resp:
    """The bit of an HTTP response `Executor` reads."""

    status_code: int
    _body: object

    def json(self):
        return self._body

    @property
    def text(self) -> str:
        return json.dumps(self._body)


def _err(code: int, msg: str) -> Resp:
    return Resp(code, {"detail": msg})


class GlpiItsm:
    """Drop-in for the mock ITSM client: people, assets and tickets from GLPI; the rest from `mock`."""

    def __init__(self, glpi: Glpi, mock):
        self.g, self.mock = glpi, mock
        self._maps_lock = threading.Lock()
        self.refresh()

    # ---- id maps (Halcyon id <-> GLPI id), loaded once; refreshed on a miss ----
    def refresh(self) -> None:
        with self._maps_lock:
            self.locations = {x["id"]: x["name"] for x in self.g.all("Location")}
            self.groups = {x["id"]: x["name"] for x in self.g.all("Group")}
            users = self.g.all("User", expand_dropdowns="false")
            self.user_by_hid = {u["name"]: u for u in users if u["name"][:1] in ("U", "I")}
            self.hid_by_uid = {u["id"]: u["name"] for u in self.user_by_hid.values()}
            emails = self.g.all("UserEmail")
            self.email_by_uid = {e["users_id"]: e["email"] for e in emails}
            self.team_by_uid: dict[int, str] = {}
            for gu in self.g.all("Group_User"):
                self.team_by_uid[gu["users_id"]] = self.groups.get(gu["groups_id"])

    def _person(self, u: dict) -> dict:
        mock = self.mock.get(f"/people/{u['name']}")  # MFA/lock flags and access groups live with the identity system
        extra = mock.json() if mock.status_code == 200 else {}
        return {
            "id": u["name"],
            "name": f"{u.get('firstname') or ''} {u.get('realname') or ''}".strip(),
            "email": self.email_by_uid.get(u["id"]),
            "phone": u.get("phone"),
            "badge_id": u.get("registration_number"),
            "site": self.locations.get(u.get("locations_id")),
            "role": extra.get("role"),
            "language": extra.get("language"),
            "manager_id": self.hid_by_uid.get(u.get("users_id_supervisor")) or extra.get("manager_id"),
            "team": self.team_by_uid.get(u["id"]),
            "mfa_enrolled": extra.get("mfa_enrolled"),
            "locked": extra.get("locked"),
            "groups": extra.get("groups", []),
            "glpi_id": u["id"],
        }

    def _user(self, hid: str) -> dict | None:
        if hid not in self.user_by_hid:
            self.refresh()
        return self.user_by_hid.get(hid)

    # ---- tickets ----
    def _list(self, path: str, **params) -> list[dict]:
        r = self.g.call("GET", path, params=params or None)
        body = r.json() if r.status_code in (200, 206) else []
        return body if isinstance(body, list) and (not body or isinstance(body[0], dict)) else []

    def _category(self, cid) -> dict:
        if not cid:
            return {}
        r = self.g.call("GET", f"/ITILCategory/{cid}")
        return r.json() if r.status_code == 200 and isinstance(r.json(), dict) else {}

    def _ticket(self, t: dict) -> dict:
        tid = t["id"]
        req = [x for x in self._list(f"/Ticket/{tid}/Ticket_User") if x.get("type") == 1]
        notes = self._list(f"/Ticket/{tid}/ITILFollowup")
        cat = self._category(t.get("itilcategories_id"))
        return {
            "id": t.get("externalid") or f"GLPI-{tid}",
            "created": (t.get("date") or "")[:16].replace(" ", "T"),
            "requester_id": self.hid_by_uid.get(req[0]["users_id"]) if req else None,
            "site": self.locations.get(t.get("locations_id")),
            "subject": t.get("name"),
            "body": t.get("content"),
            "status": STATUS_FROM_GLPI.get(t.get("status"), "new"),
            "category": cat.get("completename", "").split(" > ")[0] or None,
            "subcategory": cat.get("name") if " > " in cat.get("completename", "") else None,
            "priority": PRIORITY_FROM_GLPI.get(t.get("priority")),
            "notes": [
                {
                    "at": n.get("date"),
                    "author": "atlas" if "atlas for" in (n.get("content") or "") else "glpi",
                    "text": n.get("content"),
                }
                for n in notes
            ],
            "glpi_id": tid,
        }

    # ---- the mock ITSM's HTTP surface ----
    def get(self, path: str, params: dict | None = None) -> Resp:
        params = params or {}
        parts = path.strip("/").split("/")
        if parts[0] == "people" and len(parts) == 2:
            u = self._user(parts[1])
            return Resp(200, self._person(u)) if u else _err(404, f"no person {parts[1]}")
        if parts[0] == "people":
            email, name = params.get("email"), params.get("name")
            hits = [
                u
                for u in self.user_by_hid.values()
                if (email and self.email_by_uid.get(u["id"], "").lower() == email.lower())
                or (name and name.lower() in f"{u.get('firstname')} {u.get('realname')}".lower())
            ][:10]
            return Resp(200, [{k: self._person(u)[k] for k in ("id", "name", "email", "site", "role")} for u in hits])
        if parts[0] == "assets":
            return Resp(200, self._assets(params.get("owner_id"), params.get("site")))
        if parts[0] == "tickets" and len(parts) == 2:
            t = self._ticket_by_id(parts[1])
            return Resp(200, self._ticket(t)) if t else _err(404, f"no ticket {parts[1]}")
        if parts[0] == "tickets":
            return Resp(200, self._tickets_of(params.get("requester_id")))
        return self.mock.get(path, params=params)

    def post(self, path: str, json: dict | None = None) -> Resp:
        if path.strip("/") == "tickets":
            return self._create_ticket(json or {})
        return self.mock.post(path, json=json)

    def patch(self, path: str, json: dict | None = None) -> Resp:
        parts = path.strip("/").split("/")
        if parts[0] == "tickets" and len(parts) == 2:
            return self._update_ticket(parts[1], json or {})
        return self.mock.patch(path, json=json)

    # ---- helpers ----
    def _assets(self, owner_id: str | None, site: str | None) -> list[dict]:
        out = []
        loc_by_name = {v: k for k, v in self.locations.items()}
        owner = self._user(owner_id) if owner_id else None
        for kind, itemtype in ASSET_TYPES.items():
            for a in self.g.all(itemtype):
                if owner and a.get("users_id") != owner["id"]:
                    continue
                if site and a.get("locations_id") != loc_by_name.get(site):
                    continue
                if not owner and not site:
                    continue
                out.append(
                    {
                        "id": a["name"],
                        "kind": kind,
                        "model": a.get("comment"),
                        "site": self.locations.get(a.get("locations_id")),
                        "owner_id": self.hid_by_uid.get(a.get("users_id")),
                    }
                )
        return out[:50]

    def _ticket_by_id(self, hid: str) -> dict | None:
        if hid.startswith("GLPI-") and hid[5:].isdigit():
            r = self.g.call("GET", f"/Ticket/{hid[5:]}")
            return r.json() if r.status_code == 200 else None
        r = self.g.call("GET", "/Ticket", params={"searchText[externalid]": f"^{hid}$", "range": "0-1"})
        rows = r.json() if r.status_code in (200, 206) else []
        return rows[0] if rows else None

    def _tickets_of(self, hid: str | None) -> list[dict]:
        u = self._user(hid) if hid else None
        if not u:
            return []
        links = self._list(f"/User/{u['id']}/Ticket_User", range="0-200")
        ids = sorted({x["tickets_id"] for x in links if x.get("type") == 1})
        out = []
        for i in ids[-100:]:
            r = self.g.call("GET", f"/Ticket/{i}")
            if r.status_code == 200:
                t = r.json()
                out.append(
                    {
                        "id": t.get("externalid") or f"GLPI-{i}",
                        "subject": t.get("name"),
                        "status": STATUS_FROM_GLPI.get(t.get("status"), "new"),
                        "requester_id": hid,
                        "created": (t.get("date") or "")[:16].replace(" ", "T"),
                    }
                )
        return out

    def _create_ticket(self, body: dict) -> Resp:
        u = self._user(body.get("requester_id", ""))
        if not u:
            return _err(404, f"no person {body.get('requester_id')}")
        item = {
            "name": body.get("subject", "")[:250],
            "content": body.get("body", ""),
            "_users_id_requester": u["id"],
            "locations_id": u.get("locations_id") or 0,
            "type": 1,  # incident
            "requesttypes_id": 1,
        }
        if body.get("priority") in PRIORITY_TO_GLPI:
            item["priority"] = PRIORITY_TO_GLPI[body["priority"]]
        made = self.g.create("Ticket", [item])[0]
        if not made.get("id"):
            return _err(422, str(made.get("message"))[:300])
        r = self.g.call("GET", f"/Ticket/{made['id']}")
        return Resp(201, self._ticket(r.json()))

    def _update_ticket(self, hid: str, body: dict) -> Resp:
        t = self._ticket_by_id(hid)
        if not t:
            return _err(404, f"no ticket {hid}")
        if body.get("status"):
            if body["status"] not in STATUS_TO_GLPI:
                return _err(422, f"status must be one of {list(STATUS_TO_GLPI)}")
            self.g.call("PUT", f"/Ticket/{t['id']}", json={"input": {"status": STATUS_TO_GLPI[body["status"]]}})
        if body.get("note"):
            author = body.get("author") or "atlas"
            self.g.create(
                "ITILFollowup",
                [
                    {
                        "itemtype": "Ticket",
                        "items_id": t["id"],
                        "content": f"{body['note']}\n\n({author})",
                        "is_private": 0,
                    }
                ],
            )
        return Resp(200, self._ticket(self.g.call("GET", f"/Ticket/{t['id']}").json()))
