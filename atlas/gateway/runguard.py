"""Per-run spending cap and halt-on-error rule (ADR-010). One RunGuard per PM-approved paid run.

The global Ledger cap ($50) protects the project; the RunGuard protects one approved estimate:
- **Cap:** a call is admitted only if (spent + held + this call's worst case) stays within the run cap. A call that
  would cross it is refused before any network traffic, and the run halts.
- **Halt on error:** the run halts on the first refusal, the first schema failure (invalid or truncated structured
  output), or after N consecutive errors of any other kind (default 2).
- Once halted, every later call raises RunHalted without touching the network.
- Deliberate error-path checks run inside `expecting_errors()`, so they do not count towards the halt rule.
"""

from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path

HALT_AT_ONCE = ("Refused", "SchemaInvalid")


class RunHalted(RuntimeError):
    pass


class RunGuard:
    def __init__(self, name: str, cap_usd: float, max_consecutive_errors: int = 2):
        self.name, self.cap, self.max_errors = name, cap_usd, max_consecutive_errors
        self.spent = 0.0
        self.held = 0.0
        self.calls = 0
        self.errors_in_row = 0
        self.halted: str | None = None
        self.events: list[dict] = []
        self._expect = 0
        self.lock = threading.RLock()

    def _halt(self, why: str) -> None:
        if not self.halted:
            self.halted = why
            self.events.append({"t": round(time.time(), 3), "event": "halt", "why": why})

    def admit(self, worst_usd: float, label: str = "") -> None:
        """Called before the network. Raises RunHalted if halted or if the worst case would cross the cap."""
        with self.lock:
            if self.halted:
                raise RunHalted(f"run {self.name} is halted: {self.halted}")
            total = self.spent + self.held + worst_usd
            if total > self.cap + 1e-9:
                self._halt(f"per-run cap: worst case ${total:.4f} would exceed ${self.cap:.2f} ({label})")
                raise RunHalted(f"run {self.name} is halted: {self.halted}")
            self.held += worst_usd

    def settle(self, worst_usd: float, usd: float, outcome: str, label: str = "") -> None:
        """outcome: 'ok' or the exception class name (Refused, SchemaInvalid, Truncated, BadRequestError, ...)."""
        with self.lock:
            self.held = max(0.0, self.held - worst_usd)
            self.spent = round(self.spent + usd, 6)
            self.calls += 1
            expected = self._expect > 0
            self.events.append(
                {"t": round(time.time(), 3), "label": label, "outcome": outcome, "usd": usd, "expected": expected}
            )
            if outcome == "ok":
                self.errors_in_row = 0
                return
            if expected:
                return
            if outcome in HALT_AT_ONCE:
                self._halt(f"{outcome} ({label})")
                return
            self.errors_in_row += 1
            if self.errors_in_row >= self.max_errors:
                self._halt(f"{self.errors_in_row} consecutive errors, last {outcome} ({label})")

    def release(self, worst_usd: float) -> None:
        with self.lock:
            self.held = max(0.0, self.held - worst_usd)

    @contextmanager
    def expecting_errors(self):
        with self.lock:
            self._expect += 1
        try:
            yield
        finally:
            with self.lock:
                self._expect -= 1

    def summary(self) -> dict:
        return {
            "run": self.name,
            "cap_usd": self.cap,
            "spent_usd": round(self.spent, 6),
            "calls": self.calls,
            "halted": self.halted,
            "events": self.events,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.summary(), indent=1))
