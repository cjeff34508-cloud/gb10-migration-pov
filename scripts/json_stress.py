"""Guided-JSON stress test against the GB10 model, bypassing the gateway's retry guard ($0).

Sends the first N W2 triage requests at batch concurrency and counts raw replies that are cut off or not a single
valid JSON object. Used to choose the server configuration (2026-12-05: whitespace loops and unenforced grammar
under load). Usage: python scripts/json_stress.py [--n 96] [--concurrency 32] [--rounds 2]
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from atlas import config
from atlas.eval import harness, runner
from atlas.gateway import schemacheck, vllm


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=96)
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--rounds", type=int, default=2)
    a = ap.parse_args()
    h = harness.Harness.__new__(harness.Harness)
    reqs, _ = harness.Harness.w2_requests(h, runner._items("w2", "test")[: a.n])
    url = config.load({"ATLAS_PROVIDER": "gb10"}).vllm_base_url + "/chat/completions"

    def call(q):
        b = json.dumps(vllm.build_body(q, config.GB10_MODEL)).encode()
        d = json.load(
            urllib.request.urlopen(urllib.request.Request(url, b, {"Content-Type": "application/json"}), timeout=900)
        )
        c = d["choices"][0]
        text = c["message"]["content"] or ""
        try:
            ok = c["finish_reason"] == "stop" and not schemacheck.errors(json.loads(text), q.schema)
        except json.JSONDecodeError:
            ok = False
        return ok, c["finish_reason"], d["usage"]["completion_tokens"]

    total = bad = 0
    for _ in range(a.rounds):
        with ThreadPoolExecutor(a.concurrency) as ex:
            res = list(ex.map(call, reqs))
        total += len(res)
        bad += sum(not r[0] for r in res)
        print(
            f"round: {sum(not r[0] for r in res)} bad of {len(res)} (cut off: {sum(r[1] != 'stop' for r in res)})",
            flush=True,
        )
    print(json.dumps({"requests": total, "bad": bad, "bad_rate": round(bad / total, 4)}))


if __name__ == "__main__":
    main()
