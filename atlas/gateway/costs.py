"""Dated list prices, cost arithmetic, the persistent spend ledger with hard caps, and the append-only audit log."""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "logs"


@dataclass(frozen=True)
class Price:
    input: float  # $ per million tokens
    output: float
    cache_read: float
    cache_write_mult: float = 1.25  # 5-minute cache writes
    batch_discount: float = 0.5
    checked: str = "2026-12-01"


# Claude: Anthropic model docs (checked 2026-12-01). Gemini: Google AI Studio pricing (checked 2026-11-30; 3.8 Flash
# doubles on 2027-01-01, ADR-009). Haiku 5.5 is $0.50/$2.50 above 100K prompt tokens (not reached by W2).
PRICES: dict[str, Price] = {
    "claude-haiku-5-5": Price(0.10, 0.50, 0.01),
    "claude-sonnet-5-5": Price(2.00, 10.00, 0.20),
    "claude-opus-5-5": Price(4.00, 20.00, 0.20),
    "gemini-3.5-flash-lite": Price(0.30, 2.50, 0.03, 1.0, 0.5, "2026-11-30"),
    "gemini-3.8-flash": Price(0.75, 3.75, 0.075, 1.0, 0.5, "2026-11-30"),
}
VENDOR = {m: ("claude" if m.startswith("claude") else "gemini") for m in PRICES}


def cost(model: str, usage: dict, batch: bool = False) -> float:
    """usage: input_tokens (uncached), output_tokens, cache_read_input_tokens, cache_creation_input_tokens."""
    p = PRICES[model]
    m = p.batch_discount if batch else 1.0
    usd = (
        usage.get("input_tokens", 0) * p.input
        + usage.get("cache_creation_input_tokens", 0) * p.input * p.cache_write_mult
        + usage.get("cache_read_input_tokens", 0) * p.cache_read
        + usage.get("output_tokens", 0) * p.output
    ) / 1e6
    return round(usd * m, 6)


def worst_case(model: str, input_tokens: int, max_tokens: int, batch: bool = False) -> float:
    """Upper bound used for the pre-call cap check: every input token uncached, every output token spent."""
    return cost(model, {"input_tokens": input_tokens, "output_tokens": max_tokens}, batch)


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    """Persistent spend per vendor (JSONL, survives restarts). Caps: Claude $50 hard / $40 warn (ADR-010), Gemini $10.
    `reserve` refuses a call whose worst case would cross the cap, before any network traffic."""

    def __init__(self, path: Path | None = None, caps: dict | None = None, warn: dict | None = None):
        self.path = path or LOGS / "spend.jsonl"
        self.caps = caps or {"claude": 50.0, "gemini": 10.0}
        self.warn = warn or {"claude": 40.0, "gemini": 8.0}
        self.lock = threading.Lock()
        self.reserved: dict[str, float] = {}

    def spent(self, vendor: str) -> float:
        if not self.path.exists():
            return 0.0
        return round(
            sum(
                json.loads(x)["usd"]
                for x in self.path.read_text().splitlines()
                if x.strip() and json.loads(x)["vendor"] == vendor
            ),
            6,
        )

    def reserve(self, vendor: str, usd: float) -> None:
        with self.lock:
            total = self.spent(vendor) + self.reserved.get(vendor, 0.0) + usd
            if total > self.caps[vendor]:
                raise BudgetExceeded(f"{vendor}: ${total:.2f} would exceed the ${self.caps[vendor]:.2f} cap")
            self.reserved[vendor] = self.reserved.get(vendor, 0.0) + usd

    def settle(self, vendor: str, reserved: float, actual: float, ref: str) -> bool:
        """Record the real cost; return True if the warning threshold is now crossed."""
        with self.lock:
            self.reserved[vendor] = max(0.0, self.reserved.get(vendor, 0.0) - reserved)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a") as f:
                f.write(json.dumps({"t": time.time(), "vendor": vendor, "usd": actual, "ref": ref}) + "\n")
            return self.spent(vendor) >= self.warn[vendor]


class Audit:
    """Append-only JSONL. Never stores prompt or answer text: a SHA-256 of the request, sizes, model, tokens, cost."""

    def __init__(self, path: Path | None = None):
        self.path = path or LOGS / "audit.jsonl"
        self.lock = threading.Lock()

    @staticmethod
    def digest(obj) -> str:
        return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def write(self, rec: dict) -> None:
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a") as f:
                f.write(json.dumps({"t": round(time.time(), 3), **rec}, ensure_ascii=False) + "\n")
