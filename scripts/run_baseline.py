"""Run the L4 baseline batch without installing the package.

    python scripts/run_baseline.py --webshop-home "X:/webshop" --goals 10 --seed 42
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.evaluation.runner import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
