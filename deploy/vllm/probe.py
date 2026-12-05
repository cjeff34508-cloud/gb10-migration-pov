#!/usr/bin/env python3
"""Model probe for step 4.1 (7 checks; stdlib only). A server answering /v1/models proves little: a broken parser
stack returns prose instead of tool_calls, or puts reasoning into `content`, silently. Each check targets one feature
the gateway maps (docs/PLAN.md §2.3).

  1 model id   2 plain answer, thinking off   3 reasoning split, thinking on   4 tool call (W3)
  5 parallel tool calls (W3)   6 guided JSON, schema-valid (W2/W4)   7 decode speed + memory budget

Usage: python3 deploy/vllm/probe.py [--url http://127.0.0.1:8710] [--mem-limit-gib 76]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request

MODEL = "qwen3.6-35b-a3b"
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_service_status",
            "description": "Current status of a Halcyon IT service",
            "parameters": {"type": "object", "properties": {"service": {"type": "string"}}, "required": ["service"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_person",
            "description": "Look up an employee by id",
            "parameters": {
                "type": "object",
                "properties": {"person_id": {"type": "string"}},
                "required": ["person_id"],
            },
        },
    },
]
SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["Network & Wi-Fi", "Endpoint", "Access & Identity"]},
        "priority": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
        "summary": {"type": "string"},
    },
    "required": ["category", "priority", "summary"],
    "additionalProperties": False,
}


def post(url: str, body: dict, timeout: float = 300) -> dict:
    req = urllib.request.Request(
        url + "/v1/chat/completions",
        json.dumps({"model": MODEL, **body}).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def no_think(body: dict) -> dict:
    return {**body, "chat_template_kwargs": {"enable_thinking": False}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8710")
    ap.add_argument("--mem-limit-gib", type=float, default=76.0)
    a = ap.parse_args()
    u = a.url
    results: list[tuple[str, bool, str]] = []

    def check(name, fn):
        try:
            ok, detail = fn()
        except Exception as e:  # noqa: BLE001 - a probe reports, it never crashes
            ok, detail = False, f"{type(e).__name__}: {e}"[:200]
        results.append((name, ok, detail))
        print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)

    def c1():
        with urllib.request.urlopen(u + "/v1/models", timeout=15) as r:
            ids = [m["id"] for m in json.loads(r.read())["data"]]
        return MODEL in ids, f"served {ids}"

    def c2():
        m = post(
            u,
            no_think(
                {"max_tokens": 64, "messages": [{"role": "user", "content": "Reply with exactly the word: ready"}]}
            ),
        )["choices"][0]["message"]
        c = (m.get("content") or "").strip()
        return bool(c) and "<think>" not in c, repr(c[:60])

    def c3():
        ch = post(
            u,
            {
                "max_tokens": 8192,
                "messages": [
                    {"role": "user", "content": "A ticket queue grows 20% then shrinks 25%. Net change? One line."}
                ],
            },
        )["choices"][0]
        m = ch["message"]
        r = m.get("reasoning") or m.get("reasoning_content") or ""
        c = (m.get("content") or "").strip()
        if ch.get("finish_reason") == "length":
            return False, f"ran out of tokens while thinking ({len(r)} chars); budget, not parser"
        return bool(r) and bool(c) and "<think>" not in c, f"{len(r)} chars reasoning | {c[:80]!r}"

    def c4():
        m = post(
            u,
            no_think(
                {
                    "max_tokens": 1024,
                    "tools": TOOLS,
                    "tool_choice": "auto",
                    "messages": [{"role": "user", "content": "Is the VPN service up right now? Use your tools."}],
                }
            ),
        )["choices"][0]["message"]
        tc = m.get("tool_calls") or []
        if not tc:
            return False, "no tool_calls (prose instead): " + (m.get("content") or "")[:120]
        args = json.loads(tc[0]["function"]["arguments"])
        return tc[0]["function"]["name"] == "get_service_status" and isinstance(
            args, dict
        ), f"{tc[0]['function']['name']} {args}"

    def c5():
        m = post(
            u,
            no_think(
                {
                    "max_tokens": 1024,
                    "tools": TOOLS,
                    "tool_choice": "auto",
                    "messages": [
                        {
                            "role": "user",
                            "content": "Check the status of both the VPN and Email services. Call every tool you need now, in parallel.",
                        }
                    ],
                }
            ),
        )["choices"][0]["message"]
        tc = m.get("tool_calls") or []
        args = [json.loads(t["function"]["arguments"]) for t in tc]
        return len(tc) >= 2 and all(isinstance(x, dict) for x in args), f"{len(tc)} calls: {args}"

    def c6():
        bad = 0
        for text in (
            "Warehouse scanner Wi-Fi keeps dropping at DAL0",
            "Laptop will not boot after update",
            "Locked out of my account after MFA change",
        ):
            c = post(
                u,
                no_think(
                    {
                        "max_tokens": 300,
                        "response_format": {
                            "type": "json_schema",
                            "json_schema": {"name": "triage", "strict": True, "schema": SCHEMA},
                        },
                        "messages": [{"role": "user", "content": f"Triage this IT ticket as JSON: {text}"}],
                    }
                ),
            )["choices"][0]["message"]["content"]
            d = json.loads(c)
            ok = (
                set(d) == set(SCHEMA["required"])
                and d["category"] in SCHEMA["properties"]["category"]["enum"]
                and d["priority"] in SCHEMA["properties"]["priority"]["enum"]
            )
            bad += not ok
        return bad == 0, f"{3 - bad}/3 schema-valid"

    def c7():
        body = {
            "model": MODEL,
            "max_tokens": 512,
            "min_tokens": 512,
            "stream": True,
            "stream_options": {"include_usage": True},
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [
                {"role": "user", "content": "Write a long, detailed guide to warehouse Wi-Fi troubleshooting."}
            ],
        }
        req = urllib.request.Request(
            u + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        t0, first, n = time.time(), None, 0
        with urllib.request.urlopen(req, timeout=300) as r:
            for line in r:
                line = line.decode().strip()
                if not line.startswith("data:") or line.endswith("[DONE]"):
                    continue
                d = json.loads(line[5:])
                if d.get("choices") and d["choices"][0]["delta"].get("content") and first is None:
                    first = time.time()
                if d.get("usage"):
                    n = d["usage"]["completion_tokens"]
        tps = n / (time.time() - first) if first and n else 0.0
        mem = {k: int(v.split()[0]) for k, v in (ln.split(":", 1) for ln in open("/proc/meminfo"))}
        used = (mem["MemTotal"] - mem["MemAvailable"]) / 2**20
        return tps > 0 and used <= a.mem_limit_gib, (
            f"{tps:.1f} tok/s decode, TTFT {first - t0:.2f}s; box memory in use {used:.1f} GiB (limit {a.mem_limit_gib:.0f})"
        )

    print(f"probe {u} ({MODEL})")
    for name, fn in (
        ("1 model id", c1),
        ("2 plain answer", c2),
        ("3 reasoning split", c3),
        ("4 tool call", c4),
        ("5 parallel tools", c5),
        ("6 guided JSON", c6),
        ("7 speed + memory", c7),
    ):
        check(name, fn)
    passed = sum(ok for _, ok, _ in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
