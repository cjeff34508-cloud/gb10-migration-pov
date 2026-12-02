"""Mock ITSM seed: users, assets, groups and incidents. Pure code, deterministic, no model.

All people are fictional: names come from common first/last-name lists, emails use the reserved
`.example` domain, phones use the fictional 555-01xx range, badge IDs are random.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from atlas import world as W

FIRST_EN = (
    "James",
    "Mary",
    "Robert",
    "Patricia",
    "John",
    "Jennifer",
    "Michael",
    "Linda",
    "David",
    "Elizabeth",
    "William",
    "Barbara",
    "Richard",
    "Susan",
    "Joseph",
    "Jessica",
    "Thomas",
    "Sarah",
    "Chris",
    "Karen",
    "Daniel",
    "Lisa",
    "Matthew",
    "Nancy",
    "Anthony",
    "Betty",
    "Mark",
    "Sandra",
    "Steven",
    "Ashley",
    "Andrew",
    "Kimberly",
    "Joshua",
    "Emily",
    "Kevin",
    "Donna",
    "Brian",
    "Michelle",
    "Tyrone",
    "Keisha",
    "Darnell",
    "Aaliyah",
    "Minh",
    "Priya",
    "Wei",
    "Aisha",
    "Omar",
    "Hana",
    "Raj",
    "Mei",
)
FIRST_ES = (
    "José",
    "María",
    "Juan",
    "Guadalupe",
    "Luis",
    "Rosa",
    "Carlos",
    "Ana",
    "Miguel",
    "Laura",
    "Jesús",
    "Verónica",
    "Francisco",
    "Alejandra",
    "Jorge",
    "Gabriela",
    "Pedro",
    "Fernanda",
    "Ricardo",
    "Daniela",
    "Alejandro",
    "Sofía",
    "Eduardo",
    "Valeria",
    "Arturo",
    "Claudia",
    "Raúl",
    "Paola",
    "Héctor",
    "Mariana",
)
LAST_EN = (
    "Smith",
    "Johnson",
    "Williams",
    "Brown",
    "Jones",
    "Miller",
    "Davis",
    "Wilson",
    "Anderson",
    "Thomas",
    "Taylor",
    "Moore",
    "Jackson",
    "Martin",
    "Lee",
    "Thompson",
    "White",
    "Harris",
    "Clark",
    "Lewis",
    "Robinson",
    "Walker",
    "Young",
    "Allen",
    "King",
    "Wright",
    "Scott",
    "Nguyen",
    "Patel",
    "Kim",
)
LAST_ES = (
    "García",
    "Martínez",
    "Hernández",
    "López",
    "González",
    "Rodríguez",
    "Pérez",
    "Sánchez",
    "Ramírez",
    "Torres",
    "Flores",
    "Rivera",
    "Gómez",
    "Díaz",
    "Reyes",
    "Cruz",
    "Morales",
    "Ortiz",
    "Gutiérrez",
    "Chávez",
)

GROUPS = (
    # (name, privileged, description)
    ("All-Employees", False, "every employee"),
    ("VPN-Users", False, "may use Halcyon VPN (office staff and IT)"),
    ("WMS-Users", False, "Stratus WMS operator access"),
    ("WMS-Supervisors", False, "WMS shift-lead functions (overrides, re-slotting)"),
    ("TMS-Dispatch", False, "RouteLine TMS dispatch"),
    ("ERP-Finance", False, "LedgerOne ERP finance modules"),
    ("WMS-Admins", True, "WMS configuration and label templates"),
    ("Domain-Admins", True, "Active Directory administration"),
    ("Badge-Admins", True, "AccessPoint badge administration"),
    ("ERP-Approvers", True, "ERP payment approval"),
    # Knowledge-base audiences (W6 ACL): restricted KB articles are visible only to these groups.
    ("IT-Staff", False, "IT department: sees KB articles with audience it-staff"),
    ("Security-Team", False, "Security analysts: see KB articles with audience security"),
)

# IT department (~60 people, charter §2.1), one entry per assignment group. Kept in a separate list from
# `users` so the ticket plan, which samples requesters from `users`, is unchanged.
IT_TEAMS = (
    ("Service Desk L1", "service desk analyst", 18),
    ("Desktop Support", "desktop support technician", 10),
    ("Network Ops", "network engineer", 8),
    ("Apps Support", "application analyst", 7),
    ("Identity Team", "identity engineer", 6),
    ("Security", "security analyst", 6),
    ("Warehouse Systems", "warehouse systems engineer", 5),
)


@dataclass(frozen=True)
class User:
    id: str
    name: str
    email: str
    phone: str
    badge_id: str
    site: str
    role: str
    language: str
    manager_id: str | None
    groups: tuple[str, ...]


@dataclass(frozen=True)
class Asset:
    tag: str
    kind: str  # laptop | desktop | scanner | label-printer
    model: str
    site: str
    assigned_to: str | None


def _email(first: str, last: str, taken: set[str]) -> str:
    base = "".join(c for c in f"{first}.{last}".lower() if c.isalnum() or c == ".")
    base = base.translate(str.maketrans("áéíóúñü", "aeiounu"))
    e, k = f"{base}@{W.COMPANY['email_domain']}", 2
    while e in taken:
        e, k = f"{base}{k}@{W.COMPANY['email_domain']}", k + 1
    taken.add(e)
    return e


def build(n_users: int = 600, seed: int = 4410) -> dict:
    rnd = random.Random(seed)
    total = sum(s.headcount for s in W.SITES)
    users: list[User] = []
    taken: set[str] = set()
    badges: set[str] = set()
    for site in W.SITES:
        k = max(4, round(n_users * site.headcount / total))
        office = site.kind in ("hq", "office")
        managers: list[str] = []
        for i in range(k):
            es = site.language == "es" or rnd.random() < 0.06  # some Spanish speakers at US sites too
            first = rnd.choice(FIRST_ES if es else FIRST_EN)
            last = rnd.choice(LAST_ES if es else LAST_EN)
            role = (
                "site manager"
                if i == 0 and not office
                else rnd.choice(W.ROLES["office"] if office else W.ROLES["warehouse"])
            )
            uid = f"U{len(users) + 1:05d}"
            badge = f"{rnd.randint(100000, 999999)}"
            while badge in badges:
                badge = f"{rnd.randint(100000, 999999)}"
            badges.add(badge)
            groups = ["All-Employees"]
            if office:
                groups += ["VPN-Users"] + rnd.sample(["TMS-Dispatch", "ERP-Finance"], 1)
            else:
                groups += ["WMS-Users"] + (["WMS-Supervisors"] if role in ("shift lead", "site manager") else [])
            if i == 1 and site.code == "DAL0":
                groups += ["Domain-Admins"]
            if i == 2 and site.code == "DAL0":
                groups += ["WMS-Admins", "Badge-Admins"]
            if i == 3 and site.code == "DAL0":
                groups += ["ERP-Approvers"]
            users.append(
                User(
                    uid,
                    f"{first} {last}",
                    _email(first, last, taken),
                    f"+1-555-01{rnd.randint(0, 99):02d}",
                    badge,
                    site.code,
                    role,
                    "es" if es else "en",
                    managers[0] if managers else None,
                    tuple(groups),
                )
            )
            if i == 0:
                managers.append(uid)
    assets: list[Asset] = []
    for u in users:
        if W.SITE_BY_CODE[u.site].kind in ("hq", "office") or u.role in ("site manager", "inventory control clerk"):
            assets.append(
                Asset(
                    f"LT-{len(assets) + 10001}",
                    "laptop",
                    rnd.choice(["Dell Latitude 7450", "Dell Latitude 5550"]),
                    u.site,
                    u.id,
                )
            )
    for site in W.WAREHOUSE_SITES:
        for _ in range(max(6, site.headcount // 12)):
            assets.append(Asset(f"RF-{len(assets) + 20001}", "scanner", "Zebra MC3300", site.code, None))
        for _ in range(max(2, site.headcount // 40)):
            assets.append(Asset(f"LP-{len(assets) + 30001}", "label-printer", "Zebra ZT411", site.code, None))
    incidents = []
    for inc in W.INCIDENTS:
        t = W.TEMPLATE_BY_KEY[inc.template]
        incidents.append(
            {
                "id": inc.id,
                "title": t.title,
                "service": t.service,
                "priority": t.priority,
                "start": inc.start,
                "sites": list(inc.sites),
                "status": "resolved",
            }
        )
    return {
        "users": [asdict(u) for u in users],
        "it_staff": it_staff(users),
        "assets": [asdict(a) for a in assets],
        "groups": [{"name": g, "privileged": p, "description": d} for g, p, d in GROUPS],
        "services": [asdict(s) for s in W.SERVICES],
        "incidents": incidents,
    }


def it_staff(users: list[User], seed: int = 4411) -> list[dict]:
    """IT department directory. Own RNG stream, so the employee list and everything derived from it stay identical."""
    rnd = random.Random(seed)
    taken = {u.email for u in users}
    badges = {u.badge_id for u in users}
    hq = next(s.code for s in W.SITES if s.kind == "hq")
    big_dcs = [s.code for s in sorted(W.WAREHOUSE_SITES, key=lambda s: -s.headcount)[:6]]
    out: list[dict] = []
    for team, role, n in IT_TEAMS:
        lead = None
        for i in range(n):
            es = rnd.random() < 0.1
            first = rnd.choice(FIRST_ES if es else FIRST_EN)
            last = rnd.choice(LAST_ES if es else LAST_EN)
            badge = f"{rnd.randint(100000, 999999)}"
            while badge in badges:
                badge = f"{rnd.randint(100000, 999999)}"
            badges.add(badge)
            uid = f"IT{len(out) + 1:04d}"
            groups = ["All-Employees", "VPN-Users", "IT-Staff"] + (["Security-Team"] if team == "Security" else [])
            onsite = team in ("Desktop Support", "Warehouse Systems") and i % 2 == 1
            out.append(
                {
                    "id": uid,
                    "name": f"{first} {last}",
                    "email": _email(first, last, taken),
                    "phone": f"+1-555-01{rnd.randint(0, 99):02d}",
                    "badge_id": badge,
                    "site": rnd.choice(big_dcs) if onsite else hq,
                    "role": f"{team} lead" if i == 0 else role,
                    "language": "es" if es else "en",
                    "manager_id": lead,
                    "groups": groups,
                    "team": team,
                }
            )
            lead = lead or uid
    return out
