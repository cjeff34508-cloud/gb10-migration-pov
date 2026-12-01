"""OpenAI-compatible chat client for data generation (Nemotron on the GB10, Gemini free tier).

Pilot findings baked in (docs/RESULTS/pilot-nemotron-2026-12-01.md):
- structured output via `response_format: json_schema` (prompt-only JSON was 8% valid),
- thinking off for generation (6x faster, same quality),
- whitespace runaway under constrained decoding is detected and retried with a tighter cap.
Secrets are read at call time from the environment or the secrets file and never logged.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

SECRETS_FILE = Path(os.environ.get("ATLAS_SECRETS_FILE", "/home/pov/.config/pov/secrets.env"))


class GenError(RuntimeError):
    pass


class Runaway(GenError):
    """Output hit the token cap or degenerated into whitespace."""


def secret(name: str) -> str:
    v = os.environ.get(name, "").strip()
    if v:
        return v
    try:
        for line in SECRETS_FILE.read_text().splitlines():
            if line.startswith(f"{name}="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


@dataclass(frozen=True)
class Backend:
    name: str  # author tag written into every record
    url: str  # full chat/completions URL
    model: str
    key_env: str | None = None  # secret name; None = no auth (local server bound to 127.0.0.1)
    concurrency: int = 4
    extra: dict = field(default_factory=dict)
    min_interval_s: float = 0.0  # crude rate limit per worker


def backends() -> dict[str, Backend]:
    return {
        "nemotron": Backend(
            name="nemotron-3.5-lightning",
            url=os.environ.get(
                "ATLAS_GEN_URL", "http://127.0.0.1:8711/v1/chat/completions"
            ),  # deploy/gen-model/start-nemotron.sh
            model="nemotron-3.5-lightning",
            concurrency=8,  # server --max-num-seqs
            extra={"chat_template_kwargs": {"enable_thinking": False}},
        ),
        "gemini": Backend(
            name="gemini-3.5-flash-lite",
            url="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            model="gemini-3.5-flash-lite",  # free tier; no thinking tokens (ADR-009)
            key_env="GEMINI_API_KEY",
            concurrency=2,
            min_interval_s=2.0,
        ),
    }


Transport = Callable[[str, bytes, dict, float], tuple[int, bytes]]


def _urllib_transport(url: str, body: bytes, headers: dict, timeout: float) -> tuple[int, bytes]:
    req = urllib.request.Request(url, body, headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def build_request(
    b: Backend, prompt: str, schema: dict | None, max_tokens: int, temperature: float
) -> tuple[bytes, dict]:
    body = {
        "model": b.model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [{"role": "user", "content": prompt}],
        **b.extra,
    }
    if schema is not None:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "out", "strict": True, "schema": schema},
        }
    headers = {"Content-Type": "application/json"}
    if b.key_env:
        key = secret(b.key_env)
        if not key:
            raise GenError(f"{b.key_env} is not set (env or {SECRETS_FILE})")
        headers["Authorization"] = f"Bearer {key}"
    return json.dumps(body).encode(), headers


def complete(
    b: Backend,
    prompt: str,
    schema: dict | None = None,
    max_tokens: int = 2600,
    temperature: float = 0.9,
    transport: Transport = _urllib_transport,
    retries: int = 5,
    timeout: float = 600.0,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[str, dict]:
    """Return (text, usage). Retries 429/5xx with backoff; raises Runaway on degenerate output."""
    body, headers = build_request(b, prompt, schema, max_tokens, temperature)
    delay = 2.0
    for attempt in range(retries + 1):
        status, raw = transport(b.url, body, headers, timeout)
        if status == 200:
            d = json.loads(raw)
            choice = d["choices"][0]
            msg = choice["message"]
            # Reasoning parsers occasionally return the whole answer in `reasoning` with `content: null`.
            text = msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning") or ""
            usage = d.get("usage", {}) or {}
            tail = text[-400:]
            if choice.get("finish_reason") == "length" or (len(tail) >= 200 and not tail.strip()):
                raise Runaway(
                    f"finish_reason={choice.get('finish_reason')}, completion_tokens={usage.get('completion_tokens')}"
                )
            return text, usage
        if status in (429, 500, 502, 503, 504) and attempt < retries:
            sleep(delay)
            delay = min(delay * 2, 60.0)
            continue
        snippet = raw[:200].decode("utf-8", "replace")
        raise GenError(f"HTTP {status}: {snippet}")
    raise GenError("retries exhausted")
