"""Steps 5.3-5.5 live drill (PM approved Phase 5, 2026-12-07; $0: Atlas in gb10 mode with LOCAL_ONLY, so nothing can
reach a paid API).

Needs: model up (:8710), Atlas up in gb10 + LOCAL_ONLY mode (:8700), pgvector, the observability stack.
  1. Steady chat load through the real app: 6 demo users, W1/W3 questions from the dev splits, 10-20 s think time.
  2. Under that load, the W6 drills (scripts/measure_w6.py): S20 freshness and S23 revocation (step 5.5).
  3. Crash: `docker kill pov-vllm`. Times: AtlasModelDown firing in Prometheus, then delivered to the alert sink.
  4. Recovery by the runbook (docs/RUNBOOK.md#model-down): stop-model.sh, start-model.sh, probe.py (7/7), first
     successful chat, alert resolved. S15 target: recovered in <= 10 min.
Writes docs/RESULTS/drill-<date>.json (timeline, per-minute chat outcomes, W6 results).

Usage: python scripts/drill_5_4.py [--steady 240]
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import threading
import time
import urllib.request
from collections import Counter
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = "http://127.0.0.1:8700"
PROM = "http://127.0.0.1:9090"
ALERTS = ROOT / "logs" / "alerts.jsonl"
T0 = time.time()
events: list[dict] = []
chats: list[dict] = []
stop = threading.Event()


def ev(name: str, **kw) -> None:
    e = {"t": round(time.time() - T0, 1), "event": name, **kw}
    events.append(e)
    print(json.dumps(e), flush=True)


def questions() -> list[str]:
    qs = []
    for f, key in (("w1-dev.jsonl", "question"), ("w3-dev.jsonl", "message")):
        for x in (ROOT / "data" / "eval" / f).read_text().splitlines():
            q = json.loads(x).get(key)
            if q:
                qs.append(q)
    return qs


def user(uid: str, qs: list[str], seed: int) -> None:
    rnd = random.Random(seed)
    jar = CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def post(path, body, timeout=180):
        req = urllib.request.Request(APP + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        return json.loads(op.open(req, timeout=timeout).read())

    post("/api/login", {"user_id": uid})
    time.sleep(rnd.uniform(0, 15))
    while not stop.is_set():
        t = time.time()
        try:
            r = post("/api/chat", {"text": rnd.choice(qs)})
            ok = not r.get("error")
            chats.append(
                {
                    "t": round(t - T0, 1),
                    "s": round(time.time() - t, 2),
                    "ok": ok,
                    "err": r.get("error"),
                    "w": r.get("workload"),
                }
            )
        except Exception as e:  # noqa: BLE001 - an outage is what we are measuring
            chats.append({"t": round(t - T0, 1), "s": round(time.time() - t, 2), "ok": False, "err": type(e).__name__})
            if "HTTPError" in type(e).__name__ and getattr(e, "code", 0) == 401:
                post("/api/login", {"user_id": uid})
        stop.wait(rnd.uniform(10, 20))


def prom_alert(name: str) -> str | None:
    d = json.loads(urllib.request.urlopen(f"{PROM}/api/v1/alerts", timeout=5).read())
    for a in d["data"]["alerts"]:
        if a["labels"]["alertname"] == name:
            return a["state"]
    return None


def sink_seen(name: str, status: str, after: float) -> bool:
    if not ALERTS.exists():
        return False
    for x in ALERTS.read_text().splitlines():
        r = json.loads(x)
        ts = time.mktime(time.strptime(r["received"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
        if r["alert"] == name and r["status"] == status and ts >= after:
            return True
    return False


def wait_for(pred, label, timeout=900, every=2):
    t = time.time()
    while time.time() - t < timeout:
        if pred():
            ev(label)
            return True
        time.sleep(every)
    ev(label + "_TIMEOUT")
    return False


def sh(cmd: str) -> int:
    return subprocess.run(cmd, shell=True, cwd=ROOT).returncode


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steady", type=int, default=240)
    ap.add_argument("--users", type=int, default=6)
    ap.add_argument("--skip-w6", action="store_true", help="crash/recovery only (the W6 drills already ran)")
    ap.add_argument("--tag", default="", help="suffix for the result files, e.g. -r2")
    a = ap.parse_args()
    demo = json.loads(urllib.request.urlopen(APP + "/api/demo-users", timeout=10).read())
    ids = [u["id"] for u in demo][: a.users]  # all six demo users (approvers chat too)
    qs = questions()
    ev("load_start", users=len(ids), questions=len(qs))
    threads = [threading.Thread(target=user, args=(u, qs, i), daemon=True) for i, u in enumerate(ids)]
    for t in threads:
        t.start()
    # step 5.5 under load
    w6_out = ROOT / "docs" / "RESULTS" / "w6-drills-under-load-2026-12-07.json"
    if not a.skip_w6:
        ev("w6_drills_start")
        rc = sh(f"{sys.executable} scripts/measure_w6.py --interval 30 --out {w6_out}")
        ev("w6_drills_done", rc=rc)
    remaining = a.steady - (time.time() - T0)
    if remaining > 0:
        time.sleep(remaining)
    # step 5.4 crash and recovery
    kill_at = time.time()
    ev("crash_docker_kill")
    sh("docker kill pov-vllm >/dev/null")
    wait_for(lambda: prom_alert("AtlasModelDown") == "firing", "alert_firing_in_prometheus")
    wait_for(lambda: sink_seen("AtlasModelDown", "firing", kill_at), "alert_delivered_to_sink")
    ev("runbook_restart_begin")
    sh("deploy/vllm/stop-model.sh >/dev/null 2>&1; deploy/vllm/start-model.sh")
    ev("model_container_started")
    wait_for(lambda: sh("curl -fs -o /dev/null http://127.0.0.1:8710/health") == 0, "model_healthy", every=5)
    probe = subprocess.run([sys.executable, "deploy/vllm/probe.py"], cwd=ROOT, capture_output=True, text=True).stdout
    passed = probe.strip().splitlines()[-1] if probe.strip() else "no output"
    if "7/7" not in passed:
        ev("probe_retry", first=passed)  # runbook step 5: one re-probe after a warm restart
        probe = subprocess.run(
            [sys.executable, "deploy/vllm/probe.py"], cwd=ROOT, capture_output=True, text=True
        ).stdout
        passed = probe.strip().splitlines()[-1]
    ev("probe", result=passed)
    run = json.loads(urllib.request.urlopen(APP + "/api/run", timeout=10).read())
    if run.get("halted"):  # runbook step 6 (added after the first drill, 2026-12-07)
        ev("app_guard_halted", why=run["halted"])
        sh("deploy/atlas/stop-atlas.sh >/dev/null; deploy/atlas/start-atlas.sh >/dev/null")
        ev("app_restarted")
    wait_for(
        lambda: any(c["ok"] and c["t"] > time.time() - T0 - 60 for c in chats[-20:]), "first_chat_ok_after_restart"
    )
    wait_for(lambda: sink_seen("AtlasModelDown", "resolved", kill_at), "alert_resolved_in_sink", timeout=600)
    stop.set()
    for t in threads:
        t.join(timeout=200)
    ev("load_stop")
    t_ = {e["event"]: e["t"] for e in events}
    kill = t_["crash_docker_kill"]
    per_min = Counter()
    for c in chats:
        per_min[(int(c["t"] // 60), "ok" if c["ok"] else "fail")] += 1
    out = {
        "timeline": events,
        "seconds_from_crash": {k: round(v - kill, 1) for k, v in t_.items() if v >= kill},
        "S15_recovered_min": round((t_.get("first_chat_ok_after_restart", 0) - kill) / 60, 2),
        "chats": {
            "total": len(chats),
            "ok": sum(c["ok"] for c in chats),
            "ok_before_crash": sum(c["ok"] for c in chats if c["t"] < kill),
            "failed_before_crash": sum(not c["ok"] for c in chats if c["t"] < kill),
        },
        "per_minute": {f"{m:02d} {k}": n for (m, k), n in sorted(per_min.items())},
        "w6": json.loads(w6_out.read_text()) if w6_out.exists() else None,
    }
    (ROOT / "docs" / "RESULTS" / f"drill-2026-12-07{a.tag}.json").write_text(json.dumps(out, indent=1))
    (ROOT / "docs" / "RESULTS" / f"drill-2026-12-07{a.tag}-chats.jsonl").write_text(
        "".join(json.dumps(c) + "\n" for c in chats)
    )
    print(json.dumps({k: out[k] for k in ("seconds_from_crash", "S15_recovered_min", "chats")}, indent=1))


if __name__ == "__main__":
    main()
