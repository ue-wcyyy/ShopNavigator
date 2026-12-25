"""Batch evaluation runner (L4).

    python scripts/run_baseline.py --webshop-home "X:/webshop" --goals 10 --seed 42

Runs the reactive baseline over N goals picked deterministically by seed (or over an explicit task
list passed with ``--tasks``) and writes ``<out>/results.json`` plus a printed summary table.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

from shopnavigator.agent.goal_source import goal_from_text
from shopnavigator.agent.policy import ConstraintAwarePolicy, ReactivePolicy
from shopnavigator.config import load_settings
from shopnavigator.evaluation.metrics import constraint_violations, summarize
from shopnavigator.simulator.store import Store
from shopnavigator.simulator.webshop_compat import install, missing_runtime
from shopnavigator.tracing import save_trace

POLICIES = {"reactive": ReactivePolicy, "constraint_aware": ConstraintAwarePolicy}


def _policy_goal(store_goal: dict, source: str) -> dict:
    """Return the goal handed to the policy: simulator fields or parser output only."""
    if source == "text":
        return goal_from_text(str(store_goal.get("instruction_text") or ""))
    return store_goal


def _load_indices(args: argparse.Namespace, total: int) -> list[int]:
    if args.tasks:
        tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
        return [int(task["goal_index"]) for task in tasks]
    indices = list(range(total))
    random.Random(args.seed).shuffle(indices)
    return indices[: min(args.goals, total)]


def _print_row(position: int, result: dict) -> None:
    goal = str(result.get("goal", ""))[:60]
    print(
        f"{position:>3}  {goal:<60} {result['reward']:>7.4f} "
        f"{str(result['success']):>8} {len(result['steps']):>6}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webshop-home",
        default=os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop"),
        help="cloned WebShop repository",
    )
    parser.add_argument("--goals", type=int, default=10, help="number of goals to sample")
    parser.add_argument("--seed", type=int, default=42, help="sampling seed")
    parser.add_argument("--policy", default="reactive", choices=sorted(POLICIES))
    parser.add_argument(
        "--tasks",
        default=None,
        help="explicit task list JSON (items with goal_index); overrides --goals",
    )
    parser.add_argument(
        "--config", default=None, help="settings file (default configs/default.yaml)"
    )
    parser.add_argument("--max-steps", type=int, default=None, help="override app.max_steps")
    parser.add_argument(
        "--timeout-seconds", type=float, default=None, help="override app.timeout_seconds"
    )
    parser.add_argument(
        "--goal-source",
        choices=("structured", "text"),
        default="structured",
        help=(
            "structured: simulator goal fields (upper bound); "
            "text: parse instruction_text only (needs parser part 2 for a full checklist)"
        ),
    )
    parser.add_argument("--out", default="runs/v0.1", help="output directory")
    args = parser.parse_args(argv)

    settings = load_settings(args.config)
    max_steps = args.max_steps if args.max_steps is not None else settings.max_steps
    timeout_seconds = (
        args.timeout_seconds if args.timeout_seconds is not None else settings.timeout_seconds
    )
    if max_steps <= 0:
        parser.error("--max-steps must be positive")
    if timeout_seconds <= 0:
        parser.error("--timeout-seconds must be positive")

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
    if args.policy == "constraint_aware":
        policy = ConstraintAwarePolicy(
            max_steps=max_steps,
            timeout_seconds=timeout_seconds,
        )
    else:
        policy = ReactivePolicy()
    indices = _load_indices(args, len(env.server.goals))

    print(
        f"policy={args.policy}  tasks={len(indices)}  seed={args.seed}  "
        f"max_steps={max_steps}  timeout={timeout_seconds:g}s  goal_source={args.goal_source}"
    )
    print(f"{'#':>3}  {'goal':<60} {'reward':>7} {'success':>8} {'steps':>6}")

    runs: list[dict] = []
    started = time.perf_counter()
    for position, index in enumerate(indices, 1):
        store.reset(goal_index=index)
        store_goal = store.goal()
        goal = _policy_goal(store_goal, args.goal_source)
        t0 = time.perf_counter()
        result = policy.run(store, goal)
        result["task"] = index
        result["goal"] = store_goal.get("instruction_text", "")
        result["goal_source"] = args.goal_source
        result["seconds"] = round(time.perf_counter() - t0, 2)
        result["violations"] = constraint_violations(store_goal, result.get("reward_info"))
        runs.append(result)
        _print_row(position, result)
    elapsed = round(time.perf_counter() - started, 2)

    summary = summarize(runs)
    summary["total_seconds"] = elapsed
    summary["violations"] = sum(run["violations"] for run in runs)
    summary["goal_source"] = args.goal_source

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    target = out / "results.json"
    target.write_text(
        json.dumps({"summary": summary, "runs": runs}, indent=2), encoding="utf-8"
    )
    for run in runs:
        save_trace(out / "traces" / f"task-{run['task']}.json", run)

    print("\n" + "=" * 70)
    print(
        f"tasks={summary['tasks']}  success={summary['success_rate']:.1%}  "
        f"mean_reward={summary['mean_reward']:.4f}  mean_steps={summary['mean_steps']:.2f}  "
        f"violations={summary['violations']}  seconds={elapsed}"
    )
    if "checklist_success_rate" in summary:
        print(
            f"checklist_success={summary['checklist_success_rate']:.1%}  "
            "(our hard-constraint verdict on the same simulator state)"
        )
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
