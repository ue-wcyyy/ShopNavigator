"""Pure-Python stand-in for WebShop's pyserini/Lucene search engine.

Why this exists: upstream ``web_agent_site/engine/engine.py`` does
``from pyserini.search.lucene import LuceneSearcher`` at import time, so on a machine without Java
and without pyserini **nothing** in the package can be imported. pyserini 0.17 also drags in
``nmslib``, which ships no Windows wheels.

What it does: registers a stub ``pyserini.search.lucene`` module in ``sys.modules`` *before*
upstream is imported, and serves the same ``search(query, k)`` / ``doc(docid).raw()`` interface from
``search_engine/resources_1k/documents.jsonl`` using BM25 (k1=1.5, b=0.75, no stemming).

Deviation from upstream: retrieval is BM25 over the same documents instead of a Lucene index with an
English analyzer. The action space, observations and reward all stay upstream. Recorded in
``docs/limitations.md``.
"""

from __future__ import annotations

import json
import math
import re
import sys
import types
from collections import Counter
from pathlib import Path

K1 = 1.5
B = 0.75
TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase and split into alphanumeric tokens."""
    return TOKEN_RE.findall(text.lower())


class _Hit:
    """One search result, matching the two attributes upstream reads from a pyserini hit."""

    __slots__ = ("docid", "score")

    def __init__(self, docid: str, score: float) -> None:
        self.docid = docid
        self.score = score


class _Document:
    """Wraps the raw JSON line so ``.raw()`` behaves like pyserini's document object."""

    __slots__ = ("_raw",)

    def __init__(self, raw: str) -> None:
        self._raw = raw

    def raw(self) -> str:
        return self._raw


def documents_path(index_dir: str | Path) -> Path:
    """Map an ``indexes_*`` directory to the ``resources_*`` documents file next to it."""
    index = Path(index_dir)
    candidates = [
        index.parent / index.name.replace("indexes", "resources") / "documents.jsonl",
        index / "documents.jsonl",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"no documents.jsonl for {index}; run scripts/build_index.py --webshop-home <path> first"
    )


class BM25Searcher:
    """Minimal drop-in for ``pyserini.search.lucene.LuceneSearcher``."""

    def __init__(self, index_dir: str | Path) -> None:
        path = documents_path(index_dir)
        self._raw = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self._tokens = [tokenize(json.loads(line)["contents"]) for line in self._raw]
        self._avgdl = sum(len(tokens) for tokens in self._tokens) / max(len(self._tokens), 1)
        document_freq: Counter[str] = Counter()
        for tokens in self._tokens:
            document_freq.update(set(tokens))
        total = len(self._tokens)
        self._idf = {
            term: math.log(1 + (total - freq + 0.5) / (freq + 0.5))
            for term, freq in document_freq.items()
        }

    def __len__(self) -> int:
        return len(self._raw)

    def search(self, query: str, k: int = 50) -> list[_Hit]:
        """Return the ``k`` best-scoring documents, lowest index first on ties."""
        terms = tokenize(query)
        scores = [self._score(tokens, terms) for tokens in self._tokens]
        order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k]
        return [_Hit(str(i), scores[i]) for i in order]

    def doc(self, docid: str) -> _Document:
        return _Document(self._raw[int(docid)])

    def _score(self, tokens: list[str], terms: list[str]) -> float:
        if not tokens:
            return 0.0
        term_freq = Counter(tokens)
        length = len(tokens)
        score = 0.0
        for term in terms:
            freq = term_freq.get(term)
            if not freq:
                continue
            norm = K1 * (1 - B + B * length / self._avgdl)
            score += self._idf.get(term, 0.0) * freq * (K1 + 1) / (freq + norm)
        return score


def install_pyserini_stub() -> None:
    """Register the stub module (idempotent, safe to call before importing upstream)."""
    if "pyserini.search.lucene" in sys.modules:
        return
    pyserini = types.ModuleType("pyserini")
    search = types.ModuleType("pyserini.search")
    lucene = types.ModuleType("pyserini.search.lucene")
    lucene.LuceneSearcher = BM25Searcher  # type: ignore[attr-defined]
    search.lucene = lucene  # type: ignore[attr-defined]
    pyserini.search = search  # type: ignore[attr-defined]
    for name, module in (
        ("pyserini", pyserini),
        ("pyserini.search", search),
        ("pyserini.search.lucene", lucene),
    ):
        module.__path__ = []  # type: ignore[attr-defined]
        sys.modules[name] = module
