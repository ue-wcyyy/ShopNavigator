"""End-to-end smoke test of the WebShop text environment.

    python scripts/smoke_test.py --webshop-home "X:/webshop"

Builds ``WebAgentTextEnv`` through the compat shims, then runs a short scripted episode:
reset, search, click a product, buy. Exit code 0 means the environment is usable; any
exception is printed with a traceback and returned as 1.

Run this from a file rather than piping a here-string into ``python -``: Windows PowerShell pipes
stdin as ASCII by default, which mangles the Chinese path and produces a misleading
``ModuleNotFoundError: shopnavigator``.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.simulator.webshop_compat import install, missing_runtime  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--webshop-home", required=True, help="cloned WebShop repository")
    parser.add_argument("--query", default="red shoes", help="search keywords for the episode")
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

    try:
        env = WebAgentTextEnv(observation_mode="text", num_products=1000)
        env.reset()
        print("\nINSTRUCTION:", env.get_instruction_text())

        actions = env.get_available_actions()
        print("SEARCH BAR:", actions["has_search_bar"], "| CLICKABLES:", len(actions["clickables"]))

        observation, reward, done, info = env.step(f"search[{args.query}]")
        print(f"\nAFTER search[{args.query}] (reward={reward}, done={done}):")
        print(observation[:300].replace("\n", " "))
        if env.get_available_actions()["clickables"] == ["search"]:
            print("\nFAIL: the search returned no product links")
            return 1

        clickables = env.get_available_actions()["clickables"]
        product = next((name for name in clickables if name.isalnum() and len(name) == 10), None)
        if product is None:
            print("\nWARN: no product link found; stopping after the search step")
            return 0

        observation, reward, done, info = env.step(f"click[{product}]")
        print(f"\nAFTER click[{product}] (reward={reward}, done={done}):")
        print(observation[:300].replace("\n", " "))

        if "buy now" in env.get_available_actions()["clickables"]:
            observation, reward, done, info = env.step("click[buy now]")
            print(f"\nAFTER click[buy now]: reward={reward:.4f} done={done}")
            print("reward breakdown:", info)

        print("\nOK: environment is usable")
        return 0
    except Exception:
        traceback.print_exc()
        print("\nFAIL: environment raised an exception")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
