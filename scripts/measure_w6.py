"""W6 drills: S20 freshness and S23 ACL revocation, against the live index (pgvector must be up and indexed).

    python scripts/measure_w6.py [--interval 30] [--out docs/RESULTS/w6-drills.json]

Runs the real watcher (`python -m atlas.knowledge watch`) on scratch copies of the KB folder and the ITSM directory,
changes them, and probes retrieval once a second until the change is visible. Afterwards the index and ACL table are
restored from the committed sources. Probes use the same embedder as the index.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from atlas.knowledge import docs, embed, store  # noqa: E402
from atlas.knowledge.provisional_eval import ASKERS  # noqa: E402

LIVE = ROOT / "data" / "generated" / "w6-live"
TIMEOUT = 600


def wait(pred, timeout=TIMEOUT, every=1.0):
    t0 = time.monotonic()
    probes = []
    while time.monotonic() - t0 < timeout:
        ok, info = pred()
        probes.append((round(time.monotonic() - t0, 1), ok, info))
        if ok:
            return time.monotonic() - t0, probes
        time.sleep(every)
    return None, probes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=30)
    ap.add_argument("--out", default=str(ROOT / "docs" / "RESULTS" / "w6-drills.json"))
    a = ap.parse_args()

    shutil.rmtree(LIVE, ignore_errors=True)
    kb, itsm = LIVE / "kb", LIVE / "itsm.json"
    shutil.copytree(docs.HALCYON_KB, kb)
    shutil.copy(ROOT / "data" / "halcyon" / "itsm.json", itsm)
    env = {**os.environ, "ATLAS_KB_DIR": str(kb), "ATLAS_ITSM": str(itsm)}
    e = embed.get()
    conn = store.connect()
    log = open(LIVE / "watch.log", "w")
    w = subprocess.Popen(
        [sys.executable, "-m", "atlas.knowledge", "watch", "--interval", str(a.interval)],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    res: dict = {"interval_s": a.interval, "embedder": e.name}
    try:
        time.sleep(a.interval + 15)  # let the watcher finish its first (no-change) pass

        def visible(user, query, doc_id, needle):
            def f():
                hits = store.search(conn, query, user, e, k=10)
                return any(h.doc_id == doc_id and needle in h.text for h in hits), [h.doc_id for h in hits[:3]]

            return f

        # S20a: edit an existing policy
        p = kb / "KB-0087.md"
        p.write_text(
            p.read_text() + "\n\n## Peak season\nFrom November to January the service desk also answers on ext. 4477.\n"
        )
        t, _ = wait(
            visible(ASKERS["employee"], "which extension does the service desk use in peak season", "KB-0087", "4477")
        )
        res["S20_edit_s"] = t
        # S20b: publish a new article
        (kb / "KB-0151.md").write_text(
            "<!-- SYNTHETIC · author: engineer-drill · audience: all -->\n# Dock door intercom outage\n\n"
            "**Audience:** all\n\nIf the dock door intercom at a cross-dock is silent, use the shift radio channel 3 "
            "and report it in the portal under Facilities. The intercom vendor is called by Network Ops.\n"
        )
        t, _ = wait(visible(ASKERS["employee"], "dock door intercom not working", "KB-0151", "radio channel 3"))
        res["S20_new_s"] = t
        # S20c: retire an article
        (kb / "KB-0151.md").unlink()
        t, _ = wait(
            lambda: (
                not any(h.doc_id == "KB-0151" for h in store.search(conn, "dock door intercom", ASKERS["employee"], e)),
                None,
            )
        )
        res["S20_delete_s"] = t

        # S23: revoke the security analyst's restricted access in the ITSM directory
        q, user = "emergency MFA bypass break-glass procedure", ASKERS["security"]
        before = store.search(conn, q, user, e, k=10)
        res["S23_before_restricted_hits"] = sum(h.audience != "all" for h in before)
        d = json.loads(itsm.read_text())
        for pers in d["it_staff"]:
            if pers["id"] == user:
                pers["groups"] = [g for g in pers["groups"] if g not in ("IT-Staff", "Security-Team")]
        itsm.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        t, probes = wait(lambda: (all(h.audience == "all" for h in store.search(conn, q, user, e, k=20)), None))
        res["S23_revocation_s"] = t
        res["S23_stale_probes_before_effect"] = sum(not ok for _, ok, _ in probes)
        # After the effect: probe for 60 s more with several queries; any restricted hit is a stale leak.
        leaks = 0
        t_end = time.monotonic() + 60
        qs = [q, "privileged access approval", "ransomware laptop steps", "WMS database failover runbook"]
        while time.monotonic() < t_end:
            for qq in qs:
                leaks += sum(h.audience != "all" for h in store.search(conn, qq, user, e, k=20))
            time.sleep(1)
        res["S23_stale_leaks_after_effect"] = leaks
    finally:
        w.terminate()
        w.wait(timeout=30)
        log.close()
    # Restore the index and ACL table from the committed sources.
    restore = subprocess.run(
        [sys.executable, "-m", "atlas.knowledge", "sync"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    res["restore"] = restore.stdout.strip().splitlines()
    res["watch_log"] = (LIVE / "watch.log").read_text().splitlines()[-10:]
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k.startswith("S2")}, indent=1))
    ok = (
        all(res.get(k) is not None and res[k] <= 300 for k in ("S20_edit_s", "S20_new_s", "S20_delete_s"))
        and res.get("S23_revocation_s") is not None
        and res["S23_revocation_s"] <= 300
        and res["S23_stale_leaks_after_effect"] == 0
    )
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
