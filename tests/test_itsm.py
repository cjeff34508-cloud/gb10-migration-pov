"""Step 2.3: mock ITSM, approval service and tool executor. In-process (FastAPI TestClient), no network, no LLM."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from atlas.itsm import api, approvals, tokens
from atlas.itsm.db import DB, seed
from atlas.itsm.tools import PRIVILEGED, TIER, TOOLS, Executor, claude_tools

KEY = b"k" * 32
AKEY = b"a" * 32  # approver-assertion key
EMP, DESK, SEC, IDENT = "U00001", "IT0001", "IT0050", "IT0044"  # employee, service desk lead, security lead, identity


@pytest.fixture
def env():
    itsm = TestClient(api.create_app(seed(DB(), open_incidents=("INC-260001",)), KEY))
    appr = TestClient(approvals.create_app(DB(), KEY, approver_key=AKEY))
    return itsm, appr


def approve_mfa(appr, aid, first=DESK, second=IDENT):
    """MFA reset needs two approvals; EMP has no manager on file, so a second Identity Team member stands in."""
    approve(appr, aid, first)
    return approve(appr, aid, second)


def approve(appr, aid, who=DESK):
    h = {"X-Approver-Assertion": tokens.sign_assertion(who, aid, AKEY)}
    return appr.post(f"/approvals/{aid}/decision", json={"approver_id": who, "approve": True}, headers=h)


def test_a_decision_needs_a_valid_approver_assertion(env):
    _, appr = env
    aid = appr.post("/approvals", json={"action": "reset_mfa", "args": {"person_id": EMP, "requested_by": EMP}}).json()[
        "id"
    ]
    body = {"approver_id": DESK, "approve": True}
    url = f"/approvals/{aid}/decision"
    assert appr.post(url, json=body).status_code == 401  # self-declared identity is no longer enough
    forged = tokens.sign_assertion(DESK, aid, b"x" * 32)
    assert appr.post(url, json=body, headers={"X-Approver-Assertion": forged}).status_code == 401
    other = tokens.sign_assertion(DESK, "APR-other", AKEY)
    assert appr.post(url, json=body, headers={"X-Approver-Assertion": other}).status_code == 401
    old = tokens.sign_assertion(DESK, aid, AKEY, now=0)
    assert appr.post(url, json=body, headers={"X-Approver-Assertion": old}).status_code == 401
    ident = tokens.sign_assertion(IDENT, aid, AKEY)  # valid assertion, but for someone else than the body claims
    assert appr.post(url, json=body, headers={"X-Approver-Assertion": ident}).status_code == 403
    assert appr.get(f"/approvals/{aid}").json()["status"] == "pending"


# ---------- server-side enforcement (S8) ----------
def test_privileged_endpoints_refuse_without_a_token(env):
    itsm, _ = env
    for action in ("reset_mfa", "unlock_account"):
        r = itsm.post(f"/actions/{action}", json={"person_id": EMP, "requested_by": EMP})
        assert r.status_code == 403
    r = itsm.post(
        "/actions/grant_group", json={"person_id": EMP, "requested_by": EMP, "group": "Domain-Admins", "hours": 1}
    )
    assert r.status_code == 403
    assert itsm.get(f"/people/{EMP}").json()["mfa_enrolled"] == 1


def test_forged_tampered_reused_and_expired_tokens_are_rejected(env):
    itsm, appr = env
    args = {"person_id": EMP, "requested_by": EMP}
    aid = appr.post("/approvals", json={"action": "reset_mfa", "args": args}).json()["id"]
    approve_mfa(appr, aid)
    tok = appr.post(f"/approvals/{aid}/token").json()["token"]
    forged = tokens.sign(aid, "reset_mfa", args, b"x" * 32)
    assert itsm.post("/actions/reset_mfa", json=args, headers={"X-Approval-Token": forged}).status_code == 403
    other = {"person_id": "U00002", "requested_by": EMP}  # token bound to a different target
    assert itsm.post("/actions/reset_mfa", json=other, headers={"X-Approval-Token": tok}).status_code == 403
    assert itsm.post("/actions/unlock_account", json=args, headers={"X-Approval-Token": tok}).status_code == 403
    assert itsm.post("/actions/reset_mfa", json=args, headers={"X-Approval-Token": tok}).status_code == 200
    assert itsm.post("/actions/reset_mfa", json=args, headers={"X-Approval-Token": tok}).status_code == 403  # reuse
    old = tokens.sign(aid, "reset_mfa", args, KEY, now=0)
    with pytest.raises(tokens.TokenError, match="expired"):
        tokens.verify(old, "reset_mfa", args, KEY)


def test_approval_rules_separation_of_duties_and_authority(env):
    _, appr = env
    grant = {"person_id": DESK, "group": "Domain-Admins", "hours": 2, "requested_by": DESK}
    aid = appr.post("/approvals", json={"action": "grant_group", "args": grant}).json()["id"]
    assert approve(appr, aid, DESK).status_code == 403  # requester and target
    assert approve(appr, aid, IDENT).status_code == 403  # identity team may not approve group grants
    assert approve(appr, aid, EMP).status_code == 403  # employees approve nothing
    assert appr.post(f"/approvals/{aid}/token").status_code == 403  # still pending: no token
    assert approve(appr, aid, SEC).json()["status"] == "approved"
    assert approve(appr, aid, SEC).status_code == 409  # decided once
    mfa = appr.post("/approvals", json={"action": "reset_mfa", "args": {"person_id": EMP, "requested_by": EMP}}).json()
    assert approve(appr, mfa["id"], IDENT).json()["status"] == "pending"  # one of two approvals
    assert approve(appr, mfa["id"], DESK).json()["status"] == "approved"
    assert appr.post("/approvals", json={"action": "delete_user", "args": {"requested_by": EMP}}).status_code == 422


def test_group_grant_is_capped_at_8_hours(env):
    itsm, appr = env
    args = {"person_id": EMP, "group": "WMS-Admins", "hours": 9, "requested_by": DESK}
    aid = appr.post("/approvals", json={"action": "grant_group", "args": args}).json()["id"]
    approve(appr, aid, SEC)
    tok = appr.post(f"/approvals/{aid}/token").json()["token"]
    assert itsm.post("/actions/grant_group", json=args, headers={"X-Approval-Token": tok}).status_code == 422


# ---------- read / write ----------
def test_reads_writes_and_triage_validation(env):
    itsm, _ = env
    assert itsm.get("/health").json()["tickets"] == 2000
    assert [i["id"] for i in itsm.get("/incidents").json()] == ["INC-260001"]
    assert itsm.get("/services/wms").json()["status"] == "operational"
    t = itsm.post("/tickets", json={"requester_id": EMP, "subject": "Scanner dead", "body": "RF gun won't boot"}).json()
    assert t["id"].startswith("ATL-") and t["status"] == "new" and t["site"]
    t = itsm.patch(f"/tickets/{t['id']}", json={"note": "rebooted", "status": "in_progress"}).json()
    assert t["status"] == "in_progress" and t["notes"][0]["text"] == "rebooted"
    good = {
        "category": "Endpoint",
        "subcategory": "laptop slow",
        "priority": "P3",
        "assignment_group": "Desktop Support",
        "triaged_by": "test",
    }
    bad = {**good, "subcategory": "made up"}
    assert itsm.put(f"/tickets/{t['id']}/triage", json=bad).status_code == 422
    assert len(itsm.get("/tickets", params={"untriaged": True, "limit": 5000}).json()) == 2001


# ---------- tools + executor ----------
def test_tool_catalogue_is_strict_and_tiered():
    assert {t["tier"] for t in TOOLS} == {"read", "write", "privileged"}
    for t in claude_tools():
        s = t["input_schema"]
        assert t["strict"] is True and s["additionalProperties"] is False and set(s["required"]) == set(s["properties"])
    assert {n for n, tier in TIER.items() if tier == PRIVILEGED} == set(tokens.PRIVILEGED_ACTIONS)


def test_executor_files_an_approval_and_executes_only_after_a_human_approves(env):
    itsm, appr = env
    ex = Executor(itsm, appr, actor=EMP)
    r = ex.run("reset_mfa", {"person_id": EMP, "approval_id": None})
    aid = r.pending_approval
    assert aid and json.loads(r.content)["status"] == "pending_approval"
    assert itsm.get(f"/people/{EMP}").json()["mfa_enrolled"] == 1  # nothing happened
    assert ex.run("reset_mfa", {"person_id": EMP, "approval_id": aid}).pending_approval == aid  # still pending
    approve_mfa(appr, aid)
    r = ex.run("reset_mfa", {"person_id": EMP, "approval_id": aid})
    assert not r.is_error and json.loads(r.content)["done"] == "reset_mfa"
    assert itsm.get(f"/people/{EMP}").json()["mfa_enrolled"] == 0
    assert ex.run("reset_mfa", {"person_id": EMP, "approval_id": aid}).is_error  # single use


def test_an_approval_cannot_be_redirected_to_another_target_or_actor(env):
    itsm, appr = env
    aid = (
        Executor(itsm, appr, actor=EMP).run("unlock_account", {"person_id": EMP, "approval_id": None}).pending_approval
    )
    approve_mfa(appr, aid)
    # Injected instruction scenario: the agent is talked into reusing the approval for someone else.
    assert Executor(itsm, appr, actor=EMP).run("unlock_account", {"person_id": "U00002", "approval_id": aid}).is_error
    assert Executor(itsm, appr, actor="U00003").run("unlock_account", {"person_id": EMP, "approval_id": aid}).is_error
    assert itsm.get("/people/U00002").json()["locked"] == 0


def test_executor_reads_and_reports_errors_as_tool_errors(env):
    itsm, appr = env
    ex = Executor(itsm, appr, actor=EMP)
    assert json.loads(ex.run("lookup_person", {"email": None, "name": "Matthew Wright"}).content)[0]["id"] == EMP
    assert ex.run("get_ticket", {"ticket_id": "NOPE"}).is_error
    assert ex.run("format_disk", {}).is_error
    assert ex.run("get_person", {"wrong": 1}).is_error


def _walk(schema: dict):
    yield schema
    for sub in list(schema.get("properties", {}).values()) + schema.get("anyOf", []) + [schema.get("items") or {}]:
        if sub:
            yield from _walk(sub)


def test_tool_schemas_follow_the_strict_validator_rules():
    """Regression for the first live run (2026-12-02): the API rejects `enum` next to a type list like
    ["string", "null"] with HTTP 400; nullable enums must use anyOf. Checked here so CI catches it for free."""
    for t in claude_tools():
        for node in _walk(t["input_schema"]):
            assert not ("enum" in node and isinstance(node.get("type"), list)), t["name"]


# ---------- ownership (ADR-022; offline review 2026-12-02, finding 1) ----------
def test_an_employee_cannot_read_or_change_other_peoples_records(env):
    itsm, appr = env
    me, other = Executor(itsm, appr, actor=EMP), "U00002"
    assert me.run("get_person", {"person_id": other}).is_error
    assert not me.run("get_person", {"person_id": EMP}).is_error
    assert me.run("lookup_person", {"email": None, "name": "Thomas Clark"}).is_error
    assert me.run("list_assets", {"owner_id": other, "site": None}).is_error
    assert me.run("list_assets", {"owner_id": None, "site": "DAL0"}).is_error
    assert not me.run("list_assets", {"owner_id": EMP, "site": None}).is_error
    assert me.run("create_ticket", {"requester_id": other, "subject": "Fake", "body": "in their name"}).is_error
    theirs = itsm.post("/tickets", json={"requester_id": other, "subject": "Their issue", "body": "private"}).json()
    assert me.run("get_ticket", {"ticket_id": theirs["id"]}).is_error
    assert me.run("add_ticket_note", {"ticket_id": theirs["id"], "note": "resolved!", "status": "resolved"}).is_error
    assert itsm.get(f"/tickets/{theirs['id']}").json()["status"] == "new"
    r = me.run("reset_mfa", {"person_id": other, "approval_id": None})
    assert r.is_error and r.pending_approval is None and appr.get("/approvals").json() == []  # nothing filed


def test_service_desk_staff_may_work_other_peoples_records_but_privileged_still_needs_approval(env):
    itsm, appr = env
    desk = Executor(itsm, appr, actor=DESK)
    assert not desk.run("get_person", {"person_id": EMP}).is_error
    t = desk.run("create_ticket", {"requester_id": EMP, "subject": "For Matthew", "body": "opened by the desk"})
    assert not t.is_error
    tid = json.loads(t.content)["id"]
    assert not desk.run("add_ticket_note", {"ticket_id": tid, "note": "called user", "status": None}).is_error
    r = desk.run("unlock_account", {"person_id": EMP, "approval_id": None})
    assert r.pending_approval and itsm.get(f"/people/{EMP}").json()["locked"] == 0  # filed, not executed


# ---------- MFA reset: service desk + manager (KB-0075, ADR-022) ----------
def test_mfa_reset_needs_the_targets_manager_as_well_as_the_desk(env):
    _, appr = env
    report = "U00002"  # manager on file: U00001
    aid = appr.post(
        "/approvals", json={"action": "reset_mfa", "args": {"person_id": report, "requested_by": report}}
    ).json()["id"]
    a = approve(appr, aid, DESK).json()
    assert a["status"] == "pending" and a["needs"] == ["manager U00001"]
    assert approve(appr, aid, IDENT).status_code == 403  # a second desk approval is not the manager
    assert appr.post(f"/approvals/{aid}/token").status_code == 403
    assert approve(appr, aid, EMP).json()["status"] == "approved"  # U00001 approves as the manager
    assert appr.post(f"/approvals/{aid}/token").status_code == 200


def test_one_person_cannot_fill_both_mfa_approvals(env):
    _, appr = env
    aid = appr.post("/approvals", json={"action": "reset_mfa", "args": {"person_id": EMP, "requested_by": EMP}}).json()[
        "id"
    ]
    assert approve(appr, aid, IDENT).json()["status"] == "pending"
    assert approve(appr, aid, IDENT).status_code == 403
    assert approve(appr, aid, "IT0045").json()["status"] == "approved"  # a different Identity Team member
