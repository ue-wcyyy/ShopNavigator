"""Tests for trace saving and replay (fake store, no WebShop)."""

from __future__ import annotations

from types import SimpleNamespace

from shopnavigator.tracing import load_trace, replay, save_trace


class ReplayStore:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []
        self.goal_index = None

    def reset(self, goal_index=None):
        self.calls.append(("reset", goal_index))
        self.goal_index = goal_index

    def search(self, query):
        self.calls.append(("search", query))
        return SimpleNamespace()

    def open_product(self, asin):
        self.calls.append(("open_product", asin))
        return SimpleNamespace()

    def select_option(self, value):
        self.calls.append(("select_option", value))
        return SimpleNamespace()

    def add_to_cart(self):
        self.calls.append(("add_to_cart", None))
        return SimpleNamespace(reward=0.5, done=True)

    def go_back(self):
        self.calls.append(("go_back", None))
        return SimpleNamespace()

    def next_page(self):
        self.calls.append(("next_page", None))
        return SimpleNamespace()


def test_replay_reissues_actions_and_returns_outcome() -> None:
    run = {
        "task": 12,
        "steps": [
            {"action": "search", "arg": "red shoes"},
            {"action": "open_product", "arg": "b000000001"},
            {"action": "select_option", "arg": "color=blue"},
            {"action": "add_to_cart"},
        ],
    }
    store = ReplayStore()
    outcome = replay(store, run)

    assert outcome["reward"] == 0.5
    assert outcome["done"] is True
    assert store.calls == [
        ("reset", 12),
        ("search", "red shoes"),
        ("open_product", "b000000001"),
        ("select_option", "blue"),
        ("add_to_cart", None),
    ]


def test_replay_rejects_unknown_action() -> None:
    store = ReplayStore()
    try:
        replay(store, {"task": 1, "steps": [{"action": "teleport"}]})
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_save_and_load_trace(tmp_path) -> None:
    run = {"task": 1, "steps": []}
    target = save_trace(tmp_path / "traces" / "task-1.json", run)
    assert target.is_file()
    assert load_trace(target) == run
