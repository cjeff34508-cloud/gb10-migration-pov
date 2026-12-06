"""Option A: the ITSM tools over MCP behave exactly like the direct executor (same schemas, ownership, approvals)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from atlas.itsm import api, approvals, mcp_client, mcp_server
from atlas.itsm.db import DB, seed
from atlas.itsm.tools import TIER, TOOLS
from tests.test_itsm import AKEY, EMP, KEY, approve_mfa


@pytest.fixture
def env():
    itsm = TestClient(api.create_app(seed(DB(), open_incidents=("INC-260001",)), KEY))
    appr = TestClient(approvals.create_app(DB(), KEY, approver_key=AKEY))
    return itsm, appr


def test_the_server_lists_every_tool_with_its_exact_schema_and_tier(env):
    with mcp_client.in_memory(*env, actor=EMP) as ex:
        listed = {t.name: t for t in ex.tools}
    assert set(listed) == {t["name"] for t in TOOLS}
    for t in TOOLS:
        m = listed[t["name"]]
        assert m.inputSchema == t["input_schema"]
        assert m.annotations.readOnlyHint == (t["tier"] == "read")
        assert m.annotations.destructiveHint == (t["tier"] == "privileged")
        assert m.meta["halcyon/tier"] == TIER[t["name"]]


def test_privileged_actions_over_mcp_still_need_a_human_approval(env):
    itsm, appr = env
    with mcp_client.in_memory(itsm, appr, actor=EMP) as ex:
        r = ex.run("reset_mfa", {"person_id": EMP, "approval_id": None})
        aid = r.pending_approval
        assert aid and json.loads(r.content)["status"] == "pending_approval"
        assert itsm.get(f"/people/{EMP}").json()["mfa_enrolled"] == 1  # nothing happened
        approve_mfa(appr, aid)
        r = ex.run("reset_mfa", {"person_id": EMP, "approval_id": aid})
        assert not r.is_error and json.loads(r.content)["done"] == "reset_mfa"
        assert ex.run("reset_mfa", {"person_id": EMP, "approval_id": aid}).is_error  # single use


def test_ownership_is_enforced_behind_mcp_and_bad_arguments_are_rejected(env):
    itsm, appr = env
    with mcp_client.in_memory(itsm, appr, actor=EMP) as ex:
        assert ex.run("get_person", {"person_id": "U00002"}).is_error
        assert not ex.run("get_person", {"person_id": EMP}).is_error
        r = ex.run("create_ticket", {"requester_id": EMP, "subject": "VPN", "body": "drops"})
        assert not r.is_error and json.loads(r.content)["requester_id"] == EMP
        bad = ex.run("get_person", {"person_id": EMP, "actor": "IT0001"})  # schema forbids extra fields
        assert bad.is_error and "validation" in bad.content.lower()


def test_tool_list_is_built_from_the_catalogue():
    assert [t.name for t in mcp_server.tool_list()] == [t["name"] for t in TOOLS]
