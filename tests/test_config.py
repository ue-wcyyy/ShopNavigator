"""Tests for configuration loading and validation."""

from __future__ import annotations

import pytest

from shopnavigator import config
from shopnavigator.config import load_settings
from shopnavigator.simulator.actions import ALLOWED_ACTIONS


def test_default_config_loads_with_caps() -> None:
    settings = load_settings()

    assert settings.max_steps > 0
    assert settings.timeout_seconds > 0
    assert settings.policy in ("reactive", "constraint_aware")
    assert settings.navigation_whitelist == ALLOWED_ACTIONS


def test_environment_overrides(monkeypatch) -> None:
    monkeypatch.setenv("SHOPNAV_MAX_STEPS", "7")
    monkeypatch.setenv("SHOPNAV_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("SHOPNAV_POLICY", "reactive")

    settings = load_settings()

    assert settings.max_steps == 7
    assert settings.timeout_seconds == 2.5
    assert settings.policy == "reactive"


def test_missing_cap_fails_loudly(monkeypatch) -> None:
    monkeypatch.setattr(config.yaml, "safe_load", lambda text: {"app": {}})

    with pytest.raises(ValueError, match="max_steps"):
        load_settings()


def test_non_positive_cap_fails_loudly(monkeypatch) -> None:
    monkeypatch.setattr(
        config.yaml,
        "safe_load",
        lambda text: {"app": {"max_steps": 10, "timeout_seconds": 0}},
    )

    with pytest.raises(ValueError, match="timeout_seconds"):
        load_settings()


def test_whitelist_must_match_the_action_space(monkeypatch) -> None:
    monkeypatch.setattr(
        config.yaml,
        "safe_load",
        lambda text: {
            "app": {"max_steps": 10, "timeout_seconds": 30},
            "agent": {"policy": "constraint_aware"},
            "simulator": {"navigation_whitelist": ["search"]},
        },
    )

    with pytest.raises(ValueError, match="navigation_whitelist"):
        load_settings()
