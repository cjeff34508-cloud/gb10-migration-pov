"""Step 5.1 (ADR-032): hybrid routing. Local and cloud models are scripted stand-ins; the ITSM and approval service
run in-process. No network, $0 (ADR-010)."""

from __future__ import annotations

import json
import urllib.error

from fastapi.testclient import TestClient

from atlas import config
from atlas.app.orchestrator import Orchestrator, Session
from atlas.gateway import router
from atlas.gateway.costs import Audit, Ledger
from atlas.gateway.gateway import Gateway
from atlas.gateway.types import LLMRequest, LLMResponse, SchemaInvalid
from atlas.itsm import api, approvals
from atlas.itsm.db import DB, seed
from atlas.workers import triage

KEY, AKEY = b"k" * 32, b"a" * 32
EMP = "U00001"
USAGE = {"input_tokens": 1000, "output_tokens": 100}


def text(t, model="m"):
    return LLMResponse(t, [], "end_turn", model, dict(USAGE), content=[{"type": "text", "text": t}])


def tool(name, args, model="m", i="t1"):
    call = {"id": i, "name": name, "input": args}
    return LLMResponse("", [call], "tool_use", model, dict(USAGE), content=[{"type": "tool_use", **call}])


class Fake:
    """Adapter stand-in: `script(req, model)` returns an LLMResponse or raises. Records (workload, model)."""

    def __init__(self, script):
        self.script, self.calls = script, []

    def complete(self, req, model):
        self.calls.append((req.workload, model))
        r = self.script(req, model)
        r.model = model
        return r


def down(req, model):
    raise urllib.error.URLError("connection refused")


def gw_for(tmp_path, local, cloud=None, gemini=None, provider="hybrid", **env):
    adapters = {"vllm": Fake(local), "claude": Fake(cloud or down), "gemini": Fake(gemini or down)}
    gw = Gateway(
        config.load({"ATLAS_PROVIDER": provider, "ATLAS_EGRESS_REDACT": "0", **env}),
        adapters=adapters,
        ledger=Ledger(tmp_path / "spend.jsonl"),
        audit=Audit(tmp_path / "audit.jsonl"),
    )
    return gw, adapters


def audit(tmp_path):
    p = tmp_path / "audit.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def orch(gw):
    itsm = TestClient(api.create_app(seed(DB()), KEY))
    appr = TestClient(approvals.create_app(DB(), KEY, approver_key=AKEY))
    o = Orchestrator(gw, lambda q, u: [], itsm, appr)
    person = itsm.get(f"/people/{EMP}").json()
    return o, itsm, Session(user=person)


# ---------- policy ----------
def test_hybrid_routes_w4_to_the_cloud_unless_local_only():
    h = config.load({"ATLAS_PROVIDER": "hybrid"})
    assert h.route(config.Workload.INCIDENT) == ("claude", "claude-opus-5-5")
    assert h.route(config.Workload.KB_QA)[0] == "vllm"
    lo = config.load({"ATLAS_PROVIDER": "hybrid", "ATLAS_LOCAL_ONLY": "1"})
    assert lo.route(config.Workload.INCIDENT)[0] == "vllm"
    assert config.load({"ATLAS_PROVIDER": "gb10"}).route(config.Workload.INCIDENT)[0] == "vllm"


def test_w1_refusal_detector_en_es_and_no_false_alarm_on_a_real_answer():
    for t in (
        "The provided knowledge base articles do not explain why a login fails after the push.",
        "The sources don't cover printer toner orders. Please contact the service desk.",
        "I can't find any information about that in the articles.",
        "That question is out of scope for Atlas.",
        "Las fuentes no cubren ese tema; contacta a la mesa de servicio.",
        "No encuentro información sobre eso.",
    ):
        assert router.w1_refused(t), t
    for t in (
        "Reset it in the portal [KB-0005]. If that fails, contact the service desk.",
        "Passwords need 14 characters [KB-0073].",
    ):
        assert not router.w1_refused(t), t


def test_w2_and_w3_rules():
    assert router.w2_needs_cloud(None) == "w2_invalid"
    assert router.w2_needs_cloud({"priority": "P1"}) == "w2_high_priority"
    assert router.w2_needs_cloud({"priority": "P3"}) is None
    kw = dict(calls=1, tools_run=0, tool_errors=0, limit_hit=False, pending=False, stopped=False)
    assert router.w3_handoff_reason(**kw) == "w3_no_action"
    assert router.w3_handoff_reason(**(kw | {"tools_run": 1})) is None
    assert router.w3_handoff_reason(**(kw | {"pending": True})) is None
    assert router.w3_handoff_reason(**(kw | {"tools_run": 2, "tool_errors": 1})) == "w3_tool_error"
    assert router.w3_handoff_reason(**(kw | {"limit_hit": True})) == "w3_tool_limit"
    assert router.w3_handoff_reason(**(kw | {"stopped": True})) == "w3_stopped"


# ---------- W1 ----------
def test_w1_local_refusal_gets_a_cloud_answer_and_is_audited(tmp_path):
    gw, ad = gw_for(tmp_path, lambda r, m: text("The sources do not answer this."), lambda r, m: text("Yes [KB-0005]."))
    o, _, s = orch(gw)
    turn = o._w1(s, "How do I enrol a new phone?")
    assert turn.escalated == "w1_refusal" and turn.model == "claude-sonnet-5-5" and turn.usd > 0
    assert ad["vllm"].calls == [("W1", "qwen3.6-35b-a3b")] and ad["claude"].calls == [("W1", "claude-sonnet-5-5")]
    assert [a.get("escalated") for a in audit(tmp_path) if a.get("backend") == "claude"] == ["w1_refusal"]


def test_w1_a_real_local_answer_stays_local(tmp_path):
    gw, ad = gw_for(tmp_path, lambda r, m: text("Use the portal [KB-0005]."), lambda r, m: text("cloud"))
    o, _, s = orch(gw)
    assert o._w1(s, "How do I enrol a new phone?").escalated is None and ad["claude"].calls == []


def test_gb10_mode_never_escalates_and_local_only_blocks_with_an_audit_record(tmp_path):
    refuse = lambda r, m: text("The sources do not answer this.")  # noqa: E731
    gw, ad = gw_for(tmp_path, refuse, lambda r, m: text("cloud"), provider="gb10")
    o, _, s = orch(gw)
    assert o._w1(s, "q?").escalated is None and ad["claude"].calls == []
    assert not [a for a in audit(tmp_path) if a.get("event") == "escalation_blocked"]
    gw, ad = gw_for(tmp_path / "lo", refuse, lambda r, m: text("cloud"), ATLAS_LOCAL_ONLY="1")
    o, _, s = orch(gw)
    assert o._w1(s, "q?").escalated is None and ad["claude"].calls == []
    blocked = [a for a in audit(tmp_path / "lo") if a.get("event") == "escalation_blocked"]
    assert blocked and blocked[0]["reason"] == "w1_refusal" and blocked[0]["local_only"] is True


def test_local_outage_fails_over_to_the_cloud_only_in_hybrid(tmp_path):
    gw, ad = gw_for(tmp_path, down, lambda r, m: text("Use the portal [KB-0005]."))
    r = gw.complete(LLMRequest("W1", [{"role": "user", "content": "q"}]))
    assert r.escalated == "local_unavailable" and r.model == "claude-sonnet-5-5"
    gw, _ = gw_for(tmp_path / "g", down, lambda r, m: text("cloud"), provider="gb10")
    try:
        gw.complete(LLMRequest("W1", [{"role": "user", "content": "q"}]))
        raise AssertionError("gb10 mode must not fail over")
    except urllib.error.URLError:
        pass


def test_over_budget_escalation_keeps_the_local_answer(tmp_path):
    gw, ad = gw_for(tmp_path, lambda r, m: text("The sources do not answer this."), lambda r, m: text("cloud"))
    gw.ledger.caps["claude"] = 0.0000001
    o, _, s = orch(gw)
    turn = o._w1(s, "q?")
    assert turn.escalated is None and ad["claude"].calls == [] and "do not answer" in turn.text


# ---------- W2 ----------
TRIAGE = {
    "category": "Network & Wi-Fi",
    "subcategory": "warehouse Wi-Fi",
    "priority": "P2",
    "assignment_group": "Network Ops",
    "duplicate_of": None,
    "kb_article": None,
    "injection_detected": False,
}


def triage_req():
    return LLMRequest("W2", [{"role": "user", "content": "t"}], schema={"type": "object"})


def test_w2_high_priority_gets_a_cloud_read_and_low_priority_stays_local(tmp_path):
    local = lambda r, m: text(json.dumps(TRIAGE))  # noqa: E731
    cloud = lambda r, m: text(json.dumps(TRIAGE | {"priority": "P3"}))  # noqa: E731
    gw, ad = gw_for(tmp_path, local, cloud)
    r = triage.triage_one(gw, triage_req())
    assert r.escalated == "w2_high_priority" and r.data["priority"] == "P3" and r.model == "claude-haiku-5-5"
    gw, ad = gw_for(tmp_path / "p4", lambda r, m: text(json.dumps(TRIAGE | {"priority": "P4"})), cloud)
    assert triage.triage_one(gw, triage_req()).escalated is None and ad["claude"].calls == []


def test_w2_fails_over_claude_to_gemini_and_invalid_local_output_escalates(tmp_path):
    def bad(r, m):
        raise SchemaInvalid("not json", dict(USAGE), m)

    gw, ad = gw_for(tmp_path, bad, down, lambda r, m: text(json.dumps(TRIAGE | {"priority": "P4"})))
    r = triage.triage_one(gw, triage_req())
    assert r.escalated == "w2_invalid" and r.model == "gemini-3.5-flash-lite"
    assert [m for _, m in ad["claude"].calls] == ["claude-haiku-5-5"]


# ---------- W3 ----------
def test_w3_local_offer_without_action_is_handed_to_the_cloud_which_acts_once(tmp_path):
    def cloud(req, m):
        done = any(
            isinstance(x["content"], list) and any(b.get("type") == "tool_result" for b in x["content"])
            for x in req.messages
        )
        if done:
            return text("Ticket opened.")
        return tool("create_ticket", {"requester_id": EMP, "subject": "Scanner", "body": "Scanner won't pair."})

    gw, ad = gw_for(tmp_path, lambda r, m: text("Would you like me to open a ticket?"), cloud)
    o, itsm, s = orch(gw)
    before = len(itsm.get("/tickets", params={"requester_id": EMP}).json())
    turn = o._w3(s, "Open a ticket: my scanner won't pair")
    assert turn.escalated == "w3_no_action" and turn.text == "Ticket opened." and turn.tools == ["create_ticket"]
    assert len(itsm.get("/tickets", params={"requester_id": EMP}).json()) == before + 1
    assert not any("Would you like" in json.dumps(m) for m in s.transcript)  # the replaced local reply is gone


def test_w3_tool_error_hands_over_with_the_failed_call_on_record(tmp_path):
    def local(req, m):
        if any(isinstance(x["content"], list) for x in req.messages if x["role"] == "user"):
            return text("Done, your note was added.")  # the false success claim from Phase 4
        return tool("get_ticket", {"ticket_id": "TCK-99999"})

    seen = []

    def cloud(req, m):
        seen.append(json.dumps(req.messages))
        return text("I couldn't find ticket TCK-99999. Can you check the number?")

    gw, _ = gw_for(tmp_path, local, cloud)
    o, _, s = orch(gw)
    turn = o._w3(s, "Add a note to TCK-99999")
    assert turn.escalated == "w3_tool_error" and "couldn't find" in turn.text
    assert "TCK-99999" in seen[0] and "is_error" in seen[0] and "note was added" not in seen[0]


def test_w3_local_only_keeps_the_local_reply(tmp_path):
    gw, ad = gw_for(tmp_path, lambda r, m: text("Would you like me to open a ticket?"), down, ATLAS_LOCAL_ONLY="1")
    o, _, s = orch(gw)
    turn = o._w3(s, "Open a ticket please")
    assert turn.escalated is None and "Would you like" in turn.text and ad["claude"].calls == []


# ---------- W4 ----------
def test_w4_runs_in_the_cloud_and_falls_back_to_the_box(tmp_path):
    gw, ad = gw_for(tmp_path, lambda r, m: text("{}"), lambda r, m: text("{}"))
    assert gw.complete(LLMRequest("W4", [{"role": "user", "content": "x"}])).model == "claude-opus-5-5"
    gw, ad = gw_for(tmp_path / "f", lambda r, m: text("{}"), down)
    assert gw.complete(LLMRequest("W4", [{"role": "user", "content": "x"}])).model == "qwen3.6-35b-a3b"
    assert any(a.get("escalated") == "cloud_unavailable" for a in audit(tmp_path / "f"))


# ---------- step 5.2 metrics ----------
def test_gateway_calls_escalations_and_blocks_show_up_in_metrics(tmp_path):
    from prometheus_client import generate_latest

    from atlas.gateway import metrics

    def val(name, **labels):
        return metrics.REGISTRY.get_sample_value(name, labels) or 0.0

    before = val("atlas_escalations_total", workload="W1", reason="w1_refusal")
    blocked = val("atlas_escalations_blocked_total", workload="W1", reason="w1_refusal")
    gw, _ = gw_for(tmp_path, lambda r, m: text("The sources do not answer this."), lambda r, m: text("Yes [KB-0005]."))
    o, _, s = orch(gw)
    o.handle(s, "How do I enrol a new phone?")
    assert val("atlas_escalations_total", workload="W1", reason="w1_refusal") == before + 1
    assert val("atlas_cloud_usd_total", vendor="claude", workload="W1") > 0
    gw, _ = gw_for(tmp_path / "lo", lambda r, m: text("The sources do not answer this."), down, ATLAS_LOCAL_ONLY="1")
    o, _, s = orch(gw)
    o.handle(s, "How do I enrol a new phone?")
    assert val("atlas_escalations_blocked_total", workload="W1", reason="w1_refusal") == blocked + 1
    metrics.refresh_budget(gw.ledger, True)
    body = generate_latest(metrics.REGISTRY).decode()
    assert "atlas_local_only 1.0" in body and "atlas_turn_latency_seconds_bucket" in body
    assert "U00001" not in body  # no personal data in labels
