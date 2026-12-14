"""Run one WebShop task end to end through the ShopNavigator Store adapter (L3 smoke).

    python scripts/run_demo.py --webshop-home "X:/webshop" --seed 42

Prints the selected goal, the search results, the opened product, the reward and its breakdown — the
evidence a reviewer needs to see that the pipeline works. Exits non-zero when the search returns
nothing or the environment raises.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.simulator.store import Store  # noqa: E402
from shopnavigator.simulator.webshop_compat import install, missing_runtime  # noqa: E402


def find_goal_index(goals: list[dict], text: str) -> int | None:
    """Return the first goal whose instruction contains ``text`` (case-insensitive)."""
    lowered = text.lower()
    for index, goal in enumerate(goals):
        if lowered in str(goal.get("instruction_text", "")).lower():
            return index
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webshop-home",
        default=os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop"),
        help="cloned WebShop repository",
    )
    parser.add_argument("--seed", type=int, default=42, help="task seed")
    parser.add_argument("--goal", default=None, help="substring of a goal; overrides --seed")
    parser.add_argument("--query", default=None, help="search keywords (default: goal's own query)")
    parser.add_argument("--product", type=int, default=0, help="index into the search results")
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="buy every visible result and print its reward (oracle upper bound)",
    )
    args = parser.parse_args(argv)

    home = Path(args.webshop_home).expanduser().resolve()
    if not (home / "web_agent_site").is_dir():
        parser.error(f"{home} does not look like a WebShop checkout")

    sys.path.insert(0, str(home))
    install()

    missing = missing_runtime()
    if missing:
        print("missing runtime modules:", ", ".join(missing))
        print(f"python {sys.version_info.major}.{sys.version_info.minor} — "
              "expected the 'webshop' conda env (3.11)")
        print("fix:  conda activate webshop   then rerun this script")
        return 2

    from web_agent_site.envs import WebAgentTextEnv

    env = WebAgentTextEnv(observation_mode="text", num_products=1000)
    store = Store(env)

    goal_index = None
    if args.goal:
        goal_index = find_goal_index(list(env.server.goals), args.goal)
        if goal_index is None:
            print(f"no goal contains {args.goal!r}; try a shorter substring")
            return 2

    store.reset(seed=args.seed, goal_index=goal_index)
    goal = store.goal()
    print("GOAL       :", goal.get("instruction_text"))
    print("ATTRIBUTES :", goal.get("attributes"))
    print("OPTIONS    :", goal.get("goal_options"))
    print("PRICE<=", goal.get("price_upper"))

    query = args.query or goal.get("query") or ""
    snap = store.search(query)
    print(f"\nSEARCH[{query}] -> {len(snap.results)} results: {snap.results[:3]}")
    if not snap.results:
        print("no results — stopping")
        return 1

    if args.sweep:
        print("\nSWEEP: buy every visible result with the same goal")
        best = (0.0, None)
        for index in range(len(snap.results)):
            store.reset(seed=args.seed, goal_index=goal_index)
            results = store.search(query)
            store.open_product(results.results[index])
            for value in (goal.get("goal_options") or {}).values():
                store.select_option(value)
            bought = store.add_to_cart()
            marker = "  <-- success" if bought.reward >= 0.999 else ""
            print(f"  [{index}] {results.results[index]} reward={bought.reward:.4f}{marker}")
            best = max(best, (bought.reward, results.results[index]))
        print(f"\nBEST: reward={best[0]:.4f} product={best[1]}")
        return 0

    target = snap.results[min(args.product, len(snap.results) - 1)]
    snap = store.open_product(target)
    product = snap.product or {}
    print(f"\nOPEN {snap.asin} -> page={snap.page}, invalid={snap.invalid}")
    print("  TITLE   :", product.get("Title"))
    print("  PRICE   :", product.get("Price"), "| pricing =", product.get("pricing"))
    print("  ATTRS   :", (product.get("Attributes") or [])[:6])
    print("  OPTIONS :", {k: v[:4] for k, v in (product.get("options") or {}).items()})

    for value in (goal.get("goal_options") or {}).values():
        step = store.select_option(value)
        print(f"SELECT {value!r} -> ok={not step.invalid}, chosen={step.options}")

    snap = store.add_to_cart()
    print(f"\nBUY -> reward={snap.reward:.4f} done={snap.done} (steps={store.steps})")
    print("REWARD BREAKDOWN:", store.reward_info())
    print("RESULT:", "SUCCESS" if snap.reward >= 0.999 else "PARTIAL/FAIL")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
