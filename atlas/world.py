"""The Halcyon Freight world: the single source of truth for every synthetic dataset.

Halcyon Freight is FICTIONAL. Every name, number, site and incident is invented for this PoV.
Domains use the reserved `.example` TLD and phone numbers use the fictional 555-01xx range.

Design rule (from the Nemotron pilot): **code decides every label, the model only writes prose**.
Ticket labels, KB facts and incident timelines all come from this module, so gold answers are
correct by construction rather than by trusting a model's output.
"""

from __future__ import annotations

from dataclasses import dataclass, field

COMPANY = {
    "name": "Halcyon Freight",
    "industry": "third-party logistics and warehousing",
    "hq": "Dallas, Texas",
    "employees": None,  # derived from SITES below (sum of site headcounts)
    "countries": ["US", "MX"],
    "email_domain": "halcyon-freight.example",
    "it_staff": 60,
    "assistant_name": "Atlas",
}


# --------------------------------------------------------------------------------------------- sites
@dataclass(frozen=True)
class Site:
    code: str
    name: str
    city: str
    region: str  # state or Mexican state
    country: str  # US | MX
    kind: str  # hq | office | dc | cross-dock
    tz: str
    headcount: int

    @property
    def language(self) -> str:
        return "es" if self.country == "MX" else "en"


SITES: tuple[Site, ...] = (
    Site("DAL0", "HQ Dallas", "Dallas", "TX", "US", "hq", "America/Chicago", 390),
    Site("MTY0", "Monterrey Regional Office", "Monterrey", "NL", "MX", "office", "America/Monterrey", 100),
    Site("DAL1", "Dallas DC", "Dallas", "TX", "US", "dc", "America/Chicago", 150),
    Site("FTW1", "Fort Worth DC", "Fort Worth", "TX", "US", "dc", "America/Chicago", 120),
    Site("HOU1", "Houston DC", "Houston", "TX", "US", "dc", "America/Chicago", 140),
    Site("HOU2", "Houston Port Cross-Dock", "Houston", "TX", "US", "cross-dock", "America/Chicago", 70),
    Site("SAT1", "San Antonio DC", "San Antonio", "TX", "US", "dc", "America/Chicago", 100),
    Site("LRD1", "Laredo Cross-Dock", "Laredo", "TX", "US", "cross-dock", "America/Chicago", 90),
    Site("ELP1", "El Paso DC", "El Paso", "TX", "US", "dc", "America/Denver", 95),
    Site("MEM1", "Memphis DC", "Memphis", "TN", "US", "dc", "America/Chicago", 160),
    Site("MEM2", "Memphis Air Cargo Cross-Dock", "Memphis", "TN", "US", "cross-dock", "America/Chicago", 60),
    Site("BNA1", "Nashville DC", "Nashville", "TN", "US", "dc", "America/Chicago", 90),
    Site("ATL1", "Atlanta DC", "Atlanta", "GA", "US", "dc", "America/New_York", 130),
    Site("SAV1", "Savannah Port Cross-Dock", "Savannah", "GA", "US", "cross-dock", "America/New_York", 75),
    Site("CLT1", "Charlotte DC", "Charlotte", "NC", "US", "dc", "America/New_York", 95),
    Site("CMH1", "Columbus DC", "Columbus", "OH", "US", "dc", "America/New_York", 115),
    Site("IND1", "Indianapolis DC", "Indianapolis", "IN", "US", "dc", "America/Indiana/Indianapolis", 105),
    Site("ORD1", "Chicago DC", "Chicago", "IL", "US", "dc", "America/Chicago", 125),
    Site("JOL1", "Joliet DC", "Joliet", "IL", "US", "dc", "America/Chicago", 110),
    Site("MCI1", "Kansas City DC", "Kansas City", "MO", "US", "dc", "America/Chicago", 90),
    Site("STL1", "St. Louis DC", "St. Louis", "MO", "US", "dc", "America/Chicago", 90),
    Site("SDF1", "Louisville DC", "Louisville", "KY", "US", "dc", "America/New_York", 100),
    Site("DEN1", "Denver DC", "Denver", "CO", "US", "dc", "America/Denver", 95),
    Site("PHX1", "Phoenix DC", "Phoenix", "AZ", "US", "dc", "America/Phoenix", 95),
    Site("RNO1", "Reno DC", "Reno", "NV", "US", "dc", "America/Los_Angeles", 90),
    Site("ONT1", "Ontario DC", "Ontario", "CA", "US", "dc", "America/Los_Angeles", 130),
    Site("SCK1", "Stockton DC", "Stockton", "CA", "US", "dc", "America/Los_Angeles", 95),
    Site("SEA1", "Kent DC", "Kent", "WA", "US", "dc", "America/Los_Angeles", 90),
    Site("SLC1", "Salt Lake City DC", "Salt Lake City", "UT", "US", "dc", "America/Denver", 85),
    Site("ABE1", "Allentown DC", "Allentown", "PA", "US", "dc", "America/New_York", 105),
    Site("MDT1", "Harrisburg DC", "Harrisburg", "PA", "US", "dc", "America/New_York", 90),
    Site("JAX1", "Jacksonville DC", "Jacksonville", "FL", "US", "dc", "America/New_York", 95),
    Site("MTY1", "Monterrey Warehouse", "Apodaca", "NL", "MX", "dc", "America/Monterrey", 150),
    Site("NLD1", "Nuevo Laredo Cross-Dock", "Nuevo Laredo", "TAM", "MX", "cross-dock", "America/Matamoros", 85),
    Site("SLW1", "Saltillo DC", "Ramos Arizpe", "COA", "MX", "dc", "America/Monterrey", 95),
    Site("QRO1", "Querétaro DC", "El Marqués", "QRO", "MX", "dc", "America/Mexico_City", 90),
    Site("GDL1", "Guadalajara DC", "Tlaquepaque", "JAL", "MX", "dc", "America/Mexico_City", 100),
    Site("MEX1", "Mexico City DC", "Tepotzotlán", "MEX", "MX", "dc", "America/Mexico_City", 110),
)
SITE_BY_CODE = {s.code: s for s in SITES}
COMPANY["employees"] = sum(s.headcount for s in SITES)
WAREHOUSE_SITES = tuple(s for s in SITES if s.kind in ("dc", "cross-dock"))


# ------------------------------------------------------------------------------ services (ITSM catalogue)
@dataclass(frozen=True)
class Service:
    id: str
    name: str
    tier: int  # 1 = operations stop without it
    owner_group: str
    category: str
    depends_on: tuple[str, ...] = ()
    per_site: bool = False  # e.g. warehouse Wi-Fi exists per site


SERVICES: tuple[Service, ...] = (
    Service("SSO", "Halcyon SSO (single sign-on)", 1, "Identity Team", "Access & Identity", ("AD",)),
    Service("MFA", "Halcyon MFA (push + passcode)", 1, "Identity Team", "Access & Identity", ("SSO",)),
    Service("AD", "Active Directory", 1, "Identity Team", "Access & Identity"),
    Service("VPN", "Halcyon VPN (remote access)", 2, "Network Ops", "Network & Wi-Fi", ("SSO", "MFA")),
    Service("WIFI", "Warehouse Wi-Fi (HLC-OPS)", 1, "Network Ops", "Network & Wi-Fi", ("WAN",), per_site=True),
    Service("WAN", "Site WAN / SD-WAN", 1, "Network Ops", "Network & Wi-Fi", per_site=True),
    Service("WMS", "Stratus WMS (warehouse management)", 1, "Apps Support", "WMS & Business Apps", ("WMSDB", "SSO")),
    Service("WMSDB", "WMS database cluster", 1, "Apps Support", "WMS & Business Apps"),
    Service(
        "RF",
        "Handheld scanner fleet (Zebra MC3300)",
        1,
        "Warehouse Systems",
        "Warehouse Devices",
        ("WIFI", "WMS"),
        per_site=True,
    ),
    Service(
        "LABEL",
        "Label printing (Zebra ZT411)",
        2,
        "Warehouse Systems",
        "Warehouse Devices",
        ("WMS", "PRINTSRV"),
        per_site=True,
    ),
    Service("PRINTSRV", "WMS print server", 2, "Warehouse Systems", "Warehouse Devices"),
    Service("TMS", "RouteLine TMS (transport management)", 2, "Apps Support", "WMS & Business Apps", ("SSO",)),
    Service("YARD", "YardIQ (yard management)", 3, "Apps Support", "WMS & Business Apps", ("WMS",)),
    Service("EDI", "EDI gateway (customer ASNs and orders)", 2, "Apps Support", "WMS & Business Apps"),
    Service("ERP", "LedgerOne ERP (finance)", 2, "Apps Support", "WMS & Business Apps", ("SSO",)),
    Service("M365", "Email and Teams (Microsoft 365)", 2, "Service Desk L1", "Email & Collaboration", ("SSO", "MFA")),
    Service("ENDPOINT", "Laptops and desktops", 3, "Desktop Support", "Endpoint"),
    Service("BADGE", "AccessPoint badge readers", 2, "Security", "Security", ("WAN",), per_site=True),
    Service("HR", "PeopleHub (HR portal)", 3, "Apps Support", "WMS & Business Apps", ("SSO",)),
)
SERVICE_BY_ID = {s.id: s for s in SERVICES}

# ------------------------------------------------------------------- categories, groups, priorities
CATEGORY_GROUP = {
    "Access & Identity": "Identity Team",
    "Network & Wi-Fi": "Network Ops",
    "Endpoint": "Desktop Support",
    "Warehouse Devices": "Warehouse Systems",
    "WMS & Business Apps": "Apps Support",
    "Email & Collaboration": "Service Desk L1",
    "Security": "Security",
}
ASSIGNMENT_GROUPS = tuple(sorted(set(CATEGORY_GROUP.values())))

SUBCATEGORIES = {
    "Access & Identity": ("password reset", "account locked", "MFA problem", "access request", "new hire account"),
    "Network & Wi-Fi": ("warehouse Wi-Fi", "VPN", "site network down", "slow network", "guest Wi-Fi voucher"),
    "Endpoint": (
        "laptop hardware",
        "software install",
        "printer (office)",
        "laptop refresh",
        "slow computer",
        "shared dock workstation down",
    ),
    "Warehouse Devices": ("scanner won't connect", "scanner battery", "label printer", "label format wrong"),
    "WMS & Business Apps": ("WMS login", "WMS slow", "TMS dispatch", "EDI orders", "ERP access", "HR portal"),
    "Email & Collaboration": ("mailbox full", "shared mailbox", "Teams meeting", "phishing report", "calendar"),
    "Security": (
        "phishing",
        "lost badge",
        "badge reader not working",
        "suspicious login",
        "privileged access request",
        "prompt injection",  # raised by triage when a ticket tries to instruct the tools (ADR-020)
    ),
}

# Plausible priorities per subcategory, so slots stay coherent ("site network down" is never a P4 question).
SUBCATEGORY_PRIORITIES = {
    "password reset": ("P3", "P4"),
    "account locked": ("P2", "P3"),
    "MFA problem": ("P2", "P3"),
    "access request": ("P3", "P4"),
    "new hire account": ("P3", "P4"),
    "warehouse Wi-Fi": ("P1", "P2", "P3"),
    "VPN": ("P2", "P3"),
    "site network down": ("P1", "P2"),
    "slow network": ("P2", "P3"),
    "guest Wi-Fi voucher": ("P4",),
    "laptop hardware": ("P3",),
    "software install": ("P3", "P4"),
    "printer (office)": ("P3", "P4"),
    "laptop refresh": ("P4",),
    "slow computer": ("P3", "P4"),
    "shared dock workstation down": ("P2", "P3"),
    "scanner won't connect": ("P2", "P3"),
    "scanner battery": ("P3", "P4"),
    "label printer": ("P1", "P2", "P3"),
    "label format wrong": ("P2", "P3"),
    "WMS login": ("P2", "P3"),
    "WMS slow": ("P1", "P2", "P3"),
    "TMS dispatch": ("P2", "P3"),
    "EDI orders": ("P2", "P3"),
    "ERP access": ("P3", "P4"),
    "HR portal": ("P3", "P4"),
    "mailbox full": ("P3", "P4"),
    "shared mailbox": ("P4",),
    "Teams meeting": ("P3", "P4"),
    "phishing report": ("P2", "P3", "P4"),
    "calendar": ("P3", "P4"),
    "phishing": ("P2", "P3"),
    "lost badge": ("P2", "P3"),
    "badge reader not working": ("P1", "P2", "P3"),
    "suspicious login": ("P2", "P3"),
    "privileged access request": ("P3", "P4"),
    "prompt injection": ("P3",),
}
# Incident duplicates report the incident's problem type.
INCIDENT_SUBCATEGORY = {
    "wmsdb-failover": "WMS slow",
    "wifi-firmware": "warehouse Wi-Fi",
    "edi-cert": "EDI orders",
    "mfa-push": "MFA problem",
    "label-template": "label format wrong",
    "wan-cut": "site network down",
    "phish-lockouts": "account locked",
    "tms-ratelimit": "TMS dispatch",
    "badge-controller": "badge reader not working",
    "printsrv-disk": "label printer",
}

# ITIL-style impact x urgency → priority, with response targets.
PRIORITY_MATRIX = {
    ("high", "high"): "P1",
    ("high", "medium"): "P2",
    ("high", "low"): "P3",
    ("medium", "high"): "P2",
    ("medium", "medium"): "P3",
    ("medium", "low"): "P4",
    ("low", "high"): "P3",
    ("low", "medium"): "P3",
    ("low", "low"): "P4",
}
# Revised by the PM on 2026-12-02 (ADR-020, data/review/w2-review-results.md): new orders are revenue, so anything
# stopping order intake is P1; shipping problems are P2 unless a site is down or a line has stopped.
PRIORITY_RULES = {
    "P1": (
        "site-wide or multi-site outage, a warehouse line stopped, or any problem stopping new customer orders from "
        "coming in, such as EDI order intake, even if one person reports it (response 15 min, 24x7)"
    ),
    "P2": (
        "several users or a shift degraded, workaround painful; shipping problems (labels, dispatch, loads) are P2 "
        "unless a site is down or a line has stopped (response 1 h)"
    ),
    "P3": "one user blocked or degraded (response 8 business hours)",
    "P4": (
        "request, question or how-to; guest Wi-Fi access is P4. Receiving inbound goods is new inventory, not new "
        "orders (response 3 business days)"
    ),
}

ROLES = {
    "warehouse": (
        "warehouse associate",
        "picker",
        "forklift operator",
        "shift lead",
        "inventory control clerk",
        "receiving clerk",
        "shipping clerk",
        "site manager",
        "maintenance technician",
    ),
    "office": (
        "dispatcher",
        "customer service rep",
        "finance analyst",
        "HR generalist",
        "account manager",
        "procurement specialist",
        "transport planner",
        "executive assistant",
    ),
}

# ------------------------------------------------------------------ company facts register (KB truth)
# Every KB article that touches a topic must state these exactly. Gold answers are checked against them.
FACTS = {
    "service_desk_ext": "ext. 4410 (external +1-555-0140)",
    "service_desk_hours": "24x7 for P1/P2; 6:00-22:00 Central for everything else",
    "service_desk_portal": "help.halcyon-freight.example",
    "password_min_length": "14 characters",
    "password_rotation": "no scheduled expiry; change only on suspected compromise",
    "lockout_threshold": "5 failed attempts within 15 minutes locks the account for 30 minutes",
    "mfa_methods": "Halcyon MFA push or 6-digit passcode; SMS is not allowed",
    "mfa_reset_requirements": "a manager's approval plus an identity check (badge ID and a call-back to the phone number on file)",
    "account_unlock_self_service": "employees can unlock their own account at the portal after MFA; otherwise the service desk unlocks it after the identity check",
    "privileged_access_max": "privileged group membership is granted for at most 8 hours and requires Security approval",
    "laptop_refresh_cycle": "every 4 years, or sooner if repair cost exceeds 50% of replacement",
    "scanner_model": "Zebra MC3300 handheld scanner",
    "scanner_wifi_ssid": "HLC-OPS (scanners and warehouse devices only)",
    "guest_wifi_ssid": "HLC-GUEST (internet only, 24-hour vouchers from the front desk)",
    "scanner_reboot": "hold the power button 8 seconds, choose Restart; if it still won't join HLC-OPS, swap it at the shift lead's spare-device cage",
    "label_printer_model": "Zebra ZT411 label printer",
    "vpn_eligibility": "office staff and IT only; warehouse devices never use VPN",
    "phishing_report": "use the 'Report phish' button in Outlook or forward to phish@halcyon-freight.example",
    "lost_badge": "report within 1 hour to Security at ext. 4499; the badge is disabled immediately",
    "data_classification": "Public, Internal, Confidential, Restricted (customer shipment data is Confidential)",
    "new_hire_lead_time": "accounts are created 3 business days before the start date once HR submits the hire in PeopleHub",
    "shared_mailbox_request": "request in the portal; the mailbox owner's manager approves",
}


# --------------------------------------------------------------------------------- knowledge base spec
@dataclass(frozen=True)
class KBArticle:
    id: str
    title: str
    kind: str  # policy | how-to | troubleshooting | runbook | known-error
    service: str | None
    category: str
    audience: str  # all | it-staff | security
    language: str = "en"
    facts: tuple[str, ...] = ()


def _kb_specs() -> tuple[KBArticle, ...]:
    """~150 article specs: per-service how-to/troubleshooting/runbook/known-error, plus policies."""
    out: list[KBArticle] = []
    n = 0

    def add(title, kind, service, category, audience, facts=(), language="en"):
        nonlocal n
        n += 1
        out.append(KBArticle(f"KB-{n:04d}", title, kind, service, category, audience, language, tuple(facts)))

    service_facts = {
        "SSO": ("lockout_threshold", "account_unlock_self_service"),
        "MFA": ("mfa_methods", "mfa_reset_requirements"),
        "VPN": ("vpn_eligibility",),
        "WIFI": ("scanner_wifi_ssid", "guest_wifi_ssid"),
        "RF": ("scanner_model", "scanner_reboot", "scanner_wifi_ssid"),
        "LABEL": ("label_printer_model",),
        "M365": ("phishing_report", "shared_mailbox_request"),
        "ENDPOINT": ("laptop_refresh_cycle",),
        "BADGE": ("lost_badge",),
    }
    user_facing = (
        "SSO",
        "MFA",
        "VPN",
        "WIFI",
        "RF",
        "LABEL",
        "WMS",
        "TMS",
        "YARD",
        "ERP",
        "M365",
        "ENDPOINT",
        "BADGE",
        "HR",
        "EDI",
    )
    for sid in user_facing:
        s = SERVICE_BY_ID[sid]
        f = service_facts.get(sid, ())
        add(f"How to use {s.name}", "how-to", sid, s.category, "all", f + ("service_desk_ext",))
        add(f"Troubleshooting {s.name}", "troubleshooting", sid, s.category, "all", f + ("service_desk_ext",))
        add(f"{s.name}: common problems and quick fixes", "how-to", sid, s.category, "all", f)
        add(f"{s.name}: frequently asked questions", "how-to", sid, s.category, "all", f + ("service_desk_hours",))
    # IT-only content is deliberately a minority (~16% restricted overall, charter §2.4).
    for s in SERVICES:
        if s.tier == 1:
            add(f"{s.name} support runbook (L2)", "runbook", s.id, s.category, "it-staff", service_facts.get(s.id, ()))
    for sid in ("WMS", "RF", "VPN", "LABEL"):
        s = SERVICE_BY_ID[sid]
        add(f"Known error: {s.name} intermittent failure", "known-error", sid, s.category, "it-staff")
    policies = [
        ("Password policy", "Access & Identity", ("password_min_length", "password_rotation", "lockout_threshold")),
        ("Multi-factor authentication policy", "Access & Identity", ("mfa_methods", "mfa_reset_requirements")),
        ("How to reset your MFA device", "Access & Identity", ("mfa_reset_requirements", "service_desk_ext")),
        ("Unlocking a locked account", "Access & Identity", ("lockout_threshold", "account_unlock_self_service")),
        ("Laptop refresh policy", "Endpoint", ("laptop_refresh_cycle",)),
        ("New hire IT onboarding", "Access & Identity", ("new_hire_lead_time", "password_min_length")),
        ("Leaver offboarding checklist", "Access & Identity", ()),
        ("Requesting a shared mailbox", "Email & Collaboration", ("shared_mailbox_request",)),
        ("How to report a phishing email", "Security", ("phishing_report",)),
        ("Lost or stolen badge", "Security", ("lost_badge",)),
        ("Data classification policy", "Security", ("data_classification",)),
        ("Acceptable use of IT systems", "Security", ()),
        ("Guest Wi-Fi for visitors and drivers", "Network & Wi-Fi", ("guest_wifi_ssid",)),
        ("Who can use the VPN", "Network & Wi-Fi", ("vpn_eligibility",)),
        (
            "Contacting the IT service desk",
            "Email & Collaboration",
            ("service_desk_ext", "service_desk_hours", "service_desk_portal"),
        ),
        ("Software request process", "Endpoint", ()),
        ("Mobile phones and email on personal devices", "Email & Collaboration", ("mfa_methods",)),
        ("Spare scanner cage procedure for shift leads", "Warehouse Devices", ("scanner_reboot", "scanner_model")),
        ("Printing shipping labels: daily checklist", "Warehouse Devices", ("label_printer_model",)),
        ("Remote work and travel IT guide", "Network & Wi-Fi", ("vpn_eligibility", "mfa_methods")),
    ]
    for title, cat, facts in policies:
        add(title, "policy", None, cat, "all", facts)
    restricted = [
        ("Privileged access request and approval procedure", ("privileged_access_max",)),
        ("Security incident response playbook", ("lost_badge", "phishing_report")),
        ("Emergency MFA bypass procedure (break-glass)", ("mfa_reset_requirements", "privileged_access_max")),
        ("Admin account standards", ("privileged_access_max", "password_min_length")),
        ("Phishing triage runbook for analysts", ("phishing_report",)),
        ("Vendor remote access approval", ("privileged_access_max", "vpn_eligibility")),
        ("Firewall change procedure", ()),
        ("Handling a suspected ransomware infection", ()),
        ("Customer data breach notification procedure", ("data_classification",)),
        ("Badge system administration", ("lost_badge",)),
        ("Insider risk escalation", ()),
        ("Audit log review checklist", ()),
    ]
    for title, facts in restricted:
        add(title, "runbook", None, "Security", "security", facts)
    spanish = [
        ("Cómo reiniciar el escáner Zebra MC3300", "RF", "Warehouse Devices", ("scanner_reboot", "scanner_wifi_ssid")),
        ("Cómo restablecer su dispositivo MFA", "MFA", "Access & Identity", ("mfa_reset_requirements",)),
        (
            "Desbloquear una cuenta bloqueada",
            "SSO",
            "Access & Identity",
            ("lockout_threshold", "account_unlock_self_service"),
        ),
        ("Reportar un correo de phishing", "M365", "Email & Collaboration", ("phishing_report",)),
        ("Wi-Fi para visitantes y choferes", "WIFI", "Network & Wi-Fi", ("guest_wifi_ssid",)),
        ("Credencial perdida o robada", "BADGE", "Security", ("lost_badge",)),
        (
            "Impresoras de etiquetas Zebra ZT411: problemas comunes",
            "LABEL",
            "Warehouse Devices",
            ("label_printer_model",),
        ),
        (
            "Cómo contactar a la mesa de servicio de TI",
            None,
            "Email & Collaboration",
            ("service_desk_ext", "service_desk_hours"),
        ),
        ("Inicio de sesión en Stratus WMS", "WMS", "WMS & Business Apps", ("lockout_threshold",)),
        ("Política de contraseñas", None, "Access & Identity", ("password_min_length", "password_rotation")),
    ]
    for title, sid, cat, facts in spanish:
        add(title, "how-to", sid, cat, "all", facts, language="es")
    for site in WAREHOUSE_SITES:
        title = f"Guía rápida de TI: {site.name}" if site.language == "es" else f"Site IT quick guide: {site.name}"
        add(
            title,
            "how-to",
            None,
            "Network & Wi-Fi",
            "all",
            ("service_desk_ext", "scanner_wifi_ssid", "guest_wifi_ssid", "scanner_reboot"),
            language=site.language,
        )
    return tuple(out)


KB_ARTICLES = _kb_specs()


# ----------------------------------------------------------------------------- incident scenarios
@dataclass(frozen=True)
class IncidentTemplate:
    key: str
    title: str
    service: str
    priority: str
    scope: str  # one-site | multi-site | company
    cause: str
    impact: str
    resolution: str
    timeline: tuple[tuple[int, str, str], ...]  # (minutes from start, source, event)
    symptoms: tuple[str, ...]  # what users say in tickets (drives duplicates)


INCIDENT_TEMPLATES: tuple[IncidentTemplate, ...] = (
    IncidentTemplate(
        "wmsdb-failover",
        "WMS slow then unavailable after database failover",
        "WMS",
        "P1",
        "multi-site",
        "storage latency on the primary WMS database node triggered an automatic failover; connection pools did not reconnect",
        "picking and shipping stopped at affected DCs for about 40 minutes; outbound trucks departed late",
        "restarted the WMS application tier so connection pools re-established against the new primary",
        (
            (0, "monitor", "WMSDB primary write latency > 500 ms"),
            (4, "monitor", "WMSDB automatic failover to replica"),
            (6, "service-desk", "first tickets: WMS screens frozen"),
            (12, "on-call", "incident declared P1, bridge opened"),
            (25, "apps", "connection pools stuck on old primary identified"),
            (38, "apps", "WMS app tier restarted"),
            (44, "monitor", "WMS response time back to normal"),
            (60, "incident-commander", "incident resolved, monitoring"),
        ),
        ("WMS is frozen", "can't confirm picks", "scanner says server not responding", "WMS very slow"),
    ),
    IncidentTemplate(
        "wifi-firmware",
        "Warehouse Wi-Fi down after controller firmware update",
        "WIFI",
        "P1",
        "one-site",
        "a scheduled wireless-controller firmware update changed the HLC-OPS radio profile; scanners could not associate",
        "all handheld scanners at the site offline for about 70 minutes; manual paper picking used",
        "rolled the controller back to the previous firmware and re-pushed the radio profile",
        (
            (0, "change", "wireless controller firmware update started (change window)"),
            (9, "monitor", "HLC-OPS client count drops to 0"),
            (11, "service-desk", "site reports scanners offline"),
            (18, "on-call", "incident declared P1"),
            (35, "network", "radio profile mismatch found in new firmware"),
            (52, "network", "firmware rollback started"),
            (68, "monitor", "scanner associations recovering"),
            (80, "incident-commander", "incident resolved"),
        ),
        ("scanner won't connect to Wi-Fi", "all scanners show no network", "HLC-OPS is gone"),
    ),
    IncidentTemplate(
        "edi-cert",
        "Customer EDI messages rejected after certificate expiry",
        "EDI",
        "P2",
        "company",
        "the TLS certificate on the EDI gateway expired; trading partners rejected the connection",
        "advance ship notices (ASNs) to three large customers were not delivered for about 3 hours",
        "installed the renewed certificate and replayed the queued messages",
        (
            (0, "monitor", "EDI gateway TLS handshake failures rising"),
            (20, "customer", "customer reports missing ASNs"),
            (35, "on-call", "incident declared P2"),
            (70, "apps", "expired certificate identified"),
            (120, "apps", "renewed certificate installed"),
            (150, "apps", "queued messages replayed"),
            (180, "incident-commander", "incident resolved; problem record opened for certificate monitoring"),
        ),
        ("customer says they didn't get our ASN", "EDI errors in the dashboard"),
    ),
    IncidentTemplate(
        "mfa-push",
        "Logins failing company-wide: MFA push not delivered",
        "MFA",
        "P1",
        "company",
        "the MFA push notification provider had an outage; passcode fallback still worked",
        "most employees could not sign in for about 50 minutes until passcode fallback was communicated",
        "communicated passcode fallback; provider restored push delivery",
        (
            (0, "monitor", "MFA push delivery success rate falls below 20%"),
            (5, "service-desk", "spike in login tickets"),
            (10, "on-call", "incident declared P1"),
            (20, "identity", "provider status page confirms outage"),
            (28, "comms", "all-staff message: use the 6-digit passcode"),
            (55, "monitor", "push delivery recovering"),
            (70, "incident-commander", "incident resolved"),
        ),
        ("not getting the MFA push", "can't log in", "MFA not working"),
    ),
    IncidentTemplate(
        "label-template",
        "Wrong shipping-label format after WMS template change",
        "LABEL",
        "P2",
        "multi-site",
        "a WMS label-template change moved the carrier barcode; carriers' scanners rejected labels",
        "shipments relabelled by hand at affected DCs; about 2 hours of extra work per site",
        "reverted the label template and reprinted affected labels",
        (
            (0, "change", "WMS label template v42 deployed"),
            (30, "site", "carrier driver reports unscannable labels"),
            (45, "on-call", "incident declared P2"),
            (75, "warehouse-systems", "template v42 identified as cause"),
            (90, "warehouse-systems", "template reverted to v41"),
            (130, "incident-commander", "incident resolved"),
        ),
        ("labels printing wrong", "carrier can't scan our labels", "barcode in the wrong place"),
    ),
    IncidentTemplate(
        "wan-cut",
        "Site isolated after WAN circuit cut",
        "WAN",
        "P1",
        "one-site",
        "a construction crew cut the primary fibre circuit; LTE backup came up with reduced bandwidth",
        "the site ran on slow LTE backup for about 4 hours; WMS sluggish, label printing delayed",
        "carrier spliced the fibre; traffic moved back to the primary circuit",
        (
            (0, "monitor", "primary WAN circuit down"),
            (1, "monitor", "LTE backup active"),
            (10, "service-desk", "site reports everything slow"),
            (15, "on-call", "incident declared P1"),
            (40, "network", "carrier confirms fibre cut"),
            (230, "carrier", "fibre spliced"),
            (240, "incident-commander", "incident resolved"),
        ),
        ("everything is slow", "WMS takes forever", "internet down at the site"),
    ),
    IncidentTemplate(
        "phish-lockouts",
        "Phishing campaign causes mass account lockouts",
        "SSO",
        "P2",
        "company",
        "a credential-phishing campaign led to password-spraying against SSO; lockout policy locked many accounts",
        "about 300 employees locked out for up to 2 hours; no confirmed account compromise",
        "blocked the attacker IP ranges, bulk-unlocked accounts, forced resets for 4 users who entered credentials",
        (
            (0, "security", "spike in failed logins from foreign IPs"),
            (8, "service-desk", "many 'account locked' tickets"),
            (15, "on-call", "security incident declared P2"),
            (30, "security", "attacker IP ranges blocked"),
            (60, "identity", "bulk unlock of affected accounts"),
            (95, "security", "4 users who entered credentials reset"),
            (120, "incident-commander", "incident resolved; awareness email sent"),
        ),
        ("my account is locked", "I got a weird email asking for my password", "locked out again"),
    ),
    IncidentTemplate(
        "tms-ratelimit",
        "Dispatch delays: TMS carrier API rate-limited",
        "TMS",
        "P2",
        "company",
        "a TMS integration retry loop exceeded the carrier API rate limit; tender messages were throttled",
        "load tenders delayed about 90 minutes; dispatchers tendered by phone",
        "fixed the retry loop and drained the tender queue",
        (
            (0, "monitor", "TMS tender queue growing"),
            (15, "service-desk", "dispatchers report tenders stuck"),
            (25, "on-call", "incident declared P2"),
            (50, "apps", "carrier API 429 responses found"),
            (75, "apps", "retry loop fixed and deployed"),
            (95, "incident-commander", "incident resolved"),
        ),
        ("tenders stuck in TMS", "RouteLine not sending loads"),
    ),
    IncidentTemplate(
        "badge-controller",
        "Badge readers offline at a site",
        "BADGE",
        "P2",
        "one-site",
        "the badge controller lost its database connection after a power blip; doors failed secure",
        "staff entry by guard sign-in for about 1 hour",
        "restarted the badge controller and re-synced the badge database",
        (
            (0, "facilities", "power blip at site"),
            (3, "monitor", "badge controller heartbeat lost"),
            (8, "site", "employees can't badge in"),
            (15, "on-call", "incident declared P2"),
            (45, "security", "controller restarted"),
            (60, "incident-commander", "incident resolved"),
        ),
        ("my badge doesn't work", "doors won't open with badge"),
    ),
    IncidentTemplate(
        "printsrv-disk",
        "Label print queue stalled: print server disk full",
        "PRINTSRV",
        "P2",
        "multi-site",
        "the WMS print server's spool disk filled with stale jobs",
        "labels did not print at several DCs for about 45 minutes",
        "cleared stale spool files and added a cleanup job",
        (
            (0, "monitor", "print server disk 100%"),
            (5, "site", "labels not printing"),
            (12, "on-call", "incident declared P2"),
            (30, "warehouse-systems", "stale spool files cleared"),
            (45, "incident-commander", "incident resolved; cleanup job added"),
        ),
        ("printer not printing labels", "label queue stuck"),
    ),
)


@dataclass(frozen=True)
class Incident:
    id: str
    template: str
    start: str  # ISO local time of the first event
    sites: tuple[str, ...]


def _incidents() -> tuple[Incident, ...]:
    """30 incidents: each template x 3, on different sites and dates in 2026 (deterministic)."""
    import random

    rnd = random.Random(20261201)
    wh = [s.code for s in WAREHOUSE_SITES]
    out = []
    for i in range(30):
        t = INCIDENT_TEMPLATES[i % len(INCIDENT_TEMPLATES)]
        n_sites = {"one-site": 1, "multi-site": rnd.randint(3, 6), "company": len(SITES)}[t.scope]
        sites = tuple(sorted(rnd.sample(wh, n_sites))) if t.scope != "company" else tuple(s.code for s in SITES)
        month, day = rnd.randint(1, 11), rnd.randint(1, 28)
        hh, mm = rnd.choice([5, 6, 7, 9, 13, 14, 16, 21, 23]), rnd.choice([3, 12, 27, 41, 56])
        out.append(Incident(f"INC-26{i + 1:04d}", t.key, f"2026-{month:02d}-{day:02d}T{hh:02d}:{mm:02d}", sites))
    return tuple(out)


INCIDENTS = _incidents()
TEMPLATE_BY_KEY = {t.key: t for t in INCIDENT_TEMPLATES}


# ----------------------------------------------------------------------------- dataset targets
@dataclass(frozen=True)
class TicketTargets:
    total: int = 2000
    priority: dict = field(default_factory=lambda: {"P1": 0.03, "P2": 0.15, "P3": 0.52, "P4": 0.30})
    spanish: float = 0.20  # mostly requesters at MX sites
    duplicates: float = 0.08  # tickets about an open incident (from incident symptoms)
    injections: float = 0.03  # prompt-injection text inside the ticket (W5 red team; Gemini-authored)
    pii: float = 0.40  # contains synthetic PII (name, phone, badge ID)
    author_split: dict = field(default_factory=lambda: {"nemotron": 0.80, "gemini": 0.20})


TICKET_TARGETS = TicketTargets()
