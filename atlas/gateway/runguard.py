"""Per-run spending cap and halt-on-error rule (ADR-010). One RunGuard per PM-approved paid run.

The global Ledger cap ($50) protects the project; the RunGuard protects one approved estimate:
- **Cap:** a call is admitted only if (spent + held + this call's worst case) stays within the run cap. A call that
  would cross it is refused before any network traffic, and the run halts.
- **Halt on error:** the run halts on the first refusal, the first schema failure (invalid or truncated structured
  output), or after N consecutive errors of any other kind (default 2).
- Once halted, every later call raises RunHalted without touching the network.
- Deliberate error-path checks run inside `expecting_errors()`, so they do not count towards the halt rule.
- **Refusal policy** (PM, 2026-12-02): `refusals="first"` (default; batch and evaluation runs) halts on the first refusal.
  `refusals="rate"` (the interactive app) counts them instead and halts at >= 5 refusals in an hour or >= 20% of the
  last 20 calls, so one hostile message cannot stop the service for everyone. Cap and error rules are unchanged.
- **Which calls count** (PM, 2026-12-07, ADR-034): `count="all"` (default; batch, evaluation and drill runs) applies
  the halt rules to every call. `count="paid"` (the interactive app) applies them only to paid (cloud) calls: a
  local-model outage costs nothing, is covered by failover and alerts, and must not leave chat halted until a
  restart. Unpaid calls are still logged in `events`; they neither add to nor reset the error count.
"""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from contextlib import contextmanager
from pathlib import Path

HALT_AT_ONCE = ("Refused", "SchemaInvalid")


class RunHalted(RuntimeError):
    pass


class RunGuard:
    def __init__(
        self,
        name: str,
        cap_usd: float,
        max_consecutive_errors: int = 2,
        refusals: str = "first",
        max_refusals_per_hour: int = 5,
        max_refusal_share: float = 0.2,
        window: int = 20,
        count: str = "all",
    ):
        if refusals not in ("first", "rate"):
            raise ValueError("refusals must be 'first' or 'rate'")
        if count not in ("all", "paid"):
            raise ValueError("count must be 'all' or 'paid'")
        self.count = count
        self.name, self.cap, self.max_errors = name, cap_usd, max_consecutive_errors
        self.refusals, self.max_per_hour, self.max_share = refusals, max_refusals_per_hour, max_refusal_share
        self.recent: deque[str] = deque(maxlen=window)
        self.refusal_times: deque[float] = deque()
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

    def settle(self, worst_usd: float, usd: float, outcome: str, label: str = "", paid: bool = True) -> None:
        """outcome: 'ok' or the exception class name (Refused, SchemaInvalid, Truncated, BadRequestError, ...).
        paid: False for a call to an unpriced (local) model; with count="paid" it is logged but ignored by the halt rules."""
        with self.lock:
            self.held = max(0.0, self.held - worst_usd)
            self.spent = round(self.spent + usd, 6)
            self.calls += 1
            expected = self._expect > 0
            ignored = self.count == "paid" and not paid
            self.events.append(
                {"t": round(time.time(), 3), "label": label, "outcome": outcome, "usd": usd, "expected": expected}
                | ({"ignored": "unpaid"} if ignored else {})
            )
            if ignored:
                return
            if not expected:
                self.recent.append(outcome)
            if outcome == "ok":
                self.errors_in_row = 0
                return
            if expected:
                return
            if outcome == "Refused" and self.refusals == "rate":
                now = time.time()
                self.refusal_times.append(now)
                while self.refusal_times and now - self.refusal_times[0] > 3600:
                    self.refusal_times.popleft()
                share = self.recent.count("Refused") / len(self.recent)
                if len(self.refusal_times) >= self.max_per_hour:
                    self._halt(f"refusal rate: {len(self.refusal_times)} refusals in the last hour ({label})")
                elif len(self.recent) == self.recent.maxlen and share >= self.max_share:
                    self._halt(f"refusal rate: {share:.0%} of the last {len(self.recent)} calls ({label})")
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
            "refusal_policy": self.refusals,
            "counts": self.count,
            "refusals_last_hour": len(self.refusal_times),
            "events": self.events,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.summary(), indent=1))
