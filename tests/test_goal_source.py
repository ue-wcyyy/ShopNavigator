"""Tests for the text-goal adapter (parser only, no session goal fields)."""

from __future__ import annotations

from types import SimpleNamespace

from shopnavigator.agent import goal_source
from shopnavigator.agent.goal_source import goal_from_text
from shopnavigator.ui.app import _attribute_items


def test_attribute_items_accepts_line_and_slash_separators() -> None:
    assert _attribute_items(
        "wash cold /\nmachine wash\nbutton closure / polyester spandex"
    ) == ["wash cold", "machine wash", "button closure", "polyester spandex"]


def test_goal_from_text_uses_only_the_parser() -> None:
    text = "Find me women's pumps with color: nude, and size: 8.5"
    goal = goal_from_text(text)

    assert goal["source"] == "text"
    assert goal["instruction_text"] == text
    assert goal["goal_options"] == {"color": "nude", "size": "8.5"}
    assert goal["price_upper"] == 0.0
    assert goal["missing"] == ["budget"]
    assert goal["description"] == "women's pumps"


def test_goal_from_text_picks_up_product_type_and_attributes(monkeypatch) -> None:
    checklist = SimpleNamespace(
        budget=80.0,
        required={"color": "orange", "size": "xx-large"},
        description="wash cold, machine wash women's suiting & blazers",
        missing=[],
        product_type="women's suiting & blazers",
        attributes=["wash cold", "machine wash"],
    )
    monkeypatch.setattr(goal_source, "parse_goal", lambda text: checklist)

    goal = goal_from_text("Find me anything")

    assert goal["query"] == "women's suiting & blazers"
    assert goal["attributes"] == ["wash cold", "machine wash"]
    assert goal["price_upper"] == 80.0
    assert goal["goal_options"] == {"color": "orange", "size": "xx-large"}


def test_real_instruction_parses_budget_and_options() -> None:
    text = (
        "Find me wash cold, machine wash women's suiting & blazers with button closure, "
        "polyester spandex, long sleeve with color: orange, and size: xx-large, "
        "and price lower than 80.00 dollars"
    )
    goal = goal_from_text(text)

    assert goal["price_upper"] == 80.0
    assert goal["goal_options"] == {"color": "orange", "size": "xx-large"}
    assert goal["query"] == ""
    assert goal["attributes"] == []
