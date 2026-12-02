"""Claude adapter: maps Atlas features onto the Messages API with the official Anthropic SDK (ADR-005).

Feature mapping (verified against the current API reference, 2026-12-01):
- **Caching (W1, W3):** the stable system prompt is sent as a text block with `cache_control: ephemeral`; hits are
  read back from `usage.cache_read_input_tokens`.
- **Structured output (W2, W4):** `output_config.format = {type: json_schema, schema}`; no assistant prefill.
- **Thinking:** Opus 5.5 always thinks (field omitted; depth via `output_config.effort`). Sonnet 5.5 turns it off with
  `{type: between_tools}`; Haiku 5.5 with `{type: disabled}`. Never `budget_tokens`.
- **Tools (W3):** `strict: true` tools with `tool_choice: auto` (forced tool choice is rejected on Sonnet/Opus 5.5).
- **Batch (W2):** Message Batches, results matched by `custom_id` (unordered), billed at 50%.
- **Streaming:** used when asked, and always above 16K max_tokens (non-streaming requests time out there).
- `stop_reason` is checked before content is used: `refusal` and `max_tokens` raise.
"""

from __future__ import annotations

import time

from atlas.gateway.types import LLMRequest, LLMResponse, Refused, Truncated

STREAM_ABOVE = 16_000


def thinking_param(model: str, want: bool) -> dict | None:
    if model.startswith("claude-opus-5-5"):
        return None  # always on; `disabled` is a 400
    if want:
        return {"type": "adaptive"}
    if model.startswith("claude-sonnet-5-5"):
        return {"type": "between_tools"}
    return {"type": "disabled"}


def build_params(req: LLMRequest, model: str) -> dict:
    p: dict = {"model": model, "max_tokens": req.max_tokens, "messages": req.messages}
    if req.system:
        p["system"] = [{"type": "text", "text": req.system, "cache_control": {"type": "ephemeral"}}]
    if req.tools:
        p["tools"] = req.tools
        p["tool_choice"] = {"type": "auto"}
    oc: dict = {}
    if req.schema:
        oc["format"] = {"type": "json_schema", "schema": req.schema}
    effort = req.effort
    if not req.thinking and model.startswith(("claude-sonnet-5-5", "claude-haiku-5-5")) and effort in ("xhigh", "max"):
        effort = "high"  # thinking-off is only accepted at effort <= high
    if effort:
        oc["effort"] = effort
    if oc:
        p["output_config"] = oc
    t = thinking_param(model, req.thinking)
    if t:
        p["thinking"] = t
    return p


def normalise(msg, batch: bool = False) -> LLMResponse:
    """SDK Message → LLMResponse. Raises on refusal / truncation."""
    u = msg.usage
    usage = {
        "input_tokens": u.input_tokens,
        "output_tokens": u.output_tokens,
        "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0,
        "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0,
    }
    if msg.stop_reason == "refusal":
        raise Refused(f"{msg.model} refused", usage, msg.model)
    if msg.stop_reason == "max_tokens":
        raise Truncated(f"{msg.model} hit max_tokens", usage, msg.model)
    text = "".join(b.text for b in msg.content if b.type == "text")
    calls = [{"id": b.id, "name": b.name, "input": b.input} for b in msg.content if b.type == "tool_use"]
    return LLMResponse(
        text,
        calls,
        msg.stop_reason,
        msg.model,
        usage,
        [b.model_dump(exclude_none=True) for b in msg.content],
        batch=batch,
        raw=msg.model_dump(mode="json", exclude_none=True),
    )


class ClaudeAdapter:
    def __init__(self, client=None):
        if client is None:
            import anthropic

            from atlas.gen.client import secret

            client = anthropic.Anthropic(api_key=secret("ANTHROPIC_API_KEY") or None)
        self.client = client

    def complete(self, req: LLMRequest, model: str) -> LLMResponse:
        params = build_params(req, model)
        t = time.monotonic()
        if req.stream or req.max_tokens > STREAM_ABOVE:
            with self.client.messages.stream(**params) as s:
                msg = s.get_final_message()
        else:
            msg = self.client.messages.create(**params)
        r = normalise(msg)
        r.latency_ms = round((time.monotonic() - t) * 1000, 1)
        return r

    # ---- Message Batches (W2 backlog, baseline runs) ----
    def submit_batch(self, reqs: list[LLMRequest], model: str) -> str:
        if len({r.custom_id for r in reqs}) != len(reqs) or any(not r.custom_id for r in reqs):
            raise ValueError("every batch request needs a unique custom_id")
        batch = self.client.messages.batches.create(
            requests=[{"custom_id": r.custom_id, "params": build_params(r, model)} for r in reqs]
        )
        return batch.id

    def batch_status(self, batch_id: str) -> dict:
        b = self.client.messages.batches.retrieve(batch_id)
        c = b.request_counts
        return {
            "status": b.processing_status,
            "processing": c.processing,
            "succeeded": c.succeeded,
            "errored": c.errored,
            "canceled": c.canceled,
            "expired": c.expired,
        }

    def batch_results(self, batch_id: str) -> dict[str, LLMResponse | Exception]:
        out: dict[str, LLMResponse | Exception] = {}
        for res in self.client.messages.batches.results(batch_id):
            if res.result.type == "succeeded":
                try:
                    out[res.custom_id] = normalise(res.result.message, batch=True)
                except (Refused, Truncated) as e:
                    out[res.custom_id] = e
            else:
                out[res.custom_id] = RuntimeError(f"batch item {res.result.type}")
        return out
