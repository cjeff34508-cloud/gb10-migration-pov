"""The migration contract: one setting moves every workload, and nothing else changes."""

import pytest

from atlas.config import CLAUDE_MODELS, GB10_MODEL, ConfigError, Provider, Workload, load

USER_FACING = [Workload.KB_QA, Workload.TRIAGE, Workload.ACTIONS, Workload.INCIDENT]


def test_default_is_current_state_on_claude():
    s = load({})
    assert s.provider is Provider.CLAUDE
    assert s.route(Workload.TRIAGE) == ("claude", "claude-haiku-5-5")
    assert s.route(Workload.INCIDENT) == ("claude", "claude-opus-5-5")


@pytest.mark.parametrize("w", USER_FACING)
def test_one_setting_moves_every_workload_to_the_gb10(w):
    assert load({"ATLAS_PROVIDER": "gb10"}).route(w) == ("vllm", GB10_MODEL)


def test_three_claude_tiers_collapse_to_one_local_model():
    assert len({CLAUDE_MODELS[w] for w in USER_FACING}) == 3
    assert len({load({"ATLAS_PROVIDER": "gb10"}).route(w)[1] for w in USER_FACING}) == 1


def test_judge_is_identical_across_providers():
    judges = {load({"ATLAS_PROVIDER": p.value}).route(Workload.JUDGE) for p in Provider}
    assert judges == {("claude", "claude-opus-5-5")}


def test_hybrid_starts_local():
    assert load({"ATLAS_PROVIDER": "hybrid"}).route(Workload.KB_QA)[0] == "vllm"


def test_local_only_kill_switch_blocks_cloud():
    s = load({"ATLAS_PROVIDER": "gb10", "ATLAS_LOCAL_ONLY": "1"})
    assert s.route(Workload.KB_QA)[0] == "vllm"
    with pytest.raises(ConfigError):
        s.route(Workload.JUDGE)
    with pytest.raises(ConfigError):
        load({"ATLAS_PROVIDER": "claude", "ATLAS_LOCAL_ONLY": "true"})


@pytest.mark.parametrize(
    "env",
    [
        {"ATLAS_PROVIDER": "openai"},
        {"ATLAS_BUDGET_CAP_USD": "30", "ATLAS_BUDGET_WARN_USD": "40"},
        {"ATLAS_BUDGET_WARN_USD": "0"},
    ],
)
def test_bad_config_is_rejected(env):
    with pytest.raises(ConfigError):
        load(env)


def test_budget_defaults_match_charter():
    s = load({})
    assert (s.budget_warn_usd, s.budget_cap_usd) == (40.0, 50.0)
