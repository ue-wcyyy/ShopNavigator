"""Configuration loading: committed YAML + ``SHOPNAV_*`` environment overrides.

Every run must have explicit caps: ``max_steps`` and ``timeout_seconds`` must be positive, and the
navigation whitelist must equal :data:`shopnavigator.simulator.actions.ALLOWED_ACTIONS` so a drift
between the code and the config fails loudly instead of widening the action space.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from shopnavigator.simulator.actions import ALLOWED_ACTIONS

try:  # PyYAML is in requirements-webshop.txt and the dev extras
    import yaml
except ImportError:  # pragma: no cover - only on a machine missing PyYAML
    yaml = None

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "configs" / "default.yaml"


@dataclass(frozen=True)
class Settings:
    """Validated runtime settings used by the runner and the UI."""

    max_steps: int
    timeout_seconds: float
    policy: str
    max_usd_per_task: float
    max_usd_per_run: float
    navigation_whitelist: tuple[str, ...]


def _size(value: object, name: str, kind: type[int] | type[float]) -> int | float:
    try:
        number = kind(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"config missing or invalid: {name}") from exc
    if number <= 0:
        raise ValueError(f"{name} must be positive, got {number}")
    return number


def load_settings(path: str | Path | None = None) -> Settings:
    """Load and validate settings from ``path`` (default: ``configs/default.yaml``)."""
    if yaml is None:
        raise RuntimeError(
            "PyYAML is required to read configs/default.yaml; install it with "
            "``pip install pyyaml`` (it is in requirements-webshop.txt)"
        )

    source = Path(path) if path else DEFAULT_PATH
    raw = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
    app = raw.get("app") or {}
    agent = raw.get("agent") or {}
    simulator = raw.get("simulator") or {}
    budget = raw.get("budget") or {}

    max_steps = int(_size(app.get("max_steps"), "app.max_steps", int))
    timeout_seconds = float(_size(app.get("timeout_seconds"), "app.timeout_seconds", float))
    policy = str(agent.get("policy") or "")
    whitelist = tuple(simulator.get("navigation_whitelist") or ())

    if os.environ.get("SHOPNAV_MAX_STEPS"):
        max_steps = int(_size(os.environ["SHOPNAV_MAX_STEPS"], "SHOPNAV_MAX_STEPS", int))
    if os.environ.get("SHOPNAV_TIMEOUT_SECONDS"):
        timeout_seconds = float(
            _size(os.environ["SHOPNAV_TIMEOUT_SECONDS"], "SHOPNAV_TIMEOUT_SECONDS", float)
        )
    if os.environ.get("SHOPNAV_POLICY"):
        policy = os.environ["SHOPNAV_POLICY"]

    if policy not in ("reactive", "constraint_aware"):
        raise ValueError(f"agent.policy must be reactive or constraint_aware, got {policy!r}")
    if whitelist != ALLOWED_ACTIONS:
        raise ValueError(
            "simulator.navigation_whitelist must equal ALLOWED_ACTIONS: "
            f"{whitelist} != {ALLOWED_ACTIONS}"
        )

    return Settings(
        max_steps=max_steps,
        timeout_seconds=timeout_seconds,
        policy=policy,
        max_usd_per_task=float(budget.get("max_usd_per_task") or 0.0),
        max_usd_per_run=float(budget.get("max_usd_per_run") or 0.0),
        navigation_whitelist=whitelist,
    )
