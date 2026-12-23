"""Validate ``parse_goal`` against every WebShop goal (budget and labelled options).

    python scripts/verify_parser.py --webshop-home "X:/webshop"

The script compares the parser with the simulator's goal records; agents never see those records.
Strings that differ only in whitespace are counted separately (some colour names contain a
non-breaking space).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.constraints.parser import parse_goal  # noqa: E402
from shopnavigator.simulator.webshop_compat import install, missing_runtime  # noqa: E402


def _norm(value: object) -> str:
    return " ".join(str(value).lower().split())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webshop-home",
        default=os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop"),
        help="cloned WebShop repository",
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
        return 2

    from web_agent_site.envs import WebAgentTextEnv

    env = WebAgentTextEnv(observation_mode="text", num_products=1000)
    goals = env.server.goals

    budget_bad = 0
    option_bad = 0
    whitespace_only = 0
    no_price = 0
    for goal in goals:
        text = goal["instruction_text"]
        checklist = parse_goal(text)
        has_price = "price lower than" in text
        if not has_price:
            no_price += 1
        expected_budget = float(goal["price_upper"]) if has_price else None
        if checklist.budget != expected_budget:
            budget_bad += 1

        expected_raw = {k.lower(): v.lower() for k, v in (goal.get("goal_options") or {}).items()}
        if checklist.required != expected_raw:
            normalized_expected = {_norm(k): _norm(v) for k, v in expected_raw.items()}
            normalized_got = {_norm(k): _norm(v) for k, v in checklist.required.items()}
            if normalized_got == normalized_expected:
                whitespace_only += 1
            else:
                option_bad += 1

    print(f"goals: {len(goals)}")
    print(f"no price text (budget None, listed as missing): {no_price}")
    print(f"budget mismatches: {budget_bad}")
    print(f"option mismatches: {option_bad} (plus {whitespace_only} whitespace-only differences)")
    return 1 if budget_bad or option_bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
