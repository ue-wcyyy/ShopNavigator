"""Action space definitions and validation.

The closed set of actions the agent may issue. ``Store`` executes exactly these names, and
``configs/default.yaml`` (``simulator.navigation_whitelist``) must list the same ones.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Action:
    """A single environment action, e.g. ``search(query="...")``."""

    name: str
    args: dict[str, str]


ALLOWED_ACTIONS: tuple[str, ...] = (
    "search",
    "open_product",
    "select_option",
    "add_to_cart",
    "back_to_search",
    "go_back",
    "next_page",
)

# Required argument per action; actions not listed take no arguments.
REQUIRED_ARG: dict[str, str] = {
    "search": "query",
    "open_product": "asin",
    "select_option": "value",
}


def validate(action: Action) -> None:
    """Raise ``ValueError`` if ``action`` is not permitted or its arguments are malformed."""
    if action.name not in ALLOWED_ACTIONS:
        raise ValueError(f"action {action.name!r} is not allowed; use one of {ALLOWED_ACTIONS}")

    required = REQUIRED_ARG.get(action.name)
    expected = {required} if required else set()
    if set(action.args) != expected:
        raise ValueError(
            f"{action.name} takes arguments {sorted(expected)}, got {sorted(action.args)}"
        )
    if required and not str(action.args[required]).strip():
        raise ValueError(f"{action.name}: argument {required!r} must not be empty")
