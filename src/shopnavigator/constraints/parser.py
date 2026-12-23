"""Goal parsing: natural-language instruction -> structured constraint checklist.

First pass: price limit and labelled options ("color: navy"). The free-text description is kept
as-is; splitting it into product type and required properties is the next step. A missing budget is
never guessed: it is listed in ``missing``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ", and price lower than 50.00 dollars"
_PRICE = re.compile(r",?\s*(?:and\s+)?price lower than \$?(\d+(?:\.\d+)?)(?:\s*dollars)?\.?")
# The "with" that starts the options: the one directly before "<label>: ", not "with soy wax".
_OPTIONS_START = re.compile(r"\s+with (?=(?:(?!\bwith\b)[a-z ])+: )")
# The separator between two options: ", and <label>: "
_NEXT_OPTION = re.compile(r",\s*and (?=[a-z ]+: )")


@dataclass
class Checklist:
    """Structured, user-visible constraints extracted from a shopping goal."""

    budget: float | None = None
    required: dict[str, str] = field(default_factory=dict)
    preferred: dict[str, str] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    description: str = ""


def parse_goal(goal: str) -> Checklist:
    """Parse ``goal`` into a checklist; list unresolved fields in ``missing``."""
    text = " ".join(goal.lower().split())
    result = Checklist()

    price = _PRICE.search(text)
    if price:
        result.budget = float(price.group(1))
        text = text[: price.start()] + text[price.end() :]
    else:
        result.missing.append("budget")

    description, *options = _OPTIONS_START.split(text, maxsplit=1)
    if options:
        for part in _NEXT_OPTION.split(options[0]):
            label, value = part.split(": ", 1)
            result.required[label.strip()] = value.strip(" ,.")

    result.description = description.removeprefix("find me ").strip(" ,.")
    return result
