"""Tests for the pure UI helpers (no Streamlit needed)."""

from __future__ import annotations

from shopnavigator.ui.app import _attribute_items, _comparison_rows

GOAL = {"attributes": ["red"], "goal_options": {"color": "blue"}, "price_upper": 50.0}


def test_attribute_items_accepts_line_and_slash_separators() -> None:
    assert _attribute_items(
        "wash cold /\nmachine wash\nbutton closure / polyester spandex"
    ) == ["wash cold", "machine wash", "button closure", "polyester spandex"]


def test_comparison_rows_include_selected_and_rejected_candidates() -> None:
    result = {
        "product": "B2",
        "title": "Red Shoe",
        "pending": True,
        "verdict": {
            "ok": True,
            "checks": [
                {"constraint": "attribute:red", "ok": True},
                {"constraint": "option:color=blue", "ok": True},
                {"constraint": "price", "ok": True},
            ],
        },
        "rejected": [
            {"asin": "B1", "title": "Blue Shoe", "unmet": ["attribute:red"]},
        ],
    }

    constraints, rows = _comparison_rows(result, GOAL)

    assert constraints == ["attribute:red", "option:color=blue", "price"]
    assert rows[0]["candidate"] == "B2"
    assert rows[0]["status"] == "pending"
    assert rows[0]["attribute:red"] == "✓"
    assert rows[1]["candidate"] == "B1"
    assert rows[1]["status"] == "rejected"
    assert rows[1]["attribute:red"] == "✗"
    assert rows[1]["option:color=blue"] == "✓"
    assert rows[1]["price"] == "✓"


def test_comparison_rows_without_a_selected_candidate() -> None:
    result = {"rejected": [{"asin": "B1", "unmet": ["price"]}]}

    constraints, rows = _comparison_rows(result, {"attributes": [], "goal_options": {}})

    assert constraints == ["price"]
    assert rows == [{"candidate": "B1", "title": "", "price": "✗", "status": "rejected"}]
