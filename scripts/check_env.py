"""Check whether the WebShop environment is ready.

Run inside the ``webshop`` conda environment::

    python scripts/check_env.py --webshop-home "X:/webshop"

The upstream checkout lives outside this repository; pass ``--webshop-home`` or set
``SHOPNAV_WEBSHOP_HOME`` (see docs/env-setup.md). Exit code 0 means every required check passed.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

DATA_FILES = ("items_shuffle_1000.json", "items_ins_v2_1000.json", "items_human_ins.json")
MODULES = ("gym", "spacy", "selenium", "flask", "yaml")


def check(name: str, ok: bool, detail: str = "") -> int:
    """Print one check result and return 0 when it passed, 1 otherwise."""
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{' — ' + detail if detail else ''}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webshop-home",
        default=os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop"),
        help="path to the cloned WebShop repository",
    )
    args = parser.parse_args(argv)

    failures = 0
    home = Path(args.webshop_home).expanduser()

    version = ".".join(str(part) for part in sys.version_info[:3])
    supported = sys.version_info[:2] in {(3, 9), (3, 10), (3, 11), (3, 12)}
    failures += check("Python 3.9–3.12 (3.11 recommended)", supported, version)

    for module in MODULES:
        found = importlib.util.find_spec(module) is not None
        failures += check(f"import {module}", found, "" if found else "not installed")

    failures += check("WebShop checkout", home.is_dir(), str(home))
    if home.is_dir():
        for name in DATA_FILES:
            path = home / "data" / name
            size = f"{path.stat().st_size / 1e6:.1f} MB" if path.is_file() else "missing"
            failures += check(f"data/{name}", path.is_file(), size)

        documents = home / "search_engine" / "resources_1k" / "documents.jsonl"
        lines = 0
        if documents.is_file():
            lines = len(documents.read_text(encoding="utf-8").splitlines())
        failures += check(
            "search documents built",
            lines > 0,
            f"{lines} documents" if lines else "run scripts/build_index.py",
        )

    print()
    print("Java is not required (BM25 shim replaces the Lucene index).")
    if failures == 0:
        print("all checks passed")
    else:
        print(f"{failures} check(s) failed")
        print(f"python used: {sys.executable}")
        print(
            "hint: run these checks inside the webshop conda env (Python 3.11). "
            "If the prompt does not show (webshop), run `conda activate webshop`; "
            "if conda is not available in this shell, call the env's python.exe directly."
        )
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
