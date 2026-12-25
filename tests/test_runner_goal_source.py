"""Tests for the runner's goal-source switch."""

from __future__ import annotations

from shopnavigator.evaluation.runner import _policy_goal

STORE_GOAL = {
    "instruction_text": "Find me women's pumps with color: nude, and size: 8.5",
    "query": "pumps",
    "attributes": ["waterproof"],
    "goal_options": {"color": "nude"},
    "price_upper": 50.0,
    "asin": "B000000001",
}


def test_structured_source_passes_the_simulator_goal_through() -> None:
    assert _policy_goal(STORE_GOAL, "structured") is STORE_GOAL


def test_text_source_uses_only_the_instruction_text() -> None:
    goal = _policy_goal(STORE_GOAL, "text")

    assert goal["source"] == "text"
    assert goal["instruction_text"] == STORE_GOAL["instruction_text"]
    assert goal["goal_options"] == {"color": "nude", "size": "8.5"}
    assert goal["price_upper"] == 0.0
    # fields that exist only in the simulator's goal record are not passed through
    assert "asin" not in goal
    assert "waterproof" not in goal["attributes"]
