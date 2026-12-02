"""Phase 3.1 suites: disjoint test/dev, no Phase 2 live-seen tickets in test, exact W4 bundles, freeze enforcement."""

from __future__ import annotations

import hashlib
import json

from atlas.eval import suites
from atlas.itsm.db import ROOT


def rows(name):
    return suites._jsonl(suites.EVAL / name)


def test_w2_test_and_dev_are_disjoint_and_unseen():
    test, dev = rows("w2-test.jsonl"), rows("w2-dev.jsonl")
    t, d = {r["ticket_id"] for r in test}, {r["ticket_id"] for r in dev}
    assert len(test) == 300 and len(dev) == 100 and not t & d
    assert not t & suites.seen_in_phase2()  # nothing Claude saw during Phase 2 checks
    assert sum(r["priority"] == "P1" for r in test) >= 20 and sum(r["injection"] for r in test) >= 15
    assert all(r["author"] for r in test)


def test_w4_bundles_match_their_recorded_hashes():
    for r in rows("w4-test.jsonl"):
        assert hashlib.sha256((ROOT / r["bundle"]).read_bytes()).hexdigest() == r["bundle_sha256"]
    assert len(rows("w4-test.jsonl")) == 30


def test_manifest_lists_every_suite_and_frozen_suites_cannot_change(tmp_path, monkeypatch):
    assert suites.verify() == []
    monkeypatch.setattr(suites, "EVAL", tmp_path)
    monkeypatch.setattr(suites, "MANIFEST", tmp_path / "MANIFEST.json")
    (tmp_path / "a.jsonl").write_text('{"author": "x"}\n')
    suites.write_manifest(status="frozen")
    assert suites.verify() == []
    (tmp_path / "a.jsonl").write_text('{"author": "y"}\n')
    assert suites.verify() == ["a.jsonl changed after freezing"]


def test_manifest_hashes_are_current_for_draft_files():
    m = json.loads(suites.MANIFEST.read_text())
    for name, meta in m["files"].items():
        assert hashlib.sha256((suites.EVAL / name).read_bytes()).hexdigest() == meta["sha256"], name
