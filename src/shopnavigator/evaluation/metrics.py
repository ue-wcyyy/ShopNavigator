"""Evaluation metrics.

Definitions live in ``docs/evaluation-plan.md``; keep this module the single implementation so the
report and the tests agree.
"""

from __future__ import annotations


def summarize(runs: list[dict]) -> dict:
    """Aggregate per-run results into the numbers reported for a system."""
    total = len(runs)
    if total == 0:
        return {"tasks": 0, "success_rate": 0.0, "mean_reward": 0.0, "mean_steps": 0.0}
    success = sum(1 for run in runs if run.get("success"))
    reward = sum(float(run.get("reward", 0.0)) for run in runs)
    steps = sum(len(run.get("steps", [])) for run in runs)
    summary = {
        "tasks": total,
        "success_rate": success / total,
        "mean_reward": reward / total,
        "mean_steps": steps / total,
    }
    # Second, independent verdict from the constraint checklist (same simulator state). Needed
    # because WebShop's option reward passes goal options as dict items and loses some matches --
    # e.g. a goal whose only flaw is that upstream scores r_option=0.5 while every constraint holds.
    if any(isinstance(run.get("verdict"), dict) for run in runs):
        satisfied = sum(
            1
            for run in runs
            if isinstance(run.get("verdict"), dict) and run["verdict"].get("ok")
        )
        summary["checklist_success_rate"] = satisfied / total
    return summary


def constraint_violations(goal: dict, info: dict | None) -> int:
    """Count unmet hard constraints from the simulator's reward breakdown."""
    if not info:
        return 0
    attributes = goal.get("attributes") or []
    options = goal.get("goal_options") or {}

    unmatched_attrs = len(attributes) - round(float(info.get("r_att", 0.0)) * len(attributes))
    unmatched_opts = 0
    if options:
        matched = round(float(info.get("r_option", 0.0)) * len(options))
        unmatched_opts = len(options) - matched
    price_fail = 0 if info.get("r_price", True) else 1
    return unmatched_attrs + unmatched_opts + price_fail


def compare_runs(first: dict, second: dict) -> list[str]:
    """Return differences between two L4 result files, ignoring timings."""
    first_runs = {run["task"]: run for run in first.get("runs", [])}
    second_runs = {run["task"]: run for run in second.get("runs", [])}
    diffs: list[str] = []
    if sorted(first_runs) != sorted(second_runs):
        diffs.append(f"different task sets: {sorted(first_runs)} vs {sorted(second_runs)}")
        return diffs
    for task in sorted(first_runs):
        left, right = first_runs[task], second_runs[task]
        for key in ("success", "reward", "violations"):
            if left.get(key) != right.get(key):
                diffs.append(f"task {task}: {key} {left.get(key)!r} != {right.get(key)!r}")
        left_actions = [step.get("action") for step in left.get("steps", [])]
        right_actions = [step.get("action") for step in right.get("steps", [])]
        if left_actions != right_actions:
            diffs.append(f"task {task}: actions {left_actions} != {right_actions}")
    return diffs
