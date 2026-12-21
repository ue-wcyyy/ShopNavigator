"""Tests for the action whitelist and validation."""

from __future__ import annotations

import pytest

from shopnavigator.simulator.actions import ALLOWED_ACTIONS, Action, validate
from shopnavigator.simulator.store import ACTIONS


def test_store_and_whitelist_use_the_same_names() -> None:
    assert ACTIONS == ALLOWED_ACTIONS
    assert "back_to_search" in ALLOWED_ACTIONS
    assert "back" not in ALLOWED_ACTIONS


def test_config_whitelist_matches_the_action_space() -> None:
    yaml = pytest.importorskip("yaml")
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "configs" / "default.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert tuple(config["simulator"]["navigation_whitelist"]) == ALLOWED_ACTIONS


@pytest.mark.parametrize(
    "action",
    [
        Action("search", {"query": "red shoes"}),
        Action("open_product", {"asin": "b000000001"}),
        Action("select_option", {"value": "red"}),
        Action("add_to_cart", {}),
        Action("back_to_search", {}),
    ],
)
def test_valid_actions_pass(action: Action) -> None:
    validate(action)


@pytest.mark.parametrize(
    "action",
    [
        Action("buy_everything", {}),
        Action("back", {}),
        Action("search", {}),
        Action("search", {"query": "  "}),
        Action("search", {"query": "x", "extra": "y"}),
        Action("add_to_cart", {"asin": "b000000001"}),
        Action("open_product", {"query": "b000000001"}),
    ],
)
def test_invalid_actions_raise(action: Action) -> None:
    with pytest.raises(ValueError):
        validate(action)
