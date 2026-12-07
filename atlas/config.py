"""The migration contract, as code.

Atlas never names a model inside business logic. Every LLM call states its *workload*, and this module
decides which provider and model serve it. Moving from cloud to on-prem is one setting:

    ATLAS_PROVIDER=claude   # current state: Claude tiers per workload
    ATLAS_PROVIDER=gb10     # target state: one local model on the GB10 (box rule: one model at a time)
    ATLAS_PROVIDER=hybrid   # local by default; the router may escalate per workload policy
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum


class Provider(str, Enum):
    CLAUDE = "claude"
    GB10 = "gb10"
    HYBRID = "hybrid"


class Workload(str, Enum):
    KB_QA = "W1"  # cited Q&A, multi-turn, prompt caching
    TRIAGE = "W2"  # batch classification, strict JSON
    ACTIONS = "W3"  # agentic tool use with approvals
    INCIDENT = "W4"  # long-context incident summary, reasoning
    JUDGE = "judge"  # evaluation only, never user-facing


# Current state: Halcyon's deliberate model tiering (charter §2). IDs verified 2026-11-30 (ADR-005).
CLAUDE_MODELS: dict[Workload, str] = {
    Workload.KB_QA: "claude-sonnet-5-5",
    Workload.TRIAGE: "claude-haiku-5-5",
    Workload.ACTIONS: "claude-sonnet-5-5",
    Workload.INCIDENT: "claude-opus-5-5",
    Workload.JUDGE: "claude-opus-5-5",
}

# LLM judging is split per item between Claude (above) and Nemotron on the GB10 (free, local, pinned weights), fixed
# across the baseline, local and hybrid runs, so the referee for any item never changes (ADR-021 as amended by ADR-024;
# assignment in atlas/eval/judging.py). Gemini Flash-Lite re-judges Nemotron's items as a check judge (not of record).
LOCAL_JUDGE = "nemotron-3.5-lightning"  # deploy/gen-model/start-nemotron.sh, 127.0.0.1:8711
LOCAL_JUDGE_URL = "http://127.0.0.1:8711/v1/chat/completions"
CHECK_JUDGE = "gemini-3.5-flash-lite"
GEMINI_JUDGE = "gemini-3.8-flash"  # ADR-021 original second judge; unavailable (503) 2026-12-03, replaced by ADR-024

# Target state: one served model for every workload (ADR-006). Judging never moves to the GB10.
GB10_MODEL = "qwen3.6-35b-a3b"


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Settings:
    provider: Provider
    vllm_base_url: str = "http://127.0.0.1:8710/v1"
    budget_cap_usd: float = 50.0  # PM decision 2026-11-30 (ADR-010)
    budget_warn_usd: float = 40.0
    local_only: bool = False  # kill switch: never call a cloud API
    egress_redact: bool = False  # scrub personal data from every cloud call (ADR-025); default on in gb10/hybrid
    claude_models: dict[Workload, str] = field(default_factory=lambda: dict(CLAUDE_MODELS))

    def route(self, workload: Workload) -> tuple[str, str]:
        """(backend, model) that serves `workload` before any hybrid escalation."""
        if workload is Workload.JUDGE:
            if self.local_only:
                raise ConfigError("the judge runs on Claude; LOCAL_ONLY forbids cloud calls")
            return "claude", self.claude_models[Workload.JUDGE]
        if self.provider is Provider.CLAUDE:
            if self.local_only:
                raise ConfigError("ATLAS_PROVIDER=claude contradicts ATLAS_LOCAL_ONLY=1")
            return "claude", self.claude_models[workload]
        if self.provider is Provider.HYBRID and workload is Workload.INCIDENT and not self.local_only:
            return "claude", self.claude_models[workload]  # W4 stays in the cloud (CP-4, ADR-032)
        return "vllm", GB10_MODEL  # gb10 always, hybrid for W1-W3; escalation is atlas.gateway.router


def _flag(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def load(env: dict[str, str] | None = None) -> Settings:
    env = dict(os.environ if env is None else env)
    raw = env.get("ATLAS_PROVIDER", "claude").strip().lower()
    try:
        provider = Provider(raw)
    except ValueError:
        raise ConfigError(f"ATLAS_PROVIDER must be one of {[p.value for p in Provider]}, got {raw!r}") from None
    cap = float(env.get("ATLAS_BUDGET_CAP_USD", "50"))
    warn = float(env.get("ATLAS_BUDGET_WARN_USD", "40"))
    if not 0 < warn <= cap:
        raise ConfigError(f"need 0 < warn ({warn}) <= cap ({cap})")
    settings = Settings(
        provider=provider,
        vllm_base_url=env.get("ATLAS_VLLM_URL", "http://127.0.0.1:8710/v1"),
        budget_cap_usd=cap,
        budget_warn_usd=warn,
        local_only=_flag(env.get("ATLAS_LOCAL_ONLY")),
        egress_redact=(
            _flag(env["ATLAS_EGRESS_REDACT"]) if "ATLAS_EGRESS_REDACT" in env else provider is not Provider.CLAUDE
        ),
    )
    if settings.local_only and provider is Provider.CLAUDE:
        raise ConfigError("ATLAS_PROVIDER=claude contradicts ATLAS_LOCAL_ONLY=1")
    return settings
