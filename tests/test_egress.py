"""Egress redaction (ADR-025, S14): scrub, verify, restore; through the real gateway and Anthropic SDK (mocked network)."""

from __future__ import annotations

import json

import anthropic
import httpx2
import pytest
from test_workers import FakeClaude

from atlas import config
from atlas.eval import harness
from atlas.gateway import claude as cl
from atlas.gateway import egress
from atlas.gateway.costs import Audit, Ledger
from atlas.gateway.gateway import Gateway
from atlas.gateway.types import LLMRequest
from atlas.itsm.db import HALCYON

PEOPLE = json.loads((HALCYON / "itsm.json").read_text())
P = PEOPLE["users"][0]  # Matthew Wright, +1-555-0123, badge 334830


def all_pii() -> list[str]:
    out = []
    for p in PEOPLE["users"] + PEOPLE["it_staff"]:
        out += [p["name"], p["email"], p["phone"], p["badge_id"]]
    return out


def test_scrub_replaces_every_kind_and_restore_round_trips():
    text = f"Hi, {P['name']} here ({P['email']}, {P['phone']}), badge {P['badge_id']}. Call {P['name']} back."
    out, red = egress.scrub(LLMRequest("W1", [{"role": "user", "content": text}]))
    sent = out.messages[0]["content"]
    assert not any(v in sent for v in (P["name"], P["email"], P["phone"], P["badge_id"]))
    assert sent.count("[PERSON-1]") == 2  # stable: the same person is the same placeholder
    assert red.restore_text(sent) == text


def test_accented_spellings_and_spanish_badge_wording_are_caught():
    name = P["name"].replace("a", "á", 1)
    out, _ = egress.scrub(LLMRequest("W1", [{"role": "user", "content": f"Soy {name}, número de empleado 123456"}]))
    s = out.messages[0]["content"]
    assert "[PERSON-1]" in s and "123456" not in s


def test_verb_mark_stays_and_name_mark_goes():
    r = egress.Redactor()
    assert r.text("Mark the ticket as resolved.") == "Mark the ticket as resolved."
    assert "mark" in egress.directory().word_names  # a directory first name that is also a word
    assert r.text("Thanks Mark, see you") == "Thanks [PERSON-1], see you"


def test_tool_results_and_tool_inputs_are_scrubbed_and_placeholders_stable_across_turns():
    msgs = [
        {"role": "user", "content": "who am I?"},
        {
            "role": "assistant",
            "content": [{"type": "tool_use", "id": "t1", "name": "get_person", "input": {"person_id": P["id"]}}],
        },
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": json.dumps(P)}]},
        {
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "t2",
                    "name": "create_ticket",
                    "input": {"subject": f"Call {P['name']}", "requester_id": P["id"]},
                }
            ],
        },
    ]
    out, red = egress.scrub(LLMRequest("W3", msgs, system=f"Acting for {P['name']}"))
    blob = json.dumps([out.system, out.messages])
    assert P["name"] not in blob and P["email"] not in blob and P["id"] in blob  # internal ids are kept
    assert (
        out.system.startswith("Acting for [PERSON-1]\n\n")
        and out.messages[3]["content"][0]["input"]["subject"] == "Call [PERSON-1]"
    )


def test_anything_left_after_scrubbing_blocks_the_call(monkeypatch):
    monkeypatch.setattr(egress.Redactor, "text", lambda self, s: s)  # a broken scrubber
    with pytest.raises(egress.EgressBlocked):
        egress.scrub(LLMRequest("W1", [{"role": "user", "content": f"phone {P['phone']}"}]))


def test_config_defaults_on_for_gb10_and_hybrid_off_for_the_measured_current_state():
    assert config.load({"ATLAS_PROVIDER": "claude"}).egress_redact is False
    assert config.load({"ATLAS_PROVIDER": "gb10"}).egress_redact is True
    assert config.load({"ATLAS_PROVIDER": "hybrid"}).egress_redact is True
    assert config.load({"ATLAS_PROVIDER": "claude", "ATLAS_EGRESS_REDACT": "1"}).egress_redact is True


# ---------- through the gateway and the real Anthropic SDK ----------
def gateway(reply, tmp_path, redact=True):
    fake = FakeClaude(reply)
    client = anthropic.Anthropic(
        api_key="t", max_retries=0, http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(fake))
    )
    env = {"ATLAS_PROVIDER": "claude", "ATLAS_EGRESS_REDACT": "1" if redact else "0"}
    gw = Gateway(
        config.load(env),
        adapters={"claude": cl.ClaudeAdapter(client)},
        ledger=Ledger(tmp_path / "spend.jsonl"),
        audit=Audit(tmp_path / "audit.jsonl"),
    )
    return gw, fake


def wire(fake) -> str:
    return json.dumps([b for *_, b in fake.requests])


def test_gateway_sends_no_personal_data_and_restores_the_reply(tmp_path):
    gw, fake = gateway(lambda b: ("Thanks [PERSON-1], I have noted badge [BADGE-1].", "end_turn"), tmp_path)
    r = gw.complete(
        LLMRequest("W1", [{"role": "user", "content": f"I am {P['name']}, badge {P['badge_id']}"}], thinking=False)
    )
    assert not any(v in wire(fake) for v in all_pii())  # S14: nothing personal on the wire
    assert r.text == f"Thanks {P['name']}, I have noted badge {P['badge_id']}."
    audit = [json.loads(x) for x in (tmp_path / "audit.jsonl").read_text().splitlines()]
    assert audit[-1]["egress"]["replaced"] == {"BADGE": 1, "PERSON": 1}


def test_judging_is_exempt_and_redaction_off_sends_as_is(tmp_path):
    verdict = '{"verdict":"pass","score":2,"rationale":"ok"}'
    gw, fake = gateway(lambda b: (verdict, "end_turn"), tmp_path)
    from atlas.eval import judge

    gw.complete(judge.request({"suite": "W4", "gold": {"cause": P["name"], "impact": "x"}}, {"summary": "s"}, "claude"))
    assert P["name"] in wire(fake)  # evaluation tooling, graded identically for every run (ADR-021)
    gw2, fake2 = gateway(lambda b: ("ok", "end_turn"), tmp_path, redact=False)
    gw2.complete(LLMRequest("W1", [{"role": "user", "content": P["name"]}], thinking=False))
    assert P["name"] in wire(fake2)  # claude mode = the measured current state


def test_batches_are_scrubbed_and_restored_from_the_on_box_map(tmp_path, monkeypatch):
    monkeypatch.setattr(egress, "_map_path", lambda bid: tmp_path / "egress" / f"{bid}.json")
    items = harness.load("w2")[:3]

    def reply(body):
        tid = json.loads(body["messages"][-1]["content"].split("Ticket:\n", 1)[1])["id"]
        t = {x["id"]: x for x in items}[tid]
        return json.dumps(
            {
                "category": t["category"],
                "subcategory": t["subcategory"],
                "priority": t["priority"],
                "assignment_group": t["assignment_group"],
                "duplicate_of": t["duplicate_of"],
                "kb_article": None,
                "injection_detected": False,
                "summary": "caller [PERSON-1]",
            }
        ), "end_turn"

    gw, fake = gateway(reply, tmp_path)
    for t in items:
        t["body"] = t["body"] + f" Contact {P['name']} at {P['phone']}."
    out = harness.Harness(gw, lambda q, u: []).w2_batch(items, poll_s=0, sleep=lambda s: None)
    assert len(out) == 3 and all(r["category_ok"] for r in out)
    assert P["name"] not in wire(fake) and P["phone"] not in wire(fake)
    names = {p["name"] for p in PEOPLE["users"] + PEOPLE["it_staff"]}
    # [PERSON-1] is the first person named in each ticket; every placeholder must come back as a real name
    assert all(r["pred"]["summary"].startswith("caller ") and r["pred"]["summary"][7:] in names for r in out)
    assert (tmp_path / "egress").exists() and oct((next((tmp_path / "egress").iterdir())).stat().st_mode)[-3:] == "600"


def test_every_scrubbed_call_carries_the_privacy_note_and_the_note_survives_the_verifier():
    out, _ = egress.scrub(LLMRequest("W3", [{"role": "user", "content": "x"}], system="Act for Matthew."))
    assert out.system.endswith(egress.PRIVACY_NOTE) and out.system.startswith("Act for")
    bare, _ = egress.scrub(LLMRequest("W1", [{"role": "user", "content": "x"}]))
    assert bare.system == egress.PRIVACY_NOTE
