"""Compare two L4 result files (the L5 reproducibility check).

    python scripts/compare_runs.py runs/v0.1/results.json runs/v0.1b/results.json

Timings are ignored; task set, success, reward, violations and the action sequence must match.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.evaluation.metrics import compare_runs  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", help="first results.json")
    parser.add_argument("second", help="second results.json")
    args = parser.parse_args(argv)

    first = json.loads(Path(args.first).read_text(encoding="utf-8"))
    second = json.loads(Path(args.second).read_text(encoding="utf-8"))
    diffs = compare_runs(first, second)
    if diffs:
        print(f"{len(diffs)} difference(s):")
        for diff in diffs:
            print(" -", diff)
        return 1
    tasks = first["summary"]["tasks"]
    print(f"identical: {tasks} tasks — same success, reward, violations, actions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
