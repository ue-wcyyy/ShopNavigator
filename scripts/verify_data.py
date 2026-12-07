r"""Validate the three WebShop data files after download.

    python scripts/verify_data.py --data-dir D:/对话内容/webshop/data

Upstream's Google Drive links are dead (404 on 2026-12-07), so the files come from a third-party
mirror; this script checks they have the shape ``web_agent_site`` expects before anything is built
on them. Exit code 0 only when every check passes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

PRODUCT_KEYS = {"asin", "name", "pricing", "customization_options", "images", "category", "query"}
INSTRUCTION_KEYS = {"instruction", "instruction_attributes", "instruction_options"}


def check(name: str, ok: bool, detail: str = "") -> int:
    """Print one check result and return 0 when it passed, 1 otherwise."""
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{' — ' + detail if detail else ''}")
    return 0 if ok else 1


def load(path: Path) -> object:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, help="folder holding the three JSON files")
    args = parser.parse_args(argv)
    data = Path(args.data_dir).expanduser()

    failures = 0
    products: list[dict] | None = None
    attributes: dict | None = None
    human: dict | None = None

    path = data / "items_shuffle_1000.json"
    if path.is_file():
        loaded = load(path)
        products = loaded if isinstance(loaded, list) else None
        ok = bool(products)
        failures += check(path.name, ok, f"{len(products or [])} products")
        if products:
            missing = sorted(PRODUCT_KEYS - set(products[0]))
            failures += check("  product keys", not missing, ", ".join(missing) or "ok")
    else:
        failures += check(path.name, False, "missing")

    path = data / "items_ins_v2_1000.json"
    if path.is_file():
        loaded = load(path)
        attributes = loaded if isinstance(loaded, dict) else None
        ok = bool(attributes)
        failures += check(path.name, ok, f"{len(attributes or {})} entries")
        if attributes:
            sample = next(iter(attributes.values()))
            has_attrs = isinstance(sample, dict) and isinstance(sample.get("attributes"), list)
            failures += check("  attributes list", has_attrs)
    else:
        failures += check(path.name, False, "missing")

    path = data / "items_human_ins.json"
    if path.is_file():
        loaded = load(path)
        human = loaded if isinstance(loaded, dict) else None
        ok = bool(human)
        failures += check(path.name, ok, f"{len(human or {})} ASINs")
        if human:
            sample = next(iter(human.values()))
            shape_ok = isinstance(sample, list) and bool(sample)
            shape_ok = shape_ok and INSTRUCTION_KEYS <= set(sample[0])
            failures += check("  instruction records", shape_ok)
    else:
        failures += check(path.name, False, "missing")

    if products and human:
        asins = [product.get("asin") for product in products]
        with_instructions = sum(1 for asin in asins if asin in human)
        print(f"\n{with_instructions} of {len(asins)} products have human instructions")
        print("(expected to be small: the 1k sample is random, while the human instructions cover")
        print(" only the products annotated on MTurk. The default environment builds ~6910")
        print(" *synthetic* goals from the attributes file; pass human_goals=True to use these.)")

    print()
    print("data looks usable" if failures == 0 else f"{failures} check(s) failed")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
