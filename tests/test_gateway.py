"""Step 2.4: LLM Gateway contract tests. The real Anthropic SDK runs against httpx2.MockTransport, so we assert the
exact request Claude would receive and parse realistic responses. No network, no key, no cost (ADR-010)."""

from __future__ import annotations

import json

import anthropic
import httpx2
import pytest

from atlas import config
from atlas.gateway import claude as cl
from atlas.gateway.costs import Audit, BudgetExceeded, Ledger, cost
from atlas.gateway.gateway import Gateway
from atlas.gateway.gemini import GeminiAdapter
from atlas.gateway.types import LLMRequest, Refused, Truncated
from atlas.itsm.tools import claude_tools


def message(model, content, stop="end_turn", usage=None):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": content,
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": usage
        or {"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
    }


class FakeAPI:
    """Records every request; replies from a queue."""

    def __init__(self, replies):
        self.replies, self.requests = list(replies), []

    def __call__(self, req):
        body = json.loads(req.content) if req.content else None
        self.requests.append((req.method, req.url.path, body))
        status, payload = self.replies.pop(0)
        if isinstance(payload, str):
            return httpx2.Response(status, content=payload.encode(), headers={"content-type": "application/x-jsonl"})
        return httpx2.Response(status, json=payload)


def client(fake):
    return anthropic.Anthropic(
        api_key="test-key",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(fake)),
    )


@pytest.fixture
def gw(tmp_path):
    def make(replies, cap=50.0):
        fake = FakeAPI(replies)
        g = Gateway(
            config.load(
                {"ATLAS_PROVIDER": "claude", "ATLAS_BUDGET_CAP_USD": str(cap), "ATLAS_BUDGET_WARN_USD": str(cap)}
            ),
            adapters={"claude": cl.ClaudeAdapter(client(fake))},
            ledger=Ledger(
                tmp_path / "spend.jsonl", caps={"claude": cap, "gemini": 10}, warn={"claude": cap, "gemini": 8}
            ),
            audit=Audit(tmp_path / "audit.jsonl"),
        )
        return g, fake

    return make


# ---------- request shapes per feature ----------
def test_w1_caches_the_system_prompt_and_routes_to_sonnet(gw):
    g, fake = gw(
        [
            (
                200,
                message(
                    "claude-sonnet-5-5",
                    [{"type": "text", "text": "See KB-0073."}],
                    usage={
                        "input_tokens": 50,
                        "output_tokens": 20,
                        "cache_read_input_tokens": 6000,
                        "cache_creation_input_tokens": 0,
                    },
                ),
            )
        ]
    )
    r = g.complete(LLMRequest("W1", [{"role": "user", "content": "password length?"}], system="S" * 100))
    _, path, body = fake.requests[0]
    assert path == "/v1/messages" and body["model"] == "claude-sonnet-5-5"
    assert body["system"] == [{"type": "text", "text": "S" * 100, "cache_control": {"type": "ephemeral"}}]
    assert body["thinking"] == {"type": "adaptive"} and "tools" not in body
    assert r.text == "See KB-0073." and r.usage["cache_read_input_tokens"] == 6000
    assert r.usd == pytest.approx(cost("claude-sonnet-5-5", r.usage))


def test_w2_structured_output_on_haiku_without_prefill(gw):
    schema = {
        "type": "object",
        "properties": {"priority": {"type": "string"}},
        "required": ["priority"],
        "additionalProperties": False,
    }
    g, fake = gw([(200, message("claude-haiku-5-5", [{"type": "text", "text": '{"priority":"P3"}'}]))])
    r = g.complete(LLMRequest("W2", [{"role": "user", "content": "ticket"}], schema=schema, thinking=False))
    body = fake.requests[0][2]
    assert body["model"] == "claude-haiku-5-5"
    assert body["output_config"] == {"format": {"type": "json_schema", "schema": schema}}
    assert body["thinking"] == {"type": "disabled"} and body["messages"][-1]["role"] == "user"
    assert json.loads(r.text) == {"priority": "P3"}


def test_w3_strict_tools_auto_choice_and_tool_calls_parsed(gw):
    reply = message(
        "claude-sonnet-5-5",
        [
            {"type": "text", "text": "Checking."},
            {"type": "tool_use", "id": "toolu_1", "name": "get_person", "input": {"person_id": "U00001"}},
        ],
        stop="tool_use",
    )
    g, fake = gw([(200, reply)])
    r = g.complete(
        LLMRequest("W3", [{"role": "user", "content": "am I locked?"}], tools=claude_tools(), thinking=False)
    )
    body = fake.requests[0][2]
    assert body["tool_choice"] == {"type": "auto"} and all(t["strict"] for t in body["tools"])
    assert body["thinking"] == {"type": "between_tools"}  # Sonnet 5.5 thinking-off form
    assert r.tool_calls == [{"id": "toolu_1", "name": "get_person", "input": {"person_id": "U00001"}}]
    assert r.content[1]["type"] == "tool_use"  # raw blocks kept for the next turn


def test_w4_opus_omits_thinking_sets_effort_and_streams_large_outputs(gw):
    sse = "".join(
        f"event: {e}\ndata: {json.dumps(d)}\n\n"
        for e, d in [
            (
                "message_start",
                {"type": "message_start", "message": {**message("claude-opus-5-5", []), "stop_reason": None}},
            ),
            (
                "content_block_start",
                {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
            ),
            (
                "content_block_delta",
                {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": '{"cause":"x"}'}},
            ),
            ("content_block_stop", {"type": "content_block_stop", "index": 0}),
            (
                "message_delta",
                {
                    "type": "message_delta",
                    "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                    "usage": {"output_tokens": 9},
                },
            ),
            ("message_stop", {"type": "message_stop"}),
        ]
    )

    def stream_reply(req):
        fake.requests.append((req.method, req.url.path, json.loads(req.content)))
        return httpx2.Response(200, content=sse.encode(), headers={"content-type": "text/event-stream"})

    fake = FakeAPI([])
    g = gw([])[0]
    g.adapters["claude"] = cl.ClaudeAdapter(
        anthropic.Anthropic(
            api_key="t",
            max_retries=0,
            http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(stream_reply)),
        )
    )
    r = g.complete(
        LLMRequest(
            "W4", [{"role": "user", "content": "bundle"}], schema={"type": "object"}, effort="high", max_tokens=32_000
        )
    )
    body = fake.requests[0][2]
    assert body["model"] == "claude-opus-5-5" and body["stream"] is True
    assert "thinking" not in body and body["output_config"]["effort"] == "high"
    assert r.text == '{"cause":"x"}'


def test_thinking_param_never_sends_forbidden_forms():
    assert cl.thinking_param("claude-opus-5-5", False) is None
    p = cl.build_params(LLMRequest("W3", [], thinking=False, effort="max"), "claude-sonnet-5-5")
    assert p["thinking"] == {"type": "between_tools"} and p["output_config"]["effort"] == "high"
    for m in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"):
        for want in (True, False):
            assert "budget_tokens" not in json.dumps(cl.build_params(LLMRequest("W1", [], thinking=want), m))


# ---------- stop reasons, errors, budget, audit ----------
def test_refusal_and_truncation_raise_and_are_audited(gw, tmp_path):
    g, _ = gw(
        [
            (200, message("claude-sonnet-5-5", [], stop="refusal")),
            (200, message("claude-haiku-5-5", [{"type": "text", "text": '{"a":'}], stop="max_tokens")),
        ]
    )
    with pytest.raises(Refused):
        g.complete(LLMRequest("W1", [{"role": "user", "content": "x"}]))
    with pytest.raises(Truncated):
        g.complete(LLMRequest("W2", [{"role": "user", "content": "x"}]))
    log = [json.loads(x) for x in (tmp_path / "audit.jsonl").read_text().splitlines()]
    assert [x["outcome"] for x in log] == ["error:Refused", "error:Truncated"]
    billed = cost("claude-sonnet-5-5", {"input_tokens": 1000, "output_tokens": 200}) + cost(
        "claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 200}
    )
    assert g.ledger.spent("claude") == pytest.approx(billed)  # still billed


def test_budget_cap_blocks_before_any_network_call(gw):
    g, fake = gw([(200, message("claude-opus-5-5", [{"type": "text", "text": "x"}]))], cap=0.01)
    with pytest.raises(BudgetExceeded):
        g.complete(LLMRequest("W4", [{"role": "user", "content": "x" * 30_000}], max_tokens=8000))
    assert fake.requests == []


def test_spend_is_recorded_and_audit_never_contains_prompt_text(gw, tmp_path):
    g, _ = gw([(200, message("claude-haiku-5-5", [{"type": "text", "text": "ok"}]))])
    secret_text = "badge 123456 phone +1-555-0123"
    g.complete(LLMRequest("W2", [{"role": "user", "content": secret_text}]))
    assert g.ledger.spent("claude") == pytest.approx(
        cost("claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 200})
    )
    audit = (tmp_path / "audit.jsonl").read_text()
    assert "555-0123" not in audit and "123456" not in audit and '"request_sha"' in audit


def test_http_error_is_audited_and_releases_the_reservation(gw, tmp_path):
    g, _ = gw([(500, {"type": "error", "error": {"type": "api_error", "message": "boom"}})])
    with pytest.raises(anthropic.APIStatusError):
        g.complete(LLMRequest("W1", [{"role": "user", "content": "x"}]))
    assert g.ledger.spent("claude") == 0 and g.ledger.reserved["claude"] == 0
    assert json.loads((tmp_path / "audit.jsonl").read_text().splitlines()[-1])["outcome"].startswith("error")


def test_gb10_route_uses_the_vllm_adapter_at_the_configured_url_and_override_is_w2_only(gw):
    from atlas.gateway.vllm import VLLMAdapter

    g, _ = gw([])
    g.settings = config.load({"ATLAS_PROVIDER": "gb10", "ATLAS_VLLM_URL": "http://127.0.0.1:9/v1"})
    assert g.route(LLMRequest("W1", [])) == ("vllm", config.GB10_MODEL)
    ad = g._adapter("vllm")
    assert isinstance(ad, VLLMAdapter) and ad.url == "http://127.0.0.1:9/v1/chat/completions"
    with pytest.raises(config.ConfigError):
        g.route(LLMRequest("W1", [], model_override="gemini-3.5-flash-lite"))


# ---------- batches ----------
def test_w2_batch_submit_and_collect_by_custom_id_at_half_price(gw):
    lines = (
        "\n".join(
            json.dumps(
                {
                    "custom_id": f"TCK-{i}",
                    "result": {
                        "type": "succeeded",
                        "message": message("claude-haiku-5-5", [{"type": "text", "text": "{}"}]),
                    },
                }
            )
            for i in (2, 1)
        )
        + "\n"
        + json.dumps(
            {
                "custom_id": "TCK-3",
                "result": {
                    "type": "errored",
                    "error": {"type": "error", "error": {"type": "api_error", "message": "x"}},
                },
            }
        )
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
        "request_counts": {"processing": 0, "succeeded": 2, "errored": 1, "canceled": 0, "expired": 0},
    }
    g, fake = gw([(200, batch), (200, batch), (200, batch), (200, lines)])
    reqs = [
        LLMRequest(
            "W2",
            [{"role": "user", "content": f"t{i}"}],
            schema={"type": "object"},
            custom_id=f"TCK-{i}",
            thinking=False,
        )
        for i in (1, 2, 3)
    ]
    sub = g.submit_batch(reqs)
    _, path, body = fake.requests[0]
    assert path == "/v1/messages/batches" and [r["custom_id"] for r in body["requests"]] == ["TCK-1", "TCK-2", "TCK-3"]
    assert body["requests"][0]["params"]["output_config"]["format"]["type"] == "json_schema"
    out = g.collect_batch(sub["batch_id"], sub["model"], sub["held_usd"])
    res = out["results"]
    assert set(res) == {"TCK-1", "TCK-2", "TCK-3"} and isinstance(res["TCK-3"], Exception)
    assert out["usd"] == pytest.approx(
        2 * cost("claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 200}, batch=True)
    )
    assert g.ledger.reserved["claude"] == 0


def test_batch_requires_unique_custom_ids():
    with pytest.raises(ValueError):
        cl.ClaudeAdapter(object()).submit_batch(
            [LLMRequest("W2", [], custom_id="a"), LLMRequest("W2", [], custom_id="a")], "m"
        )


# ---------- Gemini (W2 bake-off vendor) ----------
def test_gemini_request_shape_and_usage(tmp_path):
    seen = {}

    def transport(url, body, headers, timeout):
        seen.update(url=url, body=json.loads(body), auth=headers["Authorization"])
        return 200, json.dumps(
            {
                "model": "gemini-3.5-flash-lite",
                "choices": [{"finish_reason": "stop", "message": {"content": '{"priority":"P2"}'}}],
                "usage": {"prompt_tokens": 900, "completion_tokens": 30},
            }
        ).encode()

    g = Gateway(
        config.load({"ATLAS_PROVIDER": "claude"}),
        adapters={"gemini": GeminiAdapter(transport, key="k")},
        ledger=Ledger(tmp_path / "s.jsonl"),
        audit=Audit(tmp_path / "a.jsonl"),
    )
    r = g.complete(
        LLMRequest(
            "W2",
            [{"role": "user", "content": "ticket"}],
            system="taxonomy",
            schema={"type": "object"},
            model_override="gemini-3.5-flash-lite",
        )
    )
    assert seen["url"].endswith("/openai/chat/completions") and seen["auth"] == "Bearer k"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "taxonomy"}
    assert seen["body"]["response_format"]["type"] == "json_schema"
    assert r.usage["input_tokens"] == 900 and g.ledger.spent("gemini") == pytest.approx(r.usd) and r.usd > 0


def test_local_only_blocks_every_cloud_route():
    with pytest.raises(config.ConfigError):
        config.load({"ATLAS_PROVIDER": "claude", "ATLAS_LOCAL_ONLY": "1"})
    g = Gateway(config.load({"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}))
    with pytest.raises(config.ConfigError):
        g.route(LLMRequest("W2", [], model_override="gemini-3.5-flash-lite"))


def test_gb10_model_can_judge_locally_even_under_local_only():
    from atlas import config
    from atlas.gateway.gateway import Gateway
    from atlas.gateway.types import LLMRequest

    gw = Gateway(config.load({"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}))
    req = LLMRequest("judge", [{"role": "user", "content": "x"}], model_override=config.GB10_MODEL)
    assert gw.route(req) == ("vllm", config.GB10_MODEL)
