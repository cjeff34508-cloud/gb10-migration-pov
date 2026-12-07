"""Provider-neutral request/response types used by every adapter."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LLMRequest:
    workload: str  # atlas.config.Workload value (W1..W4, judge)
    messages: list[dict]  # Messages-API shaped turns: {"role": "user"|"assistant", "content": str | [blocks]}
    system: str | None = None  # stable prefix; cached by the Claude adapter
    tools: list[dict] | None = None
    schema: dict | None = None  # JSON schema for structured output
    max_tokens: int = 2048
    effort: str | None = None  # low | medium | high | xhigh | max
    thinking: bool = True  # False = minimise reasoning where the model allows it
    stream: bool = False
    custom_id: str | None = None  # batch correlation id
    model_override: str | None = None  # bake-off only (W2 vendors); checked by the gateway


@dataclass
class LLMResponse:
    text: str
    tool_calls: list[dict]  # [{"id", "name", "input"}]
    stop_reason: str
    model: str  # model that actually served the request
    usage: dict  # input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens
    content: list[dict] = field(default_factory=list)  # raw assistant blocks, to append unchanged in tool loops
    usd: float = 0.0
    latency_ms: float = 0.0
    ttft_ms: float | None = None  # time to first token, when streamed (S12)
    batch: bool = False
    data: dict | list | None = None  # parsed structured output (set by the gateway when a schema was requested)
    raw: dict | None = None  # the provider message as JSON, recorded as a replay fixture (ADR-010)
    escalated: str | None = None  # hybrid: why the cloud served this (atlas.gateway.router), else None


class StopError(RuntimeError):
    """A response that must not be used as an answer. Carries usage: these responses are still billed."""

    def __init__(self, msg: str, usage: dict | None = None, model: str = ""):
        super().__init__(msg)
        self.usage = usage or {}
        self.model = model


class Refused(StopError):
    """stop_reason == refusal. The caller must not treat partial output as an answer."""


class Truncated(StopError):
    """stop_reason == max_tokens: output is incomplete (structured output may be invalid)."""


class SchemaInvalid(StopError):
    """Structured output that does not parse or does not match the requested schema."""
