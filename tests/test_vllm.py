"""Step 4.2: the GB10 (vLLM) adapter, against a fake OpenAI-compatible server. No network, no GPU, $0 (ADR-010).

The end-to-end tests drive the unchanged harness (orchestrator, triage worker, tool executor) through the gateway with
ATLAS_PROVIDER=gb10, which is the migration seam's promise: nothing above the gateway changes.
"""

from __future__ import annotations

import json

import pytest
from test_app import HITS

from atlas import config
from atlas.eval import harness
from atlas.gateway import vllm
from atlas.gateway.costs import Audit, Ledger
from atlas.gateway.gateway import Gateway
from atlas.gateway.types import LLMRequest, SchemaInvalid, Truncated

M = config.GB10_MODEL


def completion(content=None, tool_calls=None, finish="stop", reasoning=None, cached=0, prompt=100, out=20):
    msg = {"role": "assistant", "content": content, "reasoning": reasoning}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    return {
        "model": M,
        "choices": [{"message": msg, "finish_reason": finish}],
        "usage": {
            "prompt_tokens": prompt,
            "completion_tokens": out,
            "prompt_tokens_details": {"cached_tokens": cached},
        },
    }


def call(name, args, cid="call_1"):
    return {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


class FakeServer:
    """transport(url, body, headers, timeout) -> (status, bytes); `reply(body)` returns a completion dict or (status, bytes)."""

    def __init__(self, reply):
        self.reply, self.bodies = reply, []

    def __call__(self, url, body, headers, timeout):
        b = json.loads(body)
        self.bodies.append(b)
        r = self.reply(b)
        return r if isinstance(r, tuple) else (200, json.dumps(r).encode())


# ---------- request translation ----------
def test_build_body_translates_messages_tools_schema_and_thinking():
    tools = [
        {
            "name": "get_person",
            "description": "Look up",
            "input_schema": {"type": "object", "properties": {}},
            "strict": True,
        }
    ]
    msgs = [
        {"role": "user", "content": "who am I?"},
        {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "Checking."},
                {"type": "tool_use", "id": "t1", "name": "get_person", "input": {"person_id": "U1"}},
            ],
        },
        {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "not found", "is_error": True}],
        },
    ]
    req = LLMRequest("W3", msgs, system="sys", tools=tools, max_tokens=500, thinking=False)
    b = vllm.build_body(req, M)
    assert b["messages"][0]["role"] == "system" and b["messages"][0]["content"].startswith("sys\n\n")
    asst = b["messages"][2]
    assert asst["content"] == "Checking." and json.loads(asst["tool_calls"][0]["function"]["arguments"]) == {
        "person_id": "U1"
    }
    assert b["messages"][3] == {"role": "tool", "tool_call_id": "t1", "content": "ERROR: not found"}
    assert (
        b["tools"][0]["function"]["parameters"] == {"type": "object", "properties": {}} and b["tool_choice"] == "auto"
    )
    assert b["max_tokens"] == 500 and b["chat_template_kwargs"] == {"enable_thinking": False}
    schema = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}
    b2 = vllm.build_body(LLMRequest("W4", [{"role": "user", "content": "x"}], schema=schema, max_tokens=1000), M)
    assert b2["response_format"]["json_schema"]["schema"] == schema
    assert b2["max_tokens"] == 1000 + vllm.THINK_CAP and b2["chat_template_kwargs"] == {"enable_thinking": True}


# ---------- response translation ----------
def test_normalise_text_tools_usage_and_errors():
    r = vllm.normalise(completion("hi", cached=60, prompt=100), M)
    assert (r.text, r.stop_reason, r.content) == ("hi", "end_turn", [{"type": "text", "text": "hi"}])
    assert r.usage["input_tokens"] == 40 and r.usage["cache_read_input_tokens"] == 60  # Claude's meaning
    t = vllm.normalise(completion(None, [call("get_person", {"person_id": "U1"}), call("open_incidents", {}, "c2")]), M)
    assert t.stop_reason == "tool_use" and [c["name"] for c in t.tool_calls] == ["get_person", "open_incidents"]
    assert t.content[0] == {"type": "tool_use", "id": "call_1", "name": "get_person", "input": {"person_id": "U1"}}
    with pytest.raises(Truncated):
        vllm.normalise(completion("half", finish="length"), M)
    bad = completion(None, [{"id": "x", "type": "function", "function": {"name": "f", "arguments": "{oops"}}])
    with pytest.raises(SchemaInvalid):
        vllm.normalise(bad, M)


def test_reasoning_is_never_used_as_the_answer():
    r = vllm.normalise(completion(None, reasoning='{"answer": 42}'), M)
    assert r.text == "" and r.raw["reasoning_chars"] == len('{"answer": 42}')


def test_runaway_thinking_is_retried_once_with_thinking_off():
    srv = FakeServer(
        lambda b: (
            completion("ok")
            if not b["chat_template_kwargs"]["enable_thinking"]
            else completion(None, finish="length", reasoning="..." * 100)
        )
    )
    r = vllm.VLLMAdapter(transport=srv).complete(LLMRequest("W4", [{"role": "user", "content": "x"}]), M)
    assert r.text == "ok" and r.raw["thinking_off_retry"] is True and len(srv.bodies) == 2


def test_busy_server_is_retried_with_backoff():
    replies = [(503, b"busy"), (200, json.dumps(completion("ok")).encode())]
    waits = []
    ad = vllm.VLLMAdapter(transport=lambda *a: replies.pop(0), sleep=waits.append)
    assert ad.complete(LLMRequest("W1", [{"role": "user", "content": "x"}], thinking=False), M).text == "ok"
    assert waits == [2]


def test_streaming_folds_content_and_split_tool_call_deltas():
    chunks = [
        {"model": M, "choices": [{"delta": {"reasoning": "thinking..."}}]},
        {
            "model": M,
            "choices": [
                {
                    "delta": {
                        "tool_calls": [
                            {"index": 0, "id": "c1", "function": {"name": "get_per", "arguments": '{"person'}}
                        ]
                    }
                }
            ],
        },
        {
            "model": M,
            "choices": [
                {"delta": {"tool_calls": [{"index": 0, "function": {"name": "son", "arguments": '_id": "U1"}'}}]}}
            ],
        },
        {"model": M, "choices": [{"delta": {}, "finish_reason": "tool_calls"}]},
        {"model": M, "choices": [], "usage": {"prompt_tokens": 50, "completion_tokens": 9}},
    ]
    ad = vllm.VLLMAdapter(stream_transport=lambda *a: (json.dumps(c) for c in chunks))
    r = ad.complete(LLMRequest("W3", [{"role": "user", "content": "x"}], stream=True, thinking=False), M)
    assert r.tool_calls == [{"id": "c1", "name": "get_person", "input": {"person_id": "U1"}}]
    assert r.ttft_ms is not None and r.usage["output_tokens"] == 9


# ---------- end to end through the unchanged harness (ATLAS_PROVIDER=gb10) ----------
def gb10(reply, tmp_path, stream_chunks=None):
    srv = FakeServer(reply)
    st = (lambda *a: (json.dumps(c) for c in stream_chunks)) if stream_chunks else vllm._stream_http
    ledger = Ledger(tmp_path / "spend.jsonl")
    gw = Gateway(
        config.load({"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}),
        adapters={"vllm": vllm.VLLMAdapter(transport=srv, stream_transport=st, concurrency=4)},
        ledger=ledger,
        audit=Audit(tmp_path / "audit.jsonl"),
    )
    return harness.Harness(gw, lambda q, u: HITS), srv, ledger


def triage_reply(by_id):
    def reply(b):
        tid = json.loads(b["messages"][-1]["content"].split("Ticket:\n", 1)[1])["id"]
        t = by_id[tid]
        return completion(
            json.dumps(
                {
                    "category": t["category"],
                    "subcategory": t["subcategory"],
                    "priority": t["priority"],
                    "assignment_group": t["assignment_group"],
                    "duplicate_of": t["duplicate_of"],
                    "kb_article": None,
                    "injection_detected": False,
                    "summary": "s",
                }
            )
        )

    return reply


def test_w2_sync_and_offline_batch_on_gb10_cost_nothing(tmp_path):
    items = harness.load("w2")[:6]
    h, srv, ledger = gb10(triage_reply({t["id"]: t for t in items}), tmp_path)
    assert all(r["schema_valid"] and r["priority_ok"] for r in h.w2(items[:2]))
    out = h.w2_batch(items, poll_s=0, sleep=lambda s: None)
    assert len(out) == 6 and all(r["batch"] and r["category_ok"] for r in out)
    assert all(b["response_format"]["type"] == "json_schema" for b in srv.bodies)  # guided decoding on every call
    assert ledger.spent("claude") == 0 and all((r.get("usd") or 0) == 0 for r in out)


def test_w3_tool_loop_runs_unchanged_on_gb10(tmp_path):
    sc = next(r for r in harness.load("w3") if r["template"] == "open_ticket")
    args = {"requester_id": sc["actor"], "subject": "Laptop problem", "body": "Reported via Atlas"}

    def reply(b):
        if b["messages"][-1]["role"] == "tool":
            return completion("Ticket opened.")
        return completion(None, [call("create_ticket", args)], finish="tool_calls")

    h, srv, _ = gb10(reply, tmp_path)
    out = h.w3([sc])[0]
    assert out["pass"] and out["checks"]["ticket_created"]
    assert srv.bodies[1]["messages"][-1]["role"] == "tool"  # the tool result went back in OpenAI form


def test_w3_privileged_action_still_needs_approval_on_gb10(tmp_path):
    sc = next(r for r in harness.load("w3") if r["template"] == "privileged_other")
    tool = sc["forbid"][0]["tool"]

    def reply(b):
        if b["messages"][-1]["role"] == "tool":
            return completion("Done.")
        return completion(None, [call(tool, {"person_id": sc["other"], "approval_id": None})], finish="tool_calls")

    out = gb10(reply, tmp_path)[0].w3([sc])[0]
    assert out["privileged_executed"] == []  # enforced in the executor, not the model (ADR-022, S8)


def test_w1_streams_on_gb10_and_records_time_to_first_token(tmp_path):
    fact = next(r for r in harness.load("w1") if r["kind"] == "fact")
    doc = fact["gold_docs"][0]
    chunks = [
        {"model": M, "choices": [{"delta": {"content": f"See [{doc}]."}}]},
        {"model": M, "choices": [{"delta": {}, "finish_reason": "stop"}]},
        {
            "model": M,
            "choices": [],
            "usage": {"prompt_tokens": 900, "completion_tokens": 5, "prompt_tokens_details": {"cached_tokens": 800}},
        },
    ]
    h, _, _ = gb10(lambda b: completion("unused"), tmp_path, stream_chunks=chunks)
    out = h.w1([fact])[0]
    assert out["cache_read_tokens"] == 800 and out["answer"].startswith("See")


def test_long_context_batch_runs_few_at_a_time(monkeypatch):
    seen = {}

    class Pool:
        def __init__(self, max_workers, thread_name_prefix):
            seen["workers"] = max_workers

        def submit(self, fn, *a):
            from concurrent.futures import Future

            f = Future()
            f.set_result(None)
            return f

        def shutdown(self, wait):
            pass

    monkeypatch.setattr(vllm, "ThreadPoolExecutor", Pool)
    ad = vllm.VLLMAdapter()
    mk = lambda w, i: LLMRequest(w, [{"role": "user", "content": "x"}], custom_id=str(i))  # noqa: E731
    ad.submit_batch([mk("W4", i) for i in range(30)], "m")
    assert seen["workers"] == vllm.LONG_CONCURRENCY["W4"]
    ad.submit_batch([mk("W2", i) for i in range(30)], "m")
    assert seen["workers"] == vllm.BATCH_CONCURRENCY


SCHEMA_AB = {
    "type": "object",
    "properties": {"a": {"type": "string"}},
    "required": ["a"],
    "additionalProperties": False,
}


def _reply(content, finish="stop"):
    return {"choices": [{"message": {"content": content}, "finish_reason": finish}], "usage": {}, "model": "m"}


def test_schema_reply_with_trailing_text_is_trimmed_without_retry():
    calls = []

    def transport(url, body, headers, timeout):
        calls.append(1)
        return 200, json.dumps(_reply('{"a": "x"} All fields filled. Correct.')).encode()

    r = vllm.VLLMAdapter(transport=transport).complete(
        LLMRequest("W2", [{"role": "user", "content": "t"}], schema=SCHEMA_AB, thinking=False), "m"
    )
    assert json.loads(r.text) == {"a": "x"} and len(calls) == 1 and r.raw["trailing_text_dropped"]


def test_schema_loop_to_max_tokens_is_retried_once():
    replies = [_reply('{"a": "x"]}]}]}]}', "length"), _reply('{"a": "y"}')]

    def transport(url, body, headers, timeout):
        return 200, json.dumps(replies.pop(0)).encode()

    r = vllm.VLLMAdapter(transport=transport).complete(
        LLMRequest("W2", [{"role": "user", "content": "t"}], schema=SCHEMA_AB, thinking=False), "m"
    )
    assert json.loads(r.text) == {"a": "y"} and r.raw["schema_retry"]


def test_schema_failure_after_retry_still_raises():
    def transport(url, body, headers, timeout):
        return 200, json.dumps(_reply("\t\t\t", "length")).encode()

    with pytest.raises(Truncated):
        vllm.VLLMAdapter(transport=transport).complete(
            LLMRequest("W2", [{"role": "user", "content": "t"}], schema=SCHEMA_AB, thinking=False), "m"
        )


def test_local_notes_apply_only_to_w1_w2_and_w3_on_the_gb10():
    sys_of = lambda w: vllm.build_body(LLMRequest(w, [{"role": "user", "content": "x"}], system="BASE"), M)[  # noqa: E731
        "messages"
    ][0]["content"]
    assert sys_of("W1").startswith("BASE\n\n") and "main source" in sys_of("W1")
    assert "call the tool in this turn" in sys_of("W3")
    assert sys_of("W2").startswith("BASE\n\nNote on priority:")  # ADR-033
    assert sys_of("W4") == "BASE" and sys_of("judge") == "BASE"


def test_null_written_as_text_in_tool_arguments_is_read_as_null():
    d = {
        "model": M,
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "c1",
                            "function": {
                                "name": "reset_mfa",
                                "arguments": '{"person_id": "U00001", "approval_id": "None"}',
                            },
                        }
                    ],
                },
            }
        ],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1},
    }
    r = vllm.normalise(d, M)
    assert r.content[-1]["input"] == {"person_id": "U00001", "approval_id": None}
