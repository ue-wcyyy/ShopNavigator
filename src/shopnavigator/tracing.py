"""Structured run traces and replay.

One run = one task attempt. A trace holds the goal, every action with its arguments and result
flags, the final reward and the constraint verdict — enough to replay the run and to classify a
failure. The runner writes one JSON file per task under ``<out>/traces/``.
"""

from __future__ import annotations

import json
from pathlib import Path


def save_trace(path: str | Path, run: dict) -> Path:
    """Write one run to ``path`` as UTF-8 JSON."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def load_trace(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def replay(store: object, run: dict) -> dict:
    """Re-execute a recorded run on a fresh store and return its outcome.

    ``run["task"]`` is the goal index the run was created from; the store is reset to it and every
    recorded action is issued in order. The returned ``reward`` and ``done`` come from the replay,
    so they can be compared with the recorded values.
    """
    store.reset(goal_index=int(run["task"]))
    reward = 0.0
    done = False
    for step in run.get("steps", []):
        name = step.get("action")
        arg = str(step.get("arg", ""))
        if name == "search":
            store.search(arg)
        elif name == "open_product":
            store.open_product(arg)
        elif name == "select_option":
            store.select_option(arg.split("=", 1)[-1])
        elif name == "add_to_cart":
            snap = store.add_to_cart()
            reward, done = float(snap.reward), bool(snap.done)
        elif name == "go_back":
            store.go_back()
        elif name == "next_page":
            store.next_page()
        else:
            raise ValueError(f"unknown action in trace: {name!r}")
    return {"reward": reward, "done": done, "steps": len(run.get("steps", []))}
