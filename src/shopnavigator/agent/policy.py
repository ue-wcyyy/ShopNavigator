"""Policies: how aggressively the agent explores and how it ranks candidates.

Two policies are compared in ``docs/evaluation-plan.md``:

* ``ReactivePolicy`` (B1 baseline) — one search, open the first result, click whatever goal options
  exist on that page, buy. No constraint checking, no comparison.
* ``ConstraintAwarePolicy`` — searches, opens candidates, verifies the goal's hard constraints
  (attributes, options, price) against the observed product page, buys only a passing candidate, and
  otherwise stops with the constraints that could not be met.

Both expose ``run(store, goal) -> dict`` so the evaluation runner can swap them.
"""

from __future__ import annotations

import time
from difflib import SequenceMatcher


class ReactivePolicy:
    """Baseline: shallow search, no full constraint validation."""

    name = "reactive"

    def run(self, store: object, goal: dict) -> dict:
        steps: list[dict] = []
        query = str(goal.get("query") or "").strip()

        snap = store.search(query)
        steps.append(
            {
                "action": "search",
                "arg": query,
                "results": len(snap.results),
                "invalid": snap.invalid,
            }
        )
        if not snap.results:
            return {
                "success": False,
                "reward": 0.0,
                "done": False,
                "steps": steps,
                "reward_info": None,
                "stopped": "no results",
            }

        first = snap.results[0]
        snap = store.open_product(first)
        steps.append({"action": "open_product", "arg": first, "invalid": snap.invalid})

        for key, value in (goal.get("goal_options") or {}).items():
            snap = store.select_option(value)
            steps.append(
                {"action": "select_option", "arg": f"{key}={value}", "invalid": snap.invalid}
            )

        snap = store.add_to_cart()
        steps.append({"action": "add_to_cart", "invalid": snap.invalid})

        return {
            "success": snap.reward >= 0.999,
            "reward": float(snap.reward),
            "done": bool(snap.done),
            "steps": steps,
            "reward_info": store.reward_info(),
            "product": snap.asin,
        }


def _token_set_ratio(left: str, right: str) -> float:
    """Approximate ``thefuzz.fuzz.token_set_ratio`` with the standard library."""
    left_tokens = set(str(left).lower().split())
    right_tokens = set(str(right).lower().split())
    common = sorted(left_tokens & right_tokens)
    only_left = sorted(left_tokens - right_tokens)
    only_right = sorted(right_tokens - left_tokens)
    base = " ".join(common)
    variants = [base, " ".join(common + only_left), " ".join(common + only_right)]
    best = 0.0
    for i in range(3):
        for j in range(i + 1, 3):
            best = max(best, SequenceMatcher(None, variants[i], variants[j]).ratio())
    return best * 100


def _attribute_matched(goal_attribute: str, product: dict) -> bool:
    """Same rule as WebShop's attribute reward: fuzzy attribute list, or text containment."""
    wanted = goal_attribute.lower()
    for attribute in product.get("Attributes") or []:
        if _token_set_ratio(attribute, wanted) > 85:
            return True
    haystack = " ".join(
        [
            str(product.get("Title", "")),
            " ".join(product.get("BulletPoints") or []),
            str(product.get("Description", "")),
        ]
    ).lower()
    return wanted in haystack


def _match_option(product: dict, name: str, value: str) -> str | None:
    """Return the product's option value matching the goal's value.

    An exact match wins (``xx-large`` must not be answered with ``x-large`` just because it comes
    first in the list); otherwise WebShop's fuzzy rule picks the best value above 85.
    """
    values = [str(item) for item in (product.get("options") or {}).get(name) or []]
    wanted = str(value).lower()
    for item in values:
        if item.lower() == wanted:
            return item

    best: str | None = None
    best_score = 85.0
    for item in values:
        score = _token_set_ratio(item, value)
        if score > best_score:
            best, best_score = item, score
    return best


def _option_matched(name: str, value: str, product: dict) -> bool:
    return _match_option(product, name, value) is not None


def product_verdict(goal: dict, product: dict, price: float | None = None) -> dict:
    """Check a product page against the goal's hard constraints.

    Mirrors the rules of WebShop's reward: every goal attribute, every goal option and the price
    limit must hold. Returns ``{"ok", "unmet", "checks"}``: ``checks`` holds one
    ``{"constraint": ..., "ok": bool}`` entry per hard constraint for the evidence panel.
    """
    checks: list[dict] = []
    for attribute in goal.get("attributes") or []:
        checks.append(
            {"constraint": f"attribute:{attribute}", "ok": _attribute_matched(attribute, product)}
        )
    for name, value in (goal.get("goal_options") or {}).items():
        checks.append(
            {
                "constraint": f"option:{name}={value}",
                "ok": _option_matched(name, value, product),
            }
        )
    price_upper = float(goal.get("price_upper") or 0)
    checks.append(
        {
            "constraint": "price",
            "ok": not (price_upper and price is not None and price > price_upper),
        }
    )
    unmet = [check["constraint"] for check in checks if not check["ok"]]
    return {"ok": not unmet, "unmet": unmet, "checks": checks}


class ConstraintAwarePolicy:
    """Improved pipeline: verify hard constraints, rank by soft preferences."""

    name = "constraint_aware"

    def __init__(
        self,
        max_candidates: int = 50,
        max_steps: int = 260,
        confirm_before_buy: bool = False,
        timeout_seconds: float | None = None,
    ) -> None:
        self.max_candidates = max_candidates
        self.max_steps = max_steps
        self.confirm_before_buy = confirm_before_buy
        self.timeout_seconds = timeout_seconds
        self._deadline: float | None = None

    @staticmethod
    def _queries(goal: dict) -> list[str]:
        """Query 1: the goal's own query. Query 2: its attributes and option values.

        The second query is the reformulation step: for some goals the target product is not in the
        first 50 hits of the original query, but it is in the top 10 once the attributes are used as
        keywords (e.g. tasks 6684 and 875 of the seed-42 sample).
        """
        queries: list[str] = []
        base = " ".join(str(goal.get("query") or "").split())
        if base:
            queries.append(base)
        parts = list(goal.get("attributes") or []) + list((goal.get("goal_options") or {}).values())
        reformulated = " ".join(str(part) for part in parts)
        reformulated = " ".join(reformulated.split())
        if reformulated and reformulated.lower() != base.lower():
            queries.append(reformulated)
        return queries

    def run(self, store: object, goal: dict) -> dict:
        steps: list[dict] = []
        rejected: list[dict] = []
        queries = self._queries(goal)
        self._deadline = (
            None if self.timeout_seconds is None else time.monotonic() + self.timeout_seconds
        )
        saw_results = False

        for query in queries:
            if not self._has_budget(store):
                break
            snap = store.search(query)
            steps.append(
                {
                    "action": "search",
                    "arg": query,
                    "results": len(snap.results),
                    "invalid": snap.invalid,
                }
            )
            if snap.results:
                saw_results = True
            if not snap.results:
                continue

            checked = 0
            while snap.results and checked < self.max_candidates and self._has_budget(store):
                for asin in list(snap.results):
                    if checked >= self.max_candidates or not self._has_budget(store):
                        break
                    checked += 1
                    snap = store.open_product(asin)
                    product = snap.product or {}
                    price = store.price(asin) if hasattr(store, "price") else None
                    verdict = product_verdict(goal, product, price)
                    steps.append(
                        {
                            "action": "open_product",
                            "arg": asin,
                            "invalid": snap.invalid,
                            "passes": verdict["ok"],
                            "unmet": verdict["unmet"],
                        }
                    )
                    if verdict["ok"] and not snap.invalid:
                        for key, value in (goal.get("goal_options") or {}).items():
                            choice = _match_option(product, key, value) or value
                            snap = store.select_option(choice)
                            steps.append(
                                {
                                    "action": "select_option",
                                    "arg": f"{key}={choice}",
                                    "invalid": snap.invalid,
                                }
                            )
                        if self.confirm_before_buy:
                            return {
                                "success": False,
                                "reward": 0.0,
                                "done": False,
                                "steps": steps,
                                "reward_info": None,
                                "product": asin,
                                "title": product.get("Title", ""),
                                "verdict": verdict,
                                "pending": True,
                            }
                        snap = store.add_to_cart()
                        steps.append({"action": "add_to_cart", "invalid": snap.invalid})
                        return {
                            "success": snap.reward >= 0.999,
                            "reward": float(snap.reward),
                            "done": bool(snap.done),
                            "steps": steps,
                            "reward_info": store.reward_info(),
                            "product": snap.asin,
                            "title": product.get("Title", ""),
                            "verdict": verdict,
                        }

                    rejected.append(
                        {
                            "asin": asin,
                            "title": product.get("Title", ""),
                            "unmet": verdict["unmet"],
                            "query": query,
                        }
                    )
                    back = store.go_back()
                    steps.append({"action": "go_back", "invalid": back.invalid})

                if checked >= self.max_candidates or not self._has_budget(store):
                    break
                snap = store.next_page()
                steps.append(
                    {
                        "action": "next_page",
                        "invalid": snap.invalid,
                        "results": len(snap.results),
                    }
                )
                if snap.invalid or not snap.results:
                    break

        if not saw_results:
            return self._failed(steps, "no results")
        if self._time_up():
            stopped = "time budget reached"
        elif getattr(store, "steps", 0) >= self.max_steps:
            stopped = "step budget reached"
        elif rejected:
            stopped = "no candidate satisfies the hard constraints"
        else:
            stopped = "budget reached before any candidate was checked"
        result = self._failed(steps, stopped)
        if rejected:
            result["best_candidate"] = min(rejected, key=lambda item: len(item["unmet"]))
            result["rejected"] = rejected
        return result

    def _time_up(self) -> bool:
        return self._deadline is not None and time.monotonic() >= self._deadline

    def _has_budget(self, store: object) -> bool:
        if getattr(store, "steps", 0) >= self.max_steps:
            return False
        return not self._time_up()

    @staticmethod
    def _failed(steps: list[dict], reason: str) -> dict:
        return {
            "success": False,
            "reward": 0.0,
            "done": False,
            "steps": steps,
            "reward_info": None,
            "stopped": reason,
        }
