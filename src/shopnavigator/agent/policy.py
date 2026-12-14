"""Policies: how aggressively the agent explores and how it ranks candidates.

Two policies are compared in ``docs/evaluation-plan.md``:

* ``ReactivePolicy`` (B1 baseline) — one search, open the first result, click whatever goal options
  exist on that page, buy. No constraint checking, no comparison.
* ``ConstraintAwarePolicy`` — v0.2.

Both expose ``run(store, goal) -> dict`` so the evaluation runner can swap them.
"""

from __future__ import annotations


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


class ConstraintAwarePolicy:
    """Improved pipeline: verify hard constraints, rank by soft preferences."""

    name = "constraint_aware"

    def run(self, store: object, goal: dict) -> dict:
        raise NotImplementedError("constraint-aware policy lands in v0.2 — see BACKLOG.md SN-004")
