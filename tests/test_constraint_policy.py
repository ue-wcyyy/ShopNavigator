"""Tests for the constraint-aware policy and the product verdict (fake store, no WebShop)."""

from __future__ import annotations

from types import SimpleNamespace

from shopnavigator.agent import policy as policy_module
from shopnavigator.agent.policy import ConstraintAwarePolicy, product_verdict


def _product(title: str, attributes: list[str], options: dict | None = None) -> dict:
    return {
        "Title": title,
        "Attributes": attributes,
        "options": options or {},
        "pricing": [10.0],
        "BulletPoints": [],
        "Description": "",
    }


class FakeStore:
    def __init__(self, products: dict[str, dict], prices: dict[str, float] | None = None) -> None:
        self.products = products
        self.prices = prices or {}
        self.calls: list[tuple[str, object]] = []
        self.current = None

    def search(self, query):
        self.calls.append(("search", query))
        return SimpleNamespace(results=list(self.products), invalid=False)

    def open_product(self, asin):
        self.calls.append(("open_product", asin))
        self.current = asin
        return SimpleNamespace(invalid=False, product=self.products[asin], asin=asin)

    def price(self, asin=None):
        return self.prices.get(asin)

    def select_option(self, value):
        self.calls.append(("select_option", value))
        return SimpleNamespace(invalid=False, options={})

    def back_to_search(self):
        self.calls.append(("back_to_search", None))
        return SimpleNamespace(invalid=False)

    def go_back(self):
        self.calls.append(("go_back", None))
        return SimpleNamespace(invalid=False, results=list(self.products))

    def next_page(self):
        self.calls.append(("next_page", None))
        return SimpleNamespace(invalid=True, results=[])

    def add_to_cart(self):
        self.calls.append(("add_to_cart", None))
        return SimpleNamespace(reward=1.0, done=True, invalid=False, asin=self.current)

    def reward_info(self):
        return {"r_att": 1.0, "r_option": 1.0, "r_price": True}


GOAL = {
    "query": "red shoes",
    "attributes": ["red"],
    "goal_options": {"color": "blue"},
    "price_upper": 50.0,
}


def test_product_verdict_flags_unmet_constraints() -> None:
    product = _product("Blue Shoe", ["blue"], {"color": ["blue"]})
    verdict = product_verdict(GOAL, product, price=10.0)
    assert verdict["ok"] is False
    assert verdict["unmet"] == ["attribute:red"]


def test_product_verdict_passes_when_everything_matches() -> None:
    product = _product("Red Shoe", ["red"], {"color": ["blue"]})
    verdict = product_verdict(GOAL, product, price=10.0)
    assert verdict["ok"] is True
    assert verdict["unmet"] == []
    assert verdict["checks"] == [
        {"constraint": "attribute:red", "ok": True},
        {"constraint": "option:color=blue", "ok": True},
        {"constraint": "price", "ok": True},
    ]


def test_product_verdict_price_limit() -> None:
    product = _product("Red Shoe", ["red"], {"color": ["blue"]})
    verdict = product_verdict(GOAL, product, price=99.0)
    assert verdict["unmet"] == ["price"]


def test_policy_skips_bad_candidates_and_buys_the_good_one() -> None:
    store = FakeStore(
        {
            "b000000001": _product("Blue Shoe", ["blue"], {"color": ["blue"]}),
            "b000000002": _product("Red Shoe", ["red"], {"color": ["blue"]}),
        },
        prices={"b000000001": 10.0, "b000000002": 10.0},
    )
    result = ConstraintAwarePolicy().run(store, GOAL)

    assert result["success"] is True
    assert result["product"] == "b000000002"
    actions = [call[0] for call in store.calls]
    assert actions == [
        "search",
        "open_product",
        "go_back",
        "open_product",
        "select_option",
        "add_to_cart",
    ]


def test_policy_stops_when_nothing_satisfies_the_constraints() -> None:
    store = FakeStore(
        {
            "b000000001": _product("Blue Shoe", ["blue"], {"color": ["blue"]}),
        },
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy().run(store, GOAL)

    assert result["success"] is False
    assert result["stopped"] == "no candidate satisfies the hard constraints"
    assert result["best_candidate"]["asin"] == "b000000001"
    assert "add_to_cart" not in [call[0] for call in store.calls]


def test_policy_handles_empty_search() -> None:
    store = FakeStore({})
    result = ConstraintAwarePolicy().run(store, GOAL)
    assert result["stopped"] == "no results"
    assert [call[0] for call in store.calls] == ["search", "search"]


def test_queries_include_an_attribute_reformulation() -> None:
    queries = ConstraintAwarePolicy._queries(GOAL)
    assert queries == ["red shoes", "red blue"]


def test_policy_tries_the_reformulated_query_when_the_first_finds_nothing() -> None:
    class TwoQueryStore(FakeStore):
        def search(self, query):
            self.calls.append(("search", query))
            if query == "red blue":
                return SimpleNamespace(results=list(self.products), invalid=False)
            return SimpleNamespace(results=[], invalid=False)

    store = TwoQueryStore(
        {"b000000001": _product("Red Shoe", ["red"], {"color": ["blue"]})},
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy().run(store, GOAL)

    assert result["success"] is True
    assert ("search", "red blue") in store.calls


def test_option_match_prefers_an_exact_value() -> None:
    goal = {
        "query": "blazers",
        "attributes": [],
        "goal_options": {"size": "xx-large"},
        "price_upper": 80.0,
    }
    store = FakeStore(
        {
            "b000000001": _product(
                "Women's Blazer", [], {"size": ["x-large", "xx-large"]}
            )
        },
        prices={"b000000001": 50.0},
    )
    result = ConstraintAwarePolicy().run(store, goal)

    assert result["success"] is True
    assert ("select_option", "xx-large") in store.calls


def test_confirm_before_buy_returns_pending_without_buying() -> None:
    store = FakeStore(
        {"b000000001": _product("Red Shoe", ["red"], {"color": ["blue"]})},
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy(confirm_before_buy=True).run(store, GOAL)

    assert result["pending"] is True
    assert result["product"] == "b000000001"
    assert "add_to_cart" not in [call[0] for call in store.calls]


def test_option_match_is_fuzzy_and_selects_the_product_value() -> None:
    goal = {
        "query": "shoes",
        "attributes": [],
        "goal_options": {"color": "letter green b"},
        "price_upper": 50.0,
    }
    store = FakeStore(
        {"b000000001": _product("Green Shoe", [], {"color": ["green"]})},
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy().run(store, goal)

    assert result["success"] is True
    assert ("select_option", "green") in store.calls


def test_step_budget_is_enforced() -> None:
    class CountingStore(FakeStore):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self.steps = 0

        def search(self, query):
            self.steps += 1
            return super().search(query)

    store = CountingStore(
        {"b000000001": _product("Blue Shoe", ["blue"], {"color": ["blue"]})},
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy(max_steps=1).run(store, GOAL)

    assert result["stopped"] == "step budget reached"


def test_time_budget_is_enforced(monkeypatch) -> None:
    ticks = iter([0.0, 0.0, 0.0])
    monkeypatch.setattr(policy_module.time, "monotonic", lambda: next(ticks, 1000.0))
    store = FakeStore(
        {"b000000001": _product("Blue Shoe", ["blue"], {"color": ["blue"]})},
        prices={"b000000001": 10.0},
    )
    result = ConstraintAwarePolicy(timeout_seconds=10.0).run(store, GOAL)

    assert result["stopped"] == "time budget reached"
