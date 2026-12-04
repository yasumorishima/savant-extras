"""LEADERBOARD_RESEARCH.md lists the URL each function sends; keep it true.

The February 2026 version described parameters the code had stopped using
months earlier. The URL block is now checked against every module's
``_BASE_URL``.
"""

import importlib
import pkgutil
import re
from pathlib import Path

import savant_extras

DOC = Path(__file__).resolve().parent.parent / "LEADERBOARD_RESEARCH.md"


def _code_urls():
    out = {}
    for info in pkgutil.iter_modules(savant_extras.__path__):
        if info.name.startswith("_"):
            continue
        url = getattr(importlib.import_module(f"savant_extras.{info.name}"), "_BASE_URL", None)
        if url:
            out[info.name] = url
    return out


def _doc_urls():
    text = DOC.read_text(encoding="utf-8")
    block = re.search(r"<!-- urls:start -->\s*```\n(.*?)```\s*<!-- urls:end -->", text, re.S).group(1)
    lines = [l for l in block.splitlines() if l.strip()]
    return {name: url.strip() for name, url in zip(lines[::2], lines[1::2])}


def test_research_doc_lists_the_urls_the_code_sends():
    assert _doc_urls() == _code_urls()
