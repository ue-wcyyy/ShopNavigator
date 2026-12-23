"""Replay one recorded task run and compare it with the recorded reward.

    python scripts/replay_run.py --webshop-home "X:/webshop" \
        --results runs/v0.2/results.json --task 327

Exits 0 only when the replayed reward matches the recorded reward.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.simulator.store import Store  # noqa: E402
from shopnavigator.simulator.webshop_compat import install, missing_runtime  # noqa: E402
from shopnavigator.tracing import replay  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webshop-home",
        default=os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop"),
        help="cloned WebShop repository",
    )
    parser.add_argument("--results", required=True, help="results.json written by the runner")
    parser.add_argument("--task", type=int, required=True, help="goal index (the 'task' field)")
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.results).read_text(encoding="utf-8"))
    run = next((item for item in payload.get("runs", []) if item.get("task") == args.task), None)
    if run is None:
        print(f"no run for task {args.task} in {args.results}")
        return 2

    home = Path(args.webshop_home).expanduser().resolve()
    if not (home / "web_agent_site").is_dir():
        parser.error(f"{home} does not look like a WebShop checkout")
    sys.path.insert(0, str(home))
    install()
    if missing_runtime():
        print("missing runtime modules:", ", ".join(missing_runtime()))
        print("fix:  conda activate webshop   then rerun this script")
        return 2

    from web_agent_site.envs import WebAgentTextEnv

    env = WebAgentTextEnv(observation_mode="text", num_products=1000)
    store = Store(env)
    outcome = replay(store, run)

    print(
        f"task {args.task}: recorded reward={run.get('reward')}  "
        f"replayed reward={outcome['reward']}"
    )
    ok = outcome["reward"] == float(run.get("reward", 0.0))
    ok = ok and outcome["done"] == bool(run.get("done"))
    print("replay matches the trace" if ok else "REPLAY MISMATCH — the trace is not reproducible")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
