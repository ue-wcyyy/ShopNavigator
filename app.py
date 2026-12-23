"""UI entry point.

Run with::

    pip install streamlit
    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.ui.app import render  # noqa: E402


def main() -> None:
    """Start the ShopNavigator UI."""
    render()


if __name__ == "__main__":
    main()
