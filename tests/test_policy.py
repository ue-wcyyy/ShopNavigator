"""Tests for the reactive baseline policy and the metrics helpers (fake store, no WebShop)."""

from __future__ import annotations

from types import SimpleNamespace

from shopnavigator.agent.policy import ReactivePolicy
from shopnavigator.evaluation.metrics import compare_runs, constraint_violations, summarize


class FakeStore:
    def __init__(self, results=("b000000001", "b000000002"), reward=0.5) -> None:
        self.results = list(results)
        self.reward = reward
        self.calls: list[tuple[str, object]] = []

    def search(self, query):
        self.calls.append(("search", query))
        return SimpleNamespace(results=self.results, invalid=False)

    def open_product(self, asin):
        self.calls.append(("open_product", asin))
        return SimpleNamespace(invalid=False)

    def select_option(self, value):
        self.calls.append(("select_option", value))
        return SimpleNamespace(invalid=False)

    def add_to_cart(self):
        self.calls.append(("add_to_cart", None))
        return SimpleNamespace(reward=self.reward, done=True, invalid=False, asin="B000000001")

    def reward_info(self):
        return {"r_att": 0.5, "r_option": 0.5, "r_price": True}


def test_reactive_runs_search_open_select_buy() -> None:
    store = FakeStore()
    goal = {"query": "red shoes", "goal_options": {"color": "blue"}}

    result = ReactivePolicy().run(store, goal)

    assert [call[0] for call in store.calls] == [
        "search",
        "open_product",
        "select_option",
        "add_to_cart",
    ]
    assert store.calls[0][1] == "red shoes"
    assert store.calls[1][1] == "b000000001"
    assert result["success"] is False
    assert result["reward"] == 0.5
    assert len(result["steps"]) == 4


def test_reactive_marks_full_reward_as_success() -> None:
    goal = {"query": "red shoes", "goal_options": {}}
    result = ReactivePolicy().run(FakeStore(reward=1.0), goal)
    assert result["success"] is True


def test_reactive_stops_when_search_has_no_results() -> None:
    store = FakeStore(results=())
    result = ReactivePolicy().run(store, {"query": "nothing", "goal_options": {}})
    assert result["success"] is False
    assert result["stopped"] == "no results"
    assert [call[0] for call in store.calls] == ["search"]


def test_summarize_and_violations() -> None:
    runs = [
        {"success": True, "reward": 1.0, "steps": [1, 2]},
        {"success": False, "reward": 0.5, "steps": [1]},
    ]
    summary = summarize(runs)
    assert summary["tasks"] == 2
    assert summary["success_rate"] == 0.5
    assert summary["mean_reward"] == 0.75
    assert summary["mean_steps"] == 1.5

    goal = {"attributes": ["a", "b", "c", "d"], "goal_options": {"size": "large"}}
    info = {"r_att": 0.5, "r_option": 0.0, "r_price": True}
    assert constraint_violations(goal, info) == 3

    # checklist success is reported when the policy records a verdict, and tasks without a verdict
    # (nothing passed) count as unsatisfied
    runs_with_verdicts = [
        {"success": True, "reward": 1.0, "steps": [], "verdict": {"ok": True}},
        {"success": False, "reward": 0.8, "steps": [], "verdict": {"ok": True}},
        {"success": False, "reward": 0.0, "steps": []},
    ]
    summary = summarize(runs_with_verdicts)
    assert summary["checklist_success_rate"] == 2 / 3


def test_compare_runs_ignores_timings_and_flags_differences() -> None:
    base = {
        "runs": [
            {
                "task": 1,
                "success": False,
                "reward": 0.5,
                "violations": 2,
                "steps": [{"action": "search"}],
            }
        ]
    }
    same = {
        "runs": [
            {
                "task": 1,
                "success": False,
                "reward": 0.5,
                "violations": 2,
                "steps": [{"action": "search"}],
                "seconds": 9.9,
            }
        ]
    }
    assert compare_runs(base, same) == []

    changed = {
        "runs": [
            {
                "task": 1,
                "success": True,
                "reward": 1.0,
                "violations": 2,
                "steps": [{"action": "search"}],
            }
        ]
    }
    diffs = compare_runs(base, changed)
    assert any("success" in diff for diff in diffs)
    assert any("reward" in diff for diff in diffs)
