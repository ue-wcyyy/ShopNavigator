"""Tests for the WebShop compatibility shims — no WebShop checkout, Java or torch needed."""

from __future__ import annotations

import sys

from shopnavigator.simulator.webshop_bm25 import BM25Searcher
from shopnavigator.simulator.webshop_compat import install, install_torch_stub


def test_install_is_idempotent() -> None:
    install()
    install()
    assert "pyserini.search.lucene" in sys.modules


def test_pyserini_stub_matches_upstream_import() -> None:
    install()
    from pyserini.search.lucene import LuceneSearcher

    assert LuceneSearcher is BM25Searcher


def test_torch_stub_exposes_the_calls_upstream_makes() -> None:
    install_torch_stub()
    import torch

    assert callable(torch.load)
    assert callable(torch.zeros)
