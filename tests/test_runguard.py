"""Per-run cap and halt-on-error rule (ADR-010), and the gateway's own structured-output check. Mocked API, $0."""

from __future__ import annotations

import json

import anthropic
import pytest
from test_gateway import gw, message  # noqa: F401  (gw is a fixture)

from atlas.gateway import schemacheck
from atlas.gateway.runguard import RunGuard, RunHalted
from atlas.gateway.types import LLMRequest, Refused, SchemaInvalid, Truncated

SCHEMA = {
    "type": "object",
    "properties": {
        "priority": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
        "dup": {"type": ["string", "null"]},
    },
    "required": ["priority", "dup"],
    "additionalProperties": False,
}
ERR500 = (500, {"type": "error", "error": {"type": "api_error", "message": "boom"}})


def ok(text="hi", model="claude-sonnet-5-5"):
    return (200, message(model, [{"type": "text", "text": text}]))


def w1():
    return LLMRequest("W1", [{"role": "user", "content": "x"}], thinking=False)


def w2():
    return LLMRequest("W2", [{"role": "user", "content": "t"}], schema=SCHEMA, thinking=False)


@pytest.fixture
def guarded(gw):  # noqa: F811
    def make(replies, cap=1.50):
        g, fake = gw(replies)
        g.run = RunGuard("test", cap)
        return g, fake

    return make


def test_per_run_cap_refuses_before_the_network_and_halts(guarded):
    g, fake = guarded([ok()], cap=0.0001)
    with pytest.raises(RunHalted, match="per-run cap"):
        g.complete(w1())
    assert fake.requests == [] and g.ledger.reserved.get("claude", 0) == 0
    with pytest.raises(RunHalted):
        g.complete(w1())
    assert fake.requests == []


def test_cap_counts_spend_already_made_in_the_run(guarded):
    g, fake = guarded([ok(), ok()], cap=0.05)
    g.complete(w1())  # worst case ~$0.02, real cost $0.004
    g.run.spent = 0.04  # as if earlier calls had spent most of the cap
    with pytest.raises(RunHalted):
        g.complete(w1())
    assert len(fake.requests) == 1


def test_first_refusal_halts_the_run(guarded):
    g, fake = guarded([(200, message("claude-sonnet-5-5", [], stop="refusal")), ok()])
    with pytest.raises(Refused):
        g.complete(w1())
    assert g.run.halted.startswith("Refused") and g.run.spent > 0  # refusals are billed
    with pytest.raises(RunHalted):
        g.complete(w1())
    assert len(fake.requests) == 1


def test_schema_violation_is_caught_billed_and_halts(guarded):
    bad = (200, message("claude-haiku-5-5", [{"type": "text", "text": '{"priority":"P9","dup":null}'}]))
    g, fake = guarded([bad, ok()])
    with pytest.raises(SchemaInvalid, match="not in enum"):
        g.complete(w2())
    assert g.ledger.spent("claude") > 0 and g.run.halted.startswith("SchemaInvalid")
    with pytest.raises(RunHalted):
        g.complete(w2())


def test_truncated_structured_output_counts_as_a_schema_failure(guarded):
    g, _ = guarded([(200, message("claude-haiku-5-5", [{"type": "text", "text": '{"pri'}], stop="max_tokens"))])
    with pytest.raises(Truncated):
        g.complete(w2())
    assert g.run.halted.startswith("SchemaInvalid")


def test_valid_structured_output_is_parsed(guarded):
    g, _ = guarded([(200, message("claude-haiku-5-5", [{"type": "text", "text": '{"priority":"P2","dup":null}'}]))])
    assert g.complete(w2()).data == {"priority": "P2", "dup": None} and g.run.halted is None


def test_two_consecutive_errors_halt_but_a_success_resets_the_count(guarded):
    g, fake = guarded([ERR500, ok(), ERR500, ERR500, ok()])
    for expect in (anthropic.APIStatusError, None, anthropic.APIStatusError):
        if expect:
            with pytest.raises(expect):
                g.complete(w1())
        else:
            g.complete(w1())
    assert g.run.halted is None
    with pytest.raises(anthropic.APIStatusError):
        g.complete(w1())
    assert "2 consecutive errors" in g.run.halted
    with pytest.raises(RunHalted):
        g.complete(w1())
    assert len(fake.requests) == 4


def test_deliberate_error_checks_do_not_trip_the_halt_rule(guarded):
    trunc = (200, message("claude-sonnet-5-5", [{"type": "text", "text": "a"}], stop="max_tokens"))
    g, _ = guarded([trunc, trunc, ok()])
    with g.run.expecting_errors():
        for _ in range(2):
            with pytest.raises(Truncated):
                g.complete(w1())
    assert g.run.halted is None and g.complete(w1()).text == "hi"
    assert [e["expected"] for e in g.run.events] == [True, True, False]


def test_batch_with_a_schema_violation_halts_the_run(guarded):
    lines = "\n".join(
        json.dumps(
            {
                "custom_id": cid,
                "result": {"type": "succeeded", "message": message("claude-haiku-5-5", [{"type": "text", "text": t}])},
            }
        )
        for cid, t in (("A", '{"priority":"P3","dup":null}'), ("B", '{"priority":"P3"}'))
    )
    batch = {
        "id": "msgbatch_1",
        "type": "message_batch",
        "processing_status": "ended",
        "created_at": "2026-12-01T00:00:00Z",
        "expires_at": "2026-12-02T00:00:00Z",
        "ended_at": "2026-12-01T01:00:00Z",
        "cancel_initiated_at": None,
        "archived_at": None,
        "results_url": "https://api.anthropic.com/v1/messages/batches/msgbatch_1/results",
        "request_counts": {"processing": 0, "succeeded": 2, "errored": 0, "canceled": 0, "expired": 0},
    }
    g, _ = guarded([(200, batch), (200, batch), (200, batch), (200, lines)])
    reqs = [
        LLMRequest("W2", [{"role": "user", "content": c}], schema=SCHEMA, custom_id=c, thinking=False) for c in "AB"
    ]
    sub = g.submit_batch(reqs)
    out = g.collect_batch(sub["batch_id"], sub["model"], sub["held_usd"], reqs)
    assert out["results"]["A"].data["priority"] == "P3" and isinstance(out["results"]["B"], SchemaInvalid)
    assert g.run.halted.startswith("SchemaInvalid") and g.run.held == 0


def test_schemacheck_subset():
    assert schemacheck.errors({"priority": "P1", "dup": None}, SCHEMA) == []
    assert schemacheck.errors({"priority": "P1", "dup": None, "x": 1}, SCHEMA) == ["$: unexpected x"]
    assert schemacheck.errors({"priority": "P1"}, SCHEMA) == ["$: missing dup"]
    assert schemacheck.errors(True, {"type": "integer"})  # bool is not an integer
    arr = {"type": "array", "items": {"type": "string"}}
    assert schemacheck.errors(["a", 1], arr) == ["$[1]: expected string, got int"]


def test_schemacheck_anyof_nullable_enum():
    s = {"anyOf": [{"type": "string", "enum": ["new", "resolved"]}, {"type": "null"}]}
    assert schemacheck.errors(None, s) == [] and schemacheck.errors("new", s) == []
    assert schemacheck.errors("bogus", s) == ["$: matches none of anyOf"]


def test_rate_mode_counts_refusals_instead_of_halting(guarded):
    refusal = (200, message("claude-sonnet-5-5", [], stop="refusal"))
    g, _ = guarded([refusal] * 5 + [ok()] * 2)
    g.run = RunGuard("app", 1.50, refusals="rate", max_refusals_per_hour=5)
    for _ in range(4):
        with pytest.raises(Refused):
            g.complete(w1())
    assert g.run.halted is None  # four refusals: service continues
    with pytest.raises(Refused):
        g.complete(w1())
    assert "5 refusals in the last hour" in g.run.halted


def test_rate_mode_halts_on_refusal_share_of_a_full_window(guarded):
    refusal = (200, message("claude-sonnet-5-5", [], stop="refusal"))
    g, _ = guarded([ok()] * 3 + [refusal] * 2)
    g.run = RunGuard("app", 1.50, refusals="rate", max_refusals_per_hour=99, max_refusal_share=0.4, window=5)
    for _ in range(3):
        g.complete(w1())
    with pytest.raises(Refused):
        g.complete(w1())
    assert g.run.halted is None  # window not full yet
    with pytest.raises(Refused):
        g.complete(w1())
    assert "40% of the last 5 calls" in g.run.halted


def test_refusal_policy_is_validated():
    with pytest.raises(ValueError):
        RunGuard("x", 1.0, refusals="never")
