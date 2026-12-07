"""Tests for the pure-Python search shim: no WebShop checkout, Java or network needed."""

from __future__ import annotations

import json
from pathlib import Path

from shopnavigator.simulator.webshop_bm25 import BM25Searcher, install_pyserini_stub


def _make_index(tmp_path: Path) -> Path:
    """Write three documents next to a fake ``indexes_1k`` directory."""
    documents = [
        {"id": "A1", "contents": "red running shoes lightweight", "product": {}},
        {"id": "A2", "contents": "blue office chair ergonomic", "product": {}},
        {"id": "A3", "contents": "red leather wallet", "product": {}},
    ]
    resources = tmp_path / "resources_1k"
    resources.mkdir()
    (resources / "documents.jsonl").write_text(
        "\n".join(json.dumps(document) for document in documents) + "\n",
        encoding="utf-8",
    )
    return tmp_path / "indexes_1k"


def test_search_ranks_the_matching_document_first(tmp_path: Path) -> None:
    searcher = BM25Searcher(_make_index(tmp_path))
    hits = searcher.search("red shoes", k=3)
    assert len(hits) == 3
    assert json.loads(searcher.doc(hits[0].docid).raw())["id"] == "A1"
    assert hits[0].score > hits[1].score


def test_query_matches_only_the_relevant_document(tmp_path: Path) -> None:
    searcher = BM25Searcher(_make_index(tmp_path))
    hits = searcher.search("chair", k=3)
    assert json.loads(searcher.doc(hits[0].docid).raw())["id"] == "A2"


def test_search_respects_k(tmp_path: Path) -> None:
    searcher = BM25Searcher(_make_index(tmp_path))
    assert len(searcher.search("red", k=2)) == 2


def test_stub_satisfies_upstream_import_style() -> None:
    install_pyserini_stub()
    from pyserini.search.lucene import LuceneSearcher

    assert LuceneSearcher is BM25Searcher
