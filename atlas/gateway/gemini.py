"""Gemini adapter (W2 only, ADR-009): Google's OpenAI-compatible chat endpoint with a JSON schema response format.

The same endpoint already served the free-tier data generation in step 2.1, so the request shape is proven on this
key. Free tier, synthetic data only. Text-only requests: no tools, no images.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from atlas.gateway.types import LLMRequest, LLMResponse, Refused, Truncated

URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"


def _http(url: str, body: bytes, headers: dict, timeout: float) -> tuple[int, bytes]:
    req = urllib.request.Request(url, body, headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if b.get("type") == "text")


THINK_HEADROOM = 4096
RETRY_STATUS = (429, 500, 503)  # busy / rate-limited / transient: retried with backoff
BACKOFF_S = (5, 20, 60)


class GeminiAdapter:
    def __init__(
        self,
        transport=_http,
        key: str | None = None,
        sleep=time.sleep,
        backoff=BACKOFF_S,
        url: str = URL,
        extra: dict | None = None,
    ):
        self.transport, self.sleep, self.backoff = transport, sleep, backoff
        self._key = key  # "" = no auth (a local server bound to 127.0.0.1)
        self.url, self.extra = url, extra or {}

    def key(self) -> str:
        if self._key is None:
            from atlas.gen.client import secret

            self._key = secret("GEMINI_API_KEY")
        if not self._key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        return self._key

    def build_body(self, req: LLMRequest, model: str) -> dict:
        if req.tools:
            raise ValueError("the Gemini adapter serves W2 (no tools)")
        msgs = [{"role": "system", "content": req.system}] if req.system else []
        msgs += [{"role": m["role"], "content": _text(m["content"])} for m in req.messages]
        # Gemini 3.x thinks even when asked not to, and its thinking counts against max_tokens: 3.8 Flash spent ~765 of
        # an 800-token W2 budget thinking and was cut off (bake-off, 2026-12-05). Cloud Gemini gets headroom for it;
        # only tokens used are billed. The local judge (key "") turns thinking off and needs none.
        headroom = THINK_HEADROOM if self._key != "" else 0
        body = {
            "model": model,
            "messages": msgs,
            "max_tokens": req.max_tokens + headroom,
            "temperature": 0,
            **self.extra,
        }
        if req.schema:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "out", "strict": True, "schema": req.schema},
            }
        return body

    def complete(self, req: LLMRequest, model: str) -> LLMResponse:
        body = json.dumps(self.build_body(req, model)).encode()
        headers = {"Content-Type": "application/json"}
        if self._key != "":
            headers["Authorization"] = f"Bearer {self.key()}"
        t = time.monotonic()
        status, raw = self.transport(self.url, body, headers, 120.0)
        for wait in self.backoff:  # free tier: 503 "high demand" and 429 quota spikes are usually short
            if status not in RETRY_STATUS:
                break
            self.sleep(wait)
            status, raw = self.transport(self.url, body, headers, 120.0)
        if status != 200:
            raise RuntimeError(f"Gemini HTTP {status}: {raw[:200].decode('utf-8', 'replace')}")
        d = json.loads(raw)
        ch = d["choices"][0]
        u = d.get("usage") or {}
        usage = {
            "input_tokens": u.get("prompt_tokens", 0),
            "output_tokens": u.get("completion_tokens", 0),
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0,
        }
        if ch.get("finish_reason") == "length":
            raise Truncated(f"{model} hit max_tokens", usage, model)
        if ch.get("finish_reason") in ("content_filter", "safety"):
            raise Refused(f"{model} refused", usage, model)
        m = ch["message"]
        # vLLM reasoning parsers occasionally return the whole answer in `reasoning` with `content: null`.
        text = m.get("content") or m.get("reasoning_content") or m.get("reasoning") or ""
        r = LLMResponse(text, [], "end_turn", d.get("model", model), usage, [{"type": "text", "text": text}])
        r.latency_ms = round((time.monotonic() - t) * 1000, 1)
        return r


def local_judge_adapter(transport=_http, sleep=time.sleep) -> GeminiAdapter:
    """Nemotron on the GB10 (OpenAI-compatible vLLM, no auth, thinking off) as the second judge (ADR-024)."""
    from atlas import config

    return GeminiAdapter(
        transport,
        key="",
        sleep=sleep,
        url=config.LOCAL_JUDGE_URL,
        extra={"chat_template_kwargs": {"enable_thinking": False}},
    )
