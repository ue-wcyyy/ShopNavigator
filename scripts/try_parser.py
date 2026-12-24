"""Try the goal parser on Aakash's test inputs and one real WebShop goal.

    python scripts/try_parser.py
    python scripts/try_parser.py "Find me ... price lower than 50.00 dollars"
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.constraints.parser import parse_goal  # noqa: E402

# The first four strings are the ones in tests/test_parser.py (Aakash's tests).
EXAMPLES = [
    "Find me candles with soy wax, and price lower than 50.00 dollars",
    "Find me furniture sets for living room with color: brown | beige, "
    "and item shape: rectangular, and size: 21 in x 35 in, "
    "and price lower than 60.00 dollars",
    "Find me pendants with glass shade, clear glass with color: funnel-black, "
    "and price lower than 110.00 dollars",
    "Find me women's pumps with color: nude, and size: 8.5",
    # a real WebShop goal (seed 42, task 327) to show what is still missing
    "Find me wash cold, machine wash women's suiting & blazers with button closure, "
    "polyester spandex, long sleeve with color: orange, and size: xx-large, "
    "and price lower than 80.00 dollars",
]


def show(text: str) -> None:
    checklist = parse_goal(text)
    print("goal   :", text)
    print("budget :", checklist.budget)
    print("options:", checklist.required)
    print("attrs  :", getattr(checklist, "attributes", "<not a field yet>"))
    print("type   :", getattr(checklist, "product_type", "<not a field yet>"))
    print("missing:", checklist.missing)
    print("desc   :", checklist.description)
    print("-" * 78)


def main() -> None:
    texts = sys.argv[1:] or EXAMPLES
    for text in texts:
        show(text)


if __name__ == "__main__":
    main()
