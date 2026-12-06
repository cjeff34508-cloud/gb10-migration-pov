"""Load the synthetic Halcyon world into GLPI (option B, ADR-029). Idempotent: existing records are skipped.

People (604 employees + 60 IT staff), 38 sites, 7 IT teams, 611 assets (laptops, scanners, label printers),
the ITIL category tree and the 2,000 generated tickets, with requester, site, category, priority and assigned team.
Uses GLPI's admin account (`glpi`, password in ~/.config/pov/glpi.env).

Usage: python scripts/glpi_seed.py [--tickets 2000]
"""

from __future__ import annotations

import argparse
import json
import time

from atlas.itsm.db import HALCYON
from atlas.itsm.glpi import ASSET_TYPES, PRIORITY_TO_GLPI, Glpi, secret

CHUNK = 100


def bulk(g: Glpi, itemtype: str, items: list[dict]) -> list[dict]:
    out = []
    for i in range(0, len(items), CHUNK):
        out += g.create(itemtype, items[i : i + CHUNK])
    bad = [r for r in out if not r.get("id")]
    if bad:
        raise RuntimeError(f"{itemtype}: {len(bad)} failed, e.g. {bad[0]}")
    return out


def by_name(g: Glpi, itemtype: str, key: str = "name") -> dict:
    return {x[key]: x["id"] for x in g.all(itemtype)}


def ensure(g: Glpi, itemtype: str, items: list[dict], key: str = "name") -> dict:
    have = by_name(g, itemtype, key)
    todo = [x for x in items if x[key] not in have]
    if todo:
        bulk(g, itemtype, todo)
    print(f"{itemtype}: {len(todo)} created, {len(have)} already there", flush=True)
    return by_name(g, itemtype, key)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickets", type=int, default=2000)
    a = ap.parse_args()
    t0 = time.monotonic()
    g = Glpi("glpi", secret("GLPI_ADMIN_PASSWORD"))
    world = json.loads((HALCYON / "itsm.json").read_text())
    people = world["users"] + world["it_staff"]
    tickets = [json.loads(x) for x in (HALCYON / "tickets.jsonl").read_text().splitlines()][: a.tickets]

    loc = ensure(
        g, "Location", [{"name": s, "comment": "Halcyon site (synthetic)"} for s in sorted({p["site"] for p in people})]
    )
    teams = sorted({p["team"] for p in world["it_staff"] if p.get("team")} | {t["assignment_group"] for t in tickets})
    grp = ensure(
        g, "Group", [{"name": t, "is_assign": 1, "is_requester": 0, "comment": "Halcyon IT team"} for t in teams]
    )

    have = by_name(g, "User")
    todo = []
    for p in people:
        if p["id"] in have:
            continue
        first, _, last = p["name"].partition(" ")
        todo.append(
            {
                "name": p["id"],
                "firstname": first,
                "realname": last,
                "phone": p["phone"],
                "registration_number": p["badge_id"],
                "locations_id": loc[p["site"]],
                "comment": f"{p['role']} (synthetic Halcyon employee)",
                "_useremails": [p["email"]],
                "is_active": 1,
            }
        )
    bulk(g, "User", todo)
    print(f"User: {len(todo)} created", flush=True)
    uid = by_name(g, "User")
    sup = [
        {"id": uid[p["id"]], "users_id_supervisor": uid[p["manager_id"]]} for p in people if p.get("manager_id") in uid
    ]
    for i in range(0, len(sup), CHUNK):
        g.call("PUT", "/User", json={"input": sup[i : i + CHUNK]})
    links = {(x["users_id"], x["groups_id"]) for x in g.all("Group_User")}
    gu = [
        {"users_id": uid[p["id"]], "groups_id": grp[p["team"]]}
        for p in world["it_staff"]
        if p.get("team") and (uid[p["id"]], grp[p["team"]]) not in links
    ]
    if gu:
        bulk(g, "Group_User", gu)
    print(f"Group_User: {len(gu)} created; supervisors set: {len(sup)}", flush=True)

    for kind, itemtype in ASSET_TYPES.items():
        have = by_name(g, itemtype)
        todo = [
            {
                "name": x["tag"],
                "comment": x["model"],
                "users_id": uid.get(x["assigned_to"], 0),
                "locations_id": loc[x["site"]],
                "serial": f"SN-{x['tag']}",
            }
            for x in world["assets"]
            if x["kind"] == kind and x["tag"] not in have
        ]
        if todo:
            bulk(g, itemtype, todo)
        print(f"{itemtype}: {len(todo)} created", flush=True)

    cats = ensure(g, "ITILCategory", [{"name": c} for c in sorted({t["category"] for t in tickets})])
    subs = {(x.get("itilcategories_id"), x["name"]): x["id"] for x in g.all("ITILCategory")}
    todo_sub = [
        {"name": s, "itilcategories_id": cats[c]}
        for c, s in sorted({(t["category"], t["subcategory"]) for t in tickets})
        if (cats[c], s) not in subs
    ]
    if todo_sub:
        bulk(g, "ITILCategory", todo_sub)
    subs = {(x.get("itilcategories_id"), x["name"]): x["id"] for x in g.all("ITILCategory")}
    print(f"ITILCategory: {len(todo_sub)} subcategories created", flush=True)

    have = {x.get("externalid") for x in g.all("Ticket")}
    todo = [
        {
            "name": t["subject"][:250],
            "content": t["body"],
            "date": t["created"].replace("T", " ") + ":00",
            "externalid": t["ticket_id"],
            "_users_id_requester": uid[t["requester_id"]],
            "_groups_id_assign": grp[t["assignment_group"]],
            "locations_id": loc[t["site"]],
            "itilcategories_id": subs[(cats[t["category"]], t["subcategory"])],
            "priority": PRIORITY_TO_GLPI[t["priority"]],
            "type": 1,
            "requesttypes_id": 1,
        }
        for t in tickets
        if t["ticket_id"] not in have
    ]
    bulk(g, "Ticket", todo)
    print(f"Ticket: {len(todo)} created; done in {round(time.monotonic() - t0)} s", flush=True)


if __name__ == "__main__":
    main()
