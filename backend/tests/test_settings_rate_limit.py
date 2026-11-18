"""The `rate_limit` settings block (Prompt 34): defaults, environment, bounds, template."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from backend.settings import RateLimitSettings, Settings

_TEMPLATE = Path(__file__).resolve().parents[1] / "settings.yaml.template"


def test_defaults_are_safe_when_nothing_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    # The suite's conftest switches the limits off through the environment;
    # remove that to see what a deployment with nothing set receives.
    monkeypatch.delenv("RATE_LIMIT__ENABLED", raising=False)
    limits = Settings().rate_limit
    assert limits.enabled is True
    assert limits.per_caller_limit == 5
    assert limits.per_caller_period_s == 600
    assert limits.per_caller_daily_limit == 12
    assert limits.daily_ceiling == 30
    # No forwarding header is trusted until a deployment's proxies are measured.
    assert limits.trusted_proxy_hops == 0


def test_every_field_is_overridable_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RATE_LIMIT__ENABLED", "false")
    monkeypatch.setenv("RATE_LIMIT__PER_CALLER_LIMIT", "9")
    monkeypatch.setenv("RATE_LIMIT__PER_CALLER_PERIOD_S", "120")
    monkeypatch.setenv("RATE_LIMIT__PER_CALLER_DAILY_LIMIT", "20")
    monkeypatch.setenv("RATE_LIMIT__DAILY_CEILING", "100")
    monkeypatch.setenv("RATE_LIMIT__TRUSTED_PROXY_HOPS", "1")
    limits = Settings().rate_limit
    assert limits.model_dump() == {
        "enabled": False,
        "per_caller_limit": 9,
        "per_caller_period_s": 120,
        "per_caller_daily_limit": 20,
        "daily_ceiling": 100,
        "trusted_proxy_hops": 1,
    }


@pytest.mark.parametrize(
    "bad",
    [
        {"per_caller_limit": -1},
        {"per_caller_daily_limit": -1},
        {"daily_ceiling": -1},
        {"per_caller_period_s": 59},
        {"per_caller_period_s": 86_401},
        {"trusted_proxy_hops": -1},
        {"trusted_proxy_hops": 6},
        {"unknown": 1},
    ],
)
def test_bounds(bad: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        RateLimitSettings(**bad)  # type: ignore[arg-type]


def test_a_limit_of_zero_is_allowed_because_it_is_the_off_switch_for_model_calls() -> None:
    limits = RateLimitSettings(per_caller_limit=0, per_caller_daily_limit=0, daily_ceiling=0)
    assert (limits.per_caller_limit, limits.daily_ceiling) == (0, 0)


def test_the_template_states_the_same_defaults_as_the_model() -> None:
    template = yaml.safe_load(_TEMPLATE.read_text(encoding="utf-8"))
    assert template["rate_limit"] == RateLimitSettings().model_dump()


def test_the_daily_ceiling_held_for_a_month_stays_under_the_provider_limit() -> None:
    # The arithmetic the default rests on (plan section 4): 223 model calls
    # measured at under one US dollar, four calls to a run, 31 days.
    cost_per_run = 4 * (1.00 / 223)
    assert RateLimitSettings().daily_ceiling * cost_per_run * 31 < 20.00
