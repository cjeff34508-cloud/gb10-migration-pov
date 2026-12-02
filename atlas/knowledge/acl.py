"""KB audience grants derived from the ITSM directory: group membership → which restricted audiences a user may read."""

from __future__ import annotations

import json
from pathlib import Path

from atlas.knowledge.docs import ROOT

ITSM = ROOT / "data" / "halcyon" / "itsm.json"
AUDIENCE_GROUP = {"it-staff": "IT-Staff", "security": "Security-Team"}


def grants(directory: dict) -> dict[str, set[str]]:
    """Every person (employees + IT staff) → audiences. Everyone gets `all`; restricted audiences need the group."""
    people = directory.get("users", []) + directory.get("it_staff", [])
    out = {}
    for p in people:
        g = set(p["groups"])
        out[p["id"]] = {"all"} | {aud for aud, grp in AUDIENCE_GROUP.items() if grp in g}
    return out


def load(path: Path = ITSM) -> dict[str, set[str]]:
    return grants(json.loads(path.read_text()))
