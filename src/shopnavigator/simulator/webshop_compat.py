"""Compatibility shims so upstream WebShop runs on a plain ``pip install``.

``web_agent_site`` imports two things a normal Windows machine does not have:

* ``pyserini`` — a Java/Lucene stack, replaced by
  :class:`~shopnavigator.simulator.webshop_bm25.BM25Searcher`
* ``torch`` — imported unconditionally by ``web_agent_text_env`` but used only by ``get_image()``,
  which our text-mode agent never calls

Import this module and call :func:`install` **before** importing ``web_agent_site``::

    from shopnavigator.simulator.webshop_compat import install
    install()
    from web_agent_site.envs import WebAgentTextEnv
"""

from __future__ import annotations

import sys
import importlib.util
import sys
import types

from shopnavigator.simulator.webshop_bm25 import BM25Searcher, install_pyserini_stub

__all__ = [
    "BM25Searcher",
    "install",
    "install_pyserini_stub",
    "install_torch_stub",
    "missing_runtime",
]

RUNTIME_MODULES = ("gym", "spacy", "selenium", "flask")


def missing_runtime() -> list[str]:
    """Return the WebShop runtime modules this interpreter cannot import (cheap check)."""
    return [name for name in RUNTIME_MODULES if importlib.util.find_spec(name) is None]


def install_torch_stub() -> None:
    """Register a minimal ``torch`` when the real package is absent (idempotent)."""
    if "torch" in sys.modules:
        return
    try:
        import torch  # noqa: F401  # the real package always wins
    except ImportError:
        pass
    else:
        return

    module = types.ModuleType("torch")

    def _unavailable(*args: object, **kwargs: object) -> None:
        raise RuntimeError("torch is not installed; WebShop image features are disabled")

    module.load = _unavailable  # type: ignore[attr-defined]
    module.zeros = _unavailable  # type: ignore[attr-defined]
    sys.modules["torch"] = module


def install() -> None:
    """Install every shim; call this before importing ``web_agent_site``."""
    install_pyserini_stub()
    install_torch_stub()
