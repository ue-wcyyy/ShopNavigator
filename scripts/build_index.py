"""Build WebShop search documents from the downloaded catalogue — no Java, no pyserini.

Mirrors upstream ``search_engine/convert_product_file_format.py``: it installs the BM25 stub, calls
upstream ``load_products`` and writes ``search_engine/resources_1k/documents.jsonl``, which
:class:`shopnavigator.simulator.webshop_bm25.BM25Searcher` then serves.

Usage::

    python scripts/build_index.py --webshop-home "D:\\对话内容\\webshop"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shopnavigator.simulator.webshop_compat import install  # noqa: E402


def build_document(product: dict) -> dict:
    """Reproduce upstream's document fields: ``id``, ``contents`` (lowercased), ``product``."""
    option_texts = [
        f"{name}: {', '.join(values)}" for name, values in product.get("options", {}).items()
    ]
    contents = " ".join(
        [
            product["Title"],
            product["Description"],
            product["BulletPoints"][0],
            ", and ".join(option_texts),
        ]
    ).lower()
    return {"id": product["asin"], "contents": contents, "product": product}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--webshop-home", required=True, help="cloned WebShop repository")
    parser.add_argument(
        "--out",
        default=None,
        help="output directory (default: <home>/search_engine/resources_1k)",
    )
    args = parser.parse_args(argv)

    home = Path(args.webshop_home).expanduser().resolve()
    if not (home / "web_agent_site").is_dir():
        parser.error(f"{home} does not look like a WebShop checkout")

    sys.path.insert(0, str(home))
    install()

    from web_agent_site.engine.engine import load_products
    from web_agent_site.utils import DEFAULT_FILE_PATH

    products, *_ = load_products(filepath=DEFAULT_FILE_PATH)
    documents = [build_document(product) for product in products]

    out = Path(args.out) if args.out else home / "search_engine" / "resources_1k"
    out.mkdir(parents=True, exist_ok=True)
    target = out / "documents.jsonl"
    with target.open("w", encoding="utf-8") as handle:
        for document in documents:
            handle.write(json.dumps(document) + "\n")

    print(f"wrote {len(documents)} documents to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
