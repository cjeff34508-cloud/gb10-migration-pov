"""Replay the recorded first-live-run responses (tests/fixtures/live) through the adapter's parser and the gateway's
schema check. Free: no network. Proves the code handles the real API's response shapes, not only hand-written mocks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import anthropic
import pytest

from atlas.gateway import claude as cl
from atlas.gateway import schemacheck

ROOT = Path(__file__).resolve().parents[1]
FIX = sorted((ROOT / "tests" / "fixtures" / "live").glob("*.json"))
sys.path.insert(0, str(ROOT / "scripts"))


def raws(d: dict) -> list[dict]:
    if "raw" in d:
        return [d["raw"]]
    return d.get("raws") or list(d["items"].values())


@pytest.mark.parametrize("path", FIX, ids=lambda p: p.stem)
def test_recorded_response_parses_and_matches_its_schema(path):
    import live_first_calls as live

    text = path.read_text()
    assert "sk-ant" not in text and "x-api-key" not in text.lower()  # fixtures never hold credentials
    d = json.loads(text)
    for raw in raws(d):
        r = cl.normalise(anthropic.types.Message.model_validate(raw))
        assert r.model.startswith("claude-") and r.usage["output_tokens"] > 0
        if d["schema"] == "triage":
            assert schemacheck.errors(json.loads(r.text), live.triage_schema()) == []
        elif d["schema"] == "incident":
            assert len(json.loads(r.text)["timeline"]) >= 3
