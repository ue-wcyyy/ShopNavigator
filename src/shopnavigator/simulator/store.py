"""Simulated store: the only environment the agent may act on.

Wraps the upstream ``WebAgentTextEnv`` (text mode) and exposes the four actions the product needs —
``search``, ``open_product``, ``select_option``, ``add_to_cart``. Every action returns a
:class:`Snapshot`; the reward and its breakdown are read from simulator state, never from the
agent's own text.

The store keeps its own step counter and rejects actions that are not on the current page's
clickable list, so a bad action is visible in the trace instead of silently doing nothing.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from shopnavigator.simulator.actions import ALLOWED_ACTIONS

ACTIONS = ALLOWED_ACTIONS  # single source of truth: simulator/actions.py


@dataclass
class Snapshot:
    """What the store looks like after an action."""

    page: str
    text: str
    clickables: list[str] = field(default_factory=list)
    has_search_bar: bool = False
    results: list[str] = field(default_factory=list)
    asin: str | None = None
    product: dict | None = None
    options: dict[str, str] = field(default_factory=dict)
    reward: float = 0.0
    done: bool = False
    invalid: bool = False


def page_name(url: str | None) -> str:
    """Classify a simulator URL: start | search_results | item_page | item_sub_page | done."""
    if not url:
        return "start"
    for name in ("search_results", "item_page", "item_sub_page", "done"):
        if name in url:
            return name
    return "start"


def is_asin(value: str) -> bool:
    """Product links on result pages are 10-character alphanumeric ASINs (not page numbers)."""
    return len(value) == 10 and value.isalnum() and not value.isdigit()


class Store:
    """Adapter over one ``WebAgentTextEnv`` session."""

    def __init__(self, env: object) -> None:
        self.env = env
        self._steps = 0

    @property
    def steps(self) -> int:
        return self._steps

    def reset(self, *, seed: int | None = None, goal_index: int | None = None) -> Snapshot:
        """Start a new session. ``goal_index`` pins the task; otherwise ``seed`` picks it."""
        if goal_index is not None:
            self.env.reset(session=int(goal_index))
        else:
            if seed is not None:
                random.seed(seed)
            self.env.reset()
        self._steps = 0
        return self.snapshot()

    def search(self, query: str) -> Snapshot:
        keywords = " ".join(str(query).split()).lower()
        if not keywords:
            return self.snapshot(invalid=True)
        return self._act(f"search[{keywords}]")

    def open_product(self, asin: str) -> Snapshot:
        name = str(asin).strip().lower()
        if name not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act(f"click[{name}]")

    def select_option(self, value: str) -> Snapshot:
        name = str(value).strip().lower()
        if name not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act(f"click[{name}]")

    def add_to_cart(self) -> Snapshot:
        if "buy now" not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act("click[buy now]")

    def back_to_search(self) -> Snapshot:
        if "back to search" not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act("click[back to search]")

    def go_back(self) -> Snapshot:
        """Click ``< Prev``: item page → its search results page (keeps keywords and page)."""
        if "< prev" not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act("click[< prev]")

    def next_page(self) -> Snapshot:
        if "next >" not in self._clickables():
            return self.snapshot(invalid=True)
        return self._act("click[next >]")

    def goal(self) -> dict:
        return dict(self._session().get("goal") or {})

    def reward_info(self) -> dict | None:
        return self._session().get("verbose_info")

    def price(self, asin: str | None = None) -> float | None:
        """Price the simulator will charge for ``asin`` (sampled once when the catalog loads)."""
        prices = getattr(self.env.server, "product_prices", None)
        if not isinstance(prices, dict):
            return None
        key = asin or self._session().get("asin")
        if key is None:
            return None
        return prices.get(key) or prices.get(str(key).upper())

    def snapshot(
        self, *, reward: float = 0.0, done: bool = False, invalid: bool = False
    ) -> Snapshot:
        state = self.env.state
        actions = self.env.get_available_actions()
        session = self._session()

        asin = session.get("asin")
        product = None
        if asin:
            products = self.env.server.product_item_dict
            product = products.get(asin) or products.get(str(asin).upper())

        return Snapshot(
            page=page_name(state.get("url")),
            text=self.env.observation,
            clickables=list(actions.get("clickables", [])),
            has_search_bar=bool(actions.get("has_search_bar")),
            results=[name for name in actions.get("clickables", []) if is_asin(name)],
            asin=asin,
            product=product,
            options=dict(session.get("options") or {}),
            reward=reward,
            done=done,
            invalid=invalid,
        )

    def _act(self, action: str) -> Snapshot:
        before = self.env.state.get("url")
        _obs, reward, done, _info = self.env.step(action)
        self._steps += 1
        invalid = self.env.state.get("url") == before and not done and reward == 0.0
        return self.snapshot(reward=float(reward), done=bool(done), invalid=invalid)

    def _clickables(self) -> list[str]:
        return list(self.env.get_available_actions().get("clickables", []))

    def _session(self) -> dict:
        sessions = getattr(self.env.server, "user_sessions", {})
        return sessions.get(self.env.session, {})
