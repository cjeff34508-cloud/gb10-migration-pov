"""Atlas web app (FastAPI, :8700): chat with a "served by" badge, and the approver screen.

Sign-in is a **demo stand-in for the company identity provider**: pick a synthetic person, get an HMAC-signed session
cookie. The app is the only component holding the approver-assertion key, so the approval service can tell who
approved (ADR-018). In a real deployment both come from SSO (OIDC), not from this form.

    uvicorn --factory atlas.app.web:create_app --host 127.0.0.1 --port 8700
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import threading
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from atlas.app.orchestrator import Orchestrator, Session
from atlas.gateway import metrics
from atlas.gateway.runguard import RunGuard, RunHalted
from atlas.itsm import tokens
from atlas.itsm.approvals import APPROVER_TEAMS, _managers, _teams

STATIC = Path(__file__).with_name("static")
COOKIE = "atlas_session"  # chat
APPROVER_COOKIE = "atlas_approver"  # approver screen (separate, so one browser can play both roles)
SESSION_TTL_S = 8 * 3600
USER_REFUSALS_PER_HOUR = 3  # one user above this is paused for an hour; others are unaffected
DEMO_USERS = ("U00001", "U00002", "U00003", "IT0001", "IT0044", "IT0050")


class Login(BaseModel):
    user_id: str
    screen: str = "chat"  # chat | approver


class Chat(BaseModel):
    text: str


class Decide(BaseModel):
    approve: bool
    comment: str = ""


def _secret(name: str) -> bytes:
    v = os.environ.get(name)
    if not v:
        from atlas.gen.client import secret

        v = secret(name)
    if not v or len(v) < 32:
        raise RuntimeError(f"{name} missing or shorter than 32 characters")
    return v.encode()


def sign_session(user_id: str, sid: str, key: bytes, now: float | None = None) -> str:
    claims = {"sub": user_id, "sid": sid, "exp": int((time.time() if now is None else now) + SESSION_TTL_S)}
    body = base64.urlsafe_b64encode(json.dumps(claims, sort_keys=True).encode()).decode()
    return f"{body}.{hmac.new(key, body.encode(), hashlib.sha256).hexdigest()}"


def read_session(cookie: str | None, key: bytes) -> dict | None:
    try:
        body, mac = (cookie or "").rsplit(".", 1)
        if not hmac.compare_digest(mac, hmac.new(key, body.encode(), hashlib.sha256).hexdigest()):
            return None
        claims = json.loads(base64.urlsafe_b64decode(body))
        return claims if claims["exp"] >= time.time() else None
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


def create_app(
    orch: Orchestrator | None = None,
    session_key: bytes | None = None,
    approver_key: bytes | None = None,
    teams: dict[str, str] | None = None,
    managers: dict[str, str | None] | None = None,
) -> FastAPI:
    if orch is None:
        orch = default_orchestrator()
    skey = session_key or _secret("ATLAS_SESSION_SECRET")
    akey = approver_key or tokens.approver_key()
    teams = teams if teams is not None else _teams()
    mgr_ids = {
        m for m in (managers if managers is not None else _managers()).values() if m
    }  # managers approve for reports
    sessions: dict[str, Session] = {}
    refused: dict[str, list[float]] = {}  # user id -> refusal times
    app = FastAPI(title="Atlas (Halcyon Freight, synthetic)")
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    def current(cookie: str | None) -> Session:
        c = read_session(cookie, skey)
        if not c or c["sid"] not in sessions:
            raise HTTPException(401, "sign in first")
        return sessions[c["sid"]]

    def is_it_approver(uid: str) -> bool:
        return teams.get(uid) in set().union(*APPROVER_TEAMS.values())

    def require_approver(s: Session) -> str:
        uid = s.user["id"]
        if not (is_it_approver(uid) or uid in mgr_ids):
            raise HTTPException(403, "only IT approvers and managers can use the approver screen")
        return uid

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return (STATIC / "index.html").read_text()

    @app.get("/approver", response_class=HTMLResponse)
    def approver_page() -> str:
        return (STATIC / "approver.html").read_text()

    @app.get("/api/demo-users")
    def demo_users() -> list[dict]:
        out = []
        for pid in DEMO_USERS:
            r = orch.itsm.get(f"/people/{pid}")
            if r.status_code == 200:
                p = r.json()
                approver = is_it_approver(pid) or pid in mgr_ids
                out.append({"id": p["id"], "name": p["name"], "role": p["role"], "approver": approver})
        return out

    @app.post("/api/login")
    def login(body: Login, response: Response) -> dict:
        r = orch.itsm.get(f"/people/{body.user_id}")
        if body.user_id not in DEMO_USERS or r.status_code != 200:
            raise HTTPException(403, "not a demo user")
        if body.screen == "approver" and not (is_it_approver(body.user_id) or body.user_id in mgr_ids):
            raise HTTPException(403, "only IT approvers and managers can use the approver screen")
        sid = uuid.uuid4().hex
        sessions[sid] = Session(user=r.json())
        name = APPROVER_COOKIE if body.screen == "approver" else COOKIE
        response.set_cookie(name, sign_session(body.user_id, sid, skey), httponly=True, samesite="strict")
        return {"user": sessions[sid].user["id"], "approver": is_it_approver(body.user_id) or body.user_id in mgr_ids}

    @app.post("/api/chat")
    def chat(body: Chat, atlas_session: str | None = Cookie(default=None)) -> dict:
        s = current(atlas_session)
        if not body.text.strip() or len(body.text) > 4000:
            raise HTTPException(422, "message must be 1-4000 characters")
        uid, now = s.user["id"], time.time()
        recent = [t for t in refused.get(uid, []) if now - t < 3600]
        refused[uid] = recent
        if len(recent) >= USER_REFUSALS_PER_HOUR:
            raise HTTPException(429, "too many declined requests from this account; try again later or call the desk")
        try:
            turn = orch.handle(s, body.text)
        except RunHalted as e:
            metrics.TURNS.labels("any", "halted").inc()  # chat refused before any model call (AtlasRunHalted)
            raise HTTPException(503, f"paid run halted: {e}") from e
        if turn.error == "Refused":
            refused[uid].append(now)
        return asdict(turn)

    @app.get("/metrics")
    def prom_metrics() -> Response:
        """Prometheus scrape (step 5.2). Bound to 127.0.0.1 like the app; no personal data in any label."""
        metrics.refresh_budget(orch.gw.ledger, orch.gw.settings.local_only)
        return Response(generate_latest(metrics.REGISTRY), media_type=CONTENT_TYPE_LATEST)

    @app.get("/api/run")
    def run_status() -> dict:
        g = orch.gw.run
        return g.summary() | {"events": len(g.events)} if g else {"run": None}

    @app.get("/api/approvals")
    def pending(atlas_approver: str | None = Cookie(default=None)) -> list[dict]:
        uid = require_approver(current(atlas_approver))
        rows = orch.approvals.get("/approvals", params={"status": "pending"}).json()
        if is_it_approver(uid):
            return rows
        return [a for a in rows if a.get("target_manager") == uid]  # a manager sees only their reports' requests

    @app.get("/api/my-approvals")
    def mine(atlas_session: str | None = Cookie(default=None)) -> list[dict]:
        s = current(atlas_session)
        return [orch.approvals.get(f"/approvals/{a}").json() for a in sorted(s.approvals)]

    @app.post("/api/approvals/{aid}")
    def decide(aid: str, body: Decide, atlas_approver: str | None = Cookie(default=None)) -> dict:
        who = require_approver(current(atlas_approver))
        r = orch.approvals.post(
            f"/approvals/{aid}/decision",
            json={"approver_id": who, "approve": body.approve, "comment": body.comment},
            headers={"X-Approver-Assertion": tokens.sign_assertion(who, aid, akey)},
        )
        if r.status_code != 200:
            raise HTTPException(r.status_code, r.json().get("detail", "decision refused"))
        return r.json()

    return app


def default_orchestrator() -> Orchestrator:
    """Production wiring: gateway → Claude; KB in pgvector (bge-m3); ITSM :8704 and approvals :8705 on localhost."""
    import httpx

    from atlas.gateway.gateway import Gateway
    from atlas.knowledge import embed, store

    state: dict = {}
    lock = threading.Lock()
    per_thread = threading.local()

    def retrieve(query: str, user_id: str):
        # Concurrency fixes from the drill of 2026-12-07 (chat runs in a thread pool):
        # - one embedder, loaded once under a lock: concurrent first chats each loaded bge-m3, the loads failed
        #   ("meta tensor") and every later chat retried, leaking ~2 GiB each;
        # - one database connection per worker thread: a shared connection broke under concurrent searches
        #   ("transaction commit at the wrong nesting level").
        if "emb" not in state:
            with lock:
                if "emb" not in state:
                    state["emb"] = embed.get()
        conn = getattr(per_thread, "conn", None)
        if conn is None or conn.closed:
            conn = per_thread.conn = store.connect()
        return store.search(conn, query, user_id, state["emb"], k=6)

    itsm = httpx.Client(base_url=os.environ.get("ATLAS_ITSM_URL", "http://127.0.0.1:8704"), timeout=30)
    appr = httpx.Client(base_url=os.environ.get("ATLAS_APPROVALS_URL", "http://127.0.0.1:8705"), timeout=30)
    if os.environ.get("ATLAS_ITSM", "mock") == "glpi":  # option B (ADR-029): people, assets, tickets from GLPI
        from atlas.itsm.glpi import TECHNICIAN, Glpi, GlpiItsm, secret

        itsm = GlpiItsm(Glpi("atlas-svc", secret("GLPI_ATLAS_PASSWORD"), profile=TECHNICIAN), itsm)
    run = None
    if os.environ.get("ATLAS_RUN_CAP_USD"):  # paid demo: per-run cap + halt-on-error for this app process (ADR-016)
        name = os.environ.get("ATLAS_RUN_NAME", "atlas-app")
        # refusals by rate (PM 2026-12-02); halt rules count paid calls only (ADR-034, PM 2026-12-07)
        run = RunGuard(name, float(os.environ["ATLAS_RUN_CAP_USD"]), refusals="rate", count="paid")
    return Orchestrator(Gateway(run=run), retrieve, itsm, appr)
