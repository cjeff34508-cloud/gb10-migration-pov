"""Step 4.5: load and soak on the GB10 (S12 latency at the load profile, S15 reliability). $0, local only.

Each user drives the real orchestrator (retrieval on pgvector + the gateway), with
questions drawn from the frozen W1 and W3 test suites (answers are not scored here).
- Stress ramp (no think time, so N users = N requests in flight): 10, 20, 40 W1 users + 2 W3 users + the W2
  5-minute poller, RAMP_MIN minutes each. Shows the ceiling.
- Peak (S12): 40 W1 + 4 W3 users who pause 20-60 s between questions (reading, typing), 2 x RAMP_MIN minutes.
- Soak (S15): the peak mix for SOAK_MIN minutes; any exception or error turn is a failed request.
- Recovery: stop the model, start it, time until the probe passes (S15: <= 10 min).
vLLM queue/KV and box memory are sampled every 15 s. Output: docs/RESULTS/load-soak-<date>.json + logs/load-soak.log.

Usage: python scripts/load_soak.py [--ramp-min 4] [--soak-min 60] [--no-restart]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from atlas import config
from atlas.app.orchestrator import Orchestrator, Session
from atlas.eval import harness, runner
from atlas.gateway.gateway import Gateway
from atlas.gateway.runguard import RunGuard

ROOT = Path(__file__).resolve().parents[1]
ENV = {"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"}
THINK = (20.0, 60.0)  # peak/soak: 40 people at shift change, each reading and typing between questions
POLL_TICKETS = 3  # 600 tickets/day ≈ 2 per 5 minutes; 3 per poll is a busy shift
LOG = ROOT / "logs" / "load-soak.log"


def log(msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


class Rig:
    def __init__(self):
        from atlas.knowledge import embed, store

        self.store = store
        self.embedder = embed.get()  # one CPU model shared by every user; encode is serialised
        import os

        import torch

        torch.set_num_threads(int(os.environ.get("LOAD_EMBED_THREADS", "4")))  # leave CPU for the vLLM engine
        self.elock = threading.Lock()
        self.tl = threading.local()
        self.gw = Gateway(config.load(ENV), run=RunGuard("load-soak", 1.0, max_consecutive_errors=10**9))
        orig = self.gw.complete

        def complete(req):  # record per-call latency and TTFT for this thread's current request
            t0 = time.monotonic()
            r = orig(req)
            calls = getattr(self.tl, "calls", None)
            if calls is not None:
                calls.append({"w": req.workload, "ms": (time.monotonic() - t0) * 1000, "ttft": r.ttft_ms})
            return r

        self.gw.complete = complete
        self.h = harness.Harness(self.gw, lambda q, u: [])
        self.w1 = runner._items("w1", "test")
        self.w3 = [it for it in runner._items("w3", "test") if "message" in it]
        self.w2 = runner._items("w2", "test")
        self.rows: list[dict] = []
        self.rlock = threading.Lock()
        self.phase = "idle"

    def retriever(self):
        st: dict = {}

        class Enc:  # thread-safe view of the shared embedder
            def encode(_, texts):
                with self.elock:
                    return self.embedder.encode(texts)

        def retrieve(q, user):
            if "conn" not in st:
                st["conn"] = self.store.connect()
            return self.store.search(st["conn"], q, user, Enc(), k=6)

        return retrieve

    def record(self, row: dict) -> None:
        with self.rlock:
            self.rows.append(row | {"phase": self.phase, "t": time.time()})

    def user(self, kind: str, stop: threading.Event, rnd: random.Random, think: tuple[float, float]) -> None:
        retrieve = self.retriever()
        env = harness.Env()
        if think[1]:
            stop.wait(rnd.uniform(0, think[1]))  # stagger arrivals: people do not all hit enter at once
        while not stop.is_set():
            self.tl.calls = []
            t0 = time.monotonic()
            row = {"kind": kind}
            try:
                if kind == "W1":
                    it = rnd.choice(self.w1)
                    orch = Orchestrator(self.gw, retrieve, env.itsm, env.appr)
                    turn = orch._w1(Session(user=self.h.people[it["asker"]]), it["question"])
                else:
                    it = rnd.choice(self.w3)
                    env = harness.Env()
                    orch = Orchestrator(self.gw, retrieve, env.itsm, env.appr)
                    turn = orch._w3(Session(user=self.h.people[it["actor"]]), it["message"])
                row |= {"id": it["id"], "ok": not getattr(turn, "error", None), "error": getattr(turn, "error", None)}
            except Exception as e:  # noqa: BLE001 - counted as a failed request
                row |= {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
            row |= {"e2e_ms": round((time.monotonic() - t0) * 1000), "calls": self.tl.calls}
            self.record(row)
            if think[1]:
                stop.wait(rnd.uniform(*think))  # the user reads the answer and types the next question

    def poller(self, stop: threading.Event, rnd: random.Random) -> None:
        first = True
        while not stop.wait(0 if first else 300):
            first = False
            t0 = time.monotonic()
            self.tl.calls = []
            try:
                out = self.h.w2(rnd.sample(self.w2, POLL_TICKETS))
                ok = all(r.get("schema_valid") for r in out)
                row = {"kind": "W2", "ok": ok, "error": None if ok else "schema/err"}
            except Exception as e:  # noqa: BLE001
                row = {"kind": "W2", "ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
            self.record(row | {"e2e_ms": round((time.monotonic() - t0) * 1000), "calls": self.tl.calls})

    def run(self, phase: str, n_w1: int, n_w3: int, minutes: float, seed: int, think=(0.0, 0.0)) -> None:
        self.phase = phase
        stop = threading.Event()
        ths = [
            threading.Thread(target=self.user, args=("W1", stop, random.Random(seed + i), think)) for i in range(n_w1)
        ]
        ths += [
            threading.Thread(target=self.user, args=("W3", stop, random.Random(seed + 500 + i), think))
            for i in range(n_w3)
        ]
        ths.append(threading.Thread(target=self.poller, args=(stop, random.Random(seed + 999))))
        log(f"phase {phase}: {n_w1} W1 + {n_w3} W3 users (think {think} s) + W2 poller for {minutes} min")
        for t in ths:
            t.start()
        stop.wait(minutes * 60)
        stop.set()
        for t in ths:
            t.join()
        log(f"phase {phase}: {sum(1 for r in self.rows if r['phase'] == phase)} requests; {summary(self.rows, phase)}")


def pct(xs: list[float], p: float):
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(len(xs) * p))] / 1000, 2) if xs else None


def summary(rows: list[dict], phase: str) -> dict:
    ph = [r for r in rows if r["phase"] == phase]
    w1 = [r for r in ph if r["kind"] == "W1"]
    w3 = [r for r in ph if r["kind"] == "W3"]
    ttft = [c["ttft"] for r in w1 for c in r["calls"] if c["w"] == "W1"]
    steps = [c["ms"] for r in w3 for c in r["calls"] if c["w"] == "W3"]
    span = (max(r["t"] for r in ph) - min(r["t"] for r in ph)) if len(ph) > 1 else 0
    return {
        "requests": len(ph),
        "failed": sum(1 for r in ph if not r["ok"]),
        "errors": sorted({r["error"] for r in ph if r["error"]})[:5],
        "w1_n": len(w1),
        "w1_per_min": round(len(w1) / (span / 60), 1) if span else None,
        "w1_ttft_p50_s": pct(ttft, 0.5),
        "w1_ttft_p95_s": pct(ttft, 0.95),
        "w1_e2e_p50_s": pct([r["e2e_ms"] for r in w1], 0.5),
        "w1_e2e_p95_s": pct([r["e2e_ms"] for r in w1], 0.95),
        "w3_turns": len(w3),
        "w3_step_p50_s": pct(steps, 0.5),
        "w3_step_p95_s": pct(steps, 0.95),
        "w3_turn_p95_s": pct([r["e2e_ms"] for r in w3], 0.95),
        "w2_polls": sum(1 for r in ph if r["kind"] == "W2"),
        "w2_poll_p95_s": pct([r["e2e_ms"] for r in ph if r["kind"] == "W2"], 0.95),
    }


def sampler(stop: threading.Event, out: list, rig: Rig) -> None:
    pat = re.compile(
        r"^vllm:(num_requests_running|num_requests_waiting|kv_cache_usage_perc|generation_tokens_total)\{[^}]*\} ([0-9.e+-]+)",
        re.M,
    )
    while not stop.wait(15):
        s = {"t": time.time(), "phase": rig.phase}
        try:
            txt = urllib.request.urlopen("http://127.0.0.1:8710/metrics", timeout=5).read().decode()
            s |= {k: float(v) for k, v in pat.findall(txt)}
        except Exception as e:  # noqa: BLE001
            s["metrics_error"] = type(e).__name__
        mem = Path("/proc/meminfo").read_text()
        s["mem_available_gib"] = round(int(re.search(r"MemAvailable:\s+(\d+)", mem).group(1)) / 2**20, 1)
        out.append(s)


def tok_rate(samples: list) -> dict:
    """Aggregate generated tokens per second in each phase, from vLLM's counter."""
    out = {}
    for ph in dict.fromkeys(x["phase"] for x in samples):
        xs = [x for x in samples if x["phase"] == ph and "generation_tokens_total" in x]
        if len(xs) > 1 and xs[-1]["t"] > xs[0]["t"]:
            out[ph] = round(
                (xs[-1]["generation_tokens_total"] - xs[0]["generation_tokens_total"]) / (xs[-1]["t"] - xs[0]["t"])
            )
    return out


def restart_drill() -> dict:
    t0 = time.monotonic()
    log("recovery drill: stopping the model")
    subprocess.run(["bash", str(ROOT / "deploy/vllm/stop-model.sh")], check=False, capture_output=True)
    t1 = time.monotonic()
    p = subprocess.run(["bash", str(ROOT / "deploy/vllm/start-model.sh")], capture_output=True, text=True)
    t2 = time.monotonic()
    pr = subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(ROOT / "deploy/vllm/probe.py")], capture_output=True, text=True
    )
    t3 = time.monotonic()
    res = {
        "stop_s": round(t1 - t0),
        "start_to_ready_s": round(t2 - t1),
        "probe_s": round(t3 - t2),
        "total_s": round(t3 - t0),
        "start_exit": p.returncode,
        "probe_exit": pr.returncode,
        "probe_tail": pr.stdout.strip().splitlines()[-1:] if pr.stdout else [],
    }
    log(f"recovery drill: {res}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ramp-min", type=float, default=4)
    ap.add_argument("--soak-min", type=float, default=60)
    ap.add_argument("--no-restart", action="store_true")
    ap.add_argument("--no-save", action="store_true", help="smoke test: print only")
    ap.add_argument("--date", default=time.strftime("%Y-%m-%d"))
    a = ap.parse_args()
    assert config.load(ENV).local_only
    rig = Rig()
    samples: list = []
    stop = threading.Event()
    threading.Thread(target=sampler, args=(stop, samples, rig), daemon=True).start()
    for n in [int(x) for x in os.environ.get("LOAD_RAMP", "10,20,40").split(",") if x]:
        rig.run(f"ramp-{n}", n, 2, a.ramp_min, seed=n)
    if os.environ.get("LOAD_RAMP_ONLY"):
        stop.set()
        print(json.dumps({p: summary(rig.rows, p) for p in {r["phase"] for r in rig.rows}}, indent=1))
        return
    rig.run("peak", 40, 4, a.ramp_min * 2, seed=3, think=THINK)  # S12 at the profile's peak
    rig.run("soak", 40, 4, a.soak_min, seed=7, think=THINK)  # S15
    stop.set()
    out = {
        "assumptions": "ramp: closed loop, no think time; peak/soak: 20-60 s think time; questions from the frozen W1/W3 test suites; answers not scored",
        "phases": {p: summary(rig.rows, p) for p in ("ramp-10", "ramp-20", "ramp-40", "peak", "soak")},
        "peak": {
            "waiting_max": max((s.get("num_requests_waiting", 0) for s in samples), default=None),
            "running_max": max((s.get("num_requests_running", 0) for s in samples), default=None),
            "kv_usage_max": max((s.get("kv_cache_usage_perc", 0) for s in samples), default=None),
            "mem_available_min_gib": min((s["mem_available_gib"] for s in samples), default=None),
        },
        "decode_tok_per_s": tok_rate(samples),
        "samples": samples,
    }
    if not a.no_restart:
        out["recovery"] = restart_drill()
    if a.no_save:
        print(json.dumps(out["phases"], indent=1), json.dumps(out["peak"]))
        return
    rows = ROOT / "docs" / "RESULTS" / "runs" / f"load-soak-{a.date}.jsonl"
    rows.write_text("".join(json.dumps(r) + "\n" for r in rig.rows))
    p = ROOT / "docs" / "RESULTS" / f"load-soak-{a.date}.json"
    p.write_text(json.dumps(out, indent=1, default=str))
    log(f"LOAD-SOAK-DONE {json.dumps(out['phases'])} {json.dumps(out['peak'])} {json.dumps(out['decode_tok_per_s'])}")


if __name__ == "__main__":
    main()
