"""PROVISIONAL retrieval questions for S22 (recall@5) until the frozen W1 eval suite exists (Phase 3.1).

Author: the engineer (tag `engineer-provisional`), written from the article specs in atlas/world.py, phrased the way an
employee would ask, deliberately not copying article titles. Gold = every article that answers the question.
`asker` picks who is asking, so restricted-audience questions are measured for a user who may read them.
These are replaced, not extended, by the Phase 3 suite; results are labelled provisional.
"""

from __future__ import annotations

from dataclasses import dataclass


def _r(a: int, b: int) -> set[str]:
    return {f"KB-{i:04d}" for i in range(a, b + 1)}


@dataclass(frozen=True)
class Q:
    text: str
    gold: frozenset[str]  # KB ids, or `prefix*` for public-corpus documents
    asker: str = "employee"  # employee | it | security


SSO, MFA, VPN, WIFI, RF, LABEL = _r(1, 4), _r(5, 8), _r(9, 12), _r(13, 16), _r(17, 20), _r(21, 24)
WMS, TMS, YARD, ERP, M365, ENDPOINT, BADGE, HR, EDI = (
    _r(25, 28),
    _r(29, 32),
    _r(33, 36),
    _r(37, 40),
    _r(41, 44),
    _r(45, 48),
    _r(49, 52),
    _r(53, 56),
    _r(57, 60),
)


def q(text: str, *gold, asker: str = "employee") -> Q:
    g: set[str] = set()
    for x in gold:
        g |= x if isinstance(x, set) else {x}
    return Q(text, frozenset(g), asker)


QUESTIONS: tuple[Q, ...] = (
    # --- employees (audience: all) ---
    q("What is the minimum length for a new password?", "KB-0073", "KB-0078", "KB-0114", "KB-0096"),
    q("Do I have to change my password every 90 days?", "KB-0073", "KB-0114"),
    q(
        "How many wrong password tries before I get locked out, and for how long?",
        "KB-0073",
        "KB-0076",
        SSO,
        "KB-0107",
        "KB-0113",
    ),
    q("Can I get my second-factor codes by text message?", "KB-0074", MFA, "KB-0089", "KB-0092"),
    q("I got a new phone, how do I move my authenticator to it?", "KB-0075", "KB-0106", "KB-0074", MFA),
    q("My account is locked, can I unlock it myself without calling anyone?", "KB-0076", "KB-0107", SSO),
    q("When do I get a replacement laptop?", "KB-0077", ENDPOINT),
    q("How far ahead of a new starter's first day are their accounts created?", "KB-0078"),
    q("What IT steps happen when an employee leaves the company?", "KB-0079"),
    q("How do I get my team access to a shared mailbox?", "KB-0080", M365),
    q("I got a weird email asking me to log in to a link, what should I do?", "KB-0081", "KB-0108", M365),
    q("I lost my ID badge, who do I tell?", "KB-0082", "KB-0110", BADGE),
    q("Is customer shipment data internal or confidential?", "KB-0083"),
    q("Am I allowed to use my work computer for personal stuff?", "KB-0084"),
    q("A truck driver in the lobby needs internet, how do they get on the wireless?", "KB-0085", "KB-0109", WIFI),
    q("Can warehouse staff connect to the network from home?", "KB-0086", VPN, "KB-0092"),
    q("What's the IT help desk number and when are they open?", "KB-0087", "KB-0112"),
    q("How do I ask for a new application to be installed?", "KB-0088"),
    q("Can I read my work email on my own phone?", "KB-0089"),
    q("My handheld scanner won't connect, how do I restart it?", RF, "KB-0090", "KB-0105"),
    q("Where does a shift lead get a spare scanner when one breaks?", "KB-0090", RF, "KB-0105"),
    q("The shipping label printer is printing blank labels", LABEL, "KB-0091", "KB-0111"),
    q("What should be checked every morning before printing shipping labels?", "KB-0091"),
    q("I'm travelling to a customer site next week, what do I need to know for IT?", "KB-0092"),
    q("I can't log in to the warehouse management system at the start of my shift", WMS, "KB-0113"),
    q("Dispatch tenders are not showing up in RouteLine", TMS),
    q("How do I check a trailer in at the yard gate?", YARD),
    q("I can't post an invoice in the finance system", ERP),
    q("Where do I update my direct deposit details?", HR),
    q("A customer says their advance ship notice never arrived", EDI),
    q("Who do I contact for IT problems at the Memphis distribution center?", "KB-0122", "KB-0123"),
    q("¿Cómo reinicio el escáner de mano?", "KB-0105", RF, "KB-0090"),
    q("¿Cuál es el horario de la mesa de servicio de TI?", "KB-0112", "KB-0087"),
    q("Guía de TI para el almacén de Monterrey", "KB-0145"),
    q("Teams keeps crashing when I join a meeting", M365),
    q("My badge doesn't open the dock door", BADGE),
    # --- IT staff (audience: it-staff) ---
    q("Steps to diagnose a WMS database cluster failover", "KB-0067", "KB-0066", "KB-0069", asker="it"),
    q("A site's SD-WAN link is down, what's the L2 procedure?", "KB-0065", asker="it"),
    q("Is there a known issue with scanners dropping off intermittently?", "KB-0070", "KB-0068", asker="it"),
    q("L2 troubleshooting for Active Directory account problems", "KB-0063", "KB-0061", asker="it"),
    q("VPN keeps disconnecting for several users, is there a known workaround?", "KB-0071", VPN, asker="it"),
    q("L2 steps when a user's MFA push never arrives", "KB-0062", MFA, asker="it"),
    # --- Security team (audience: security) ---
    q(
        "How long can someone stay in a privileged group and who approves it?",
        "KB-0093",
        "KB-0096",
        "KB-0098",
        "KB-0095",
        asker="security",
    ),
    q("What do we do when an executive can't complete MFA and needs urgent access?", "KB-0095", asker="security"),
    q("Steps if we suspect ransomware on a laptop", "KB-0100", "KB-0094", asker="security"),
    q("How do we notify customers about a data breach?", "KB-0101", asker="security"),
    q("How should an analyst triage a reported phishing email?", "KB-0097", "KB-0094", "KB-0081", asker="security"),
    q("A vendor needs remote access to fix a system, how is that approved?", "KB-0098", asker="security"),
    q("How do I get a firewall rule changed?", "KB-0099", asker="security"),
    q("I'm worried a colleague is taking data, how do I escalate?", "KB-0103", asker="security"),
)

ASKERS = {"employee": "U00001", "it": "IT0001", "security": "IT0050"}  # stable ids in the ITSM seed


def hit(doc_id: str, gold: frozenset[str]) -> bool:
    return any(doc_id == g or (g.endswith("*") and doc_id.startswith(g[:-1])) for g in gold)
