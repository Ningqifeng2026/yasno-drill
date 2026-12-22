# -*- coding: utf-8 -*-
"""可选的「中文释义」来源。

优先级：
1. `yasno_reader` 的内置词典（如果安装了，`get_dictionary().lookup(lemma)` -> zh）；
2. `yasno_corpus` 的术语 / 专名 / 外来词 / 详细词库（如果安装了）。
两者都没有时返回空串——**练习生成不依赖它们**，只是题目里少一个中文提示。
"""

from __future__ import annotations

from functools import lru_cache

from ._paths import add_sibling_paths

CORPUS_LOOKUPS = ("lookup_term", "lookup_name", "lookup_loanword", "lookup_lexicon")


@lru_cache(maxsize=1)
def _reader_dict():
    try:
        add_sibling_paths()
        from yasno_reader import get_dictionary  # type: ignore

        return get_dictionary()
    except Exception:
        return None


@lru_cache(maxsize=1)
def _corpus():
    try:
        add_sibling_paths()
        from yasno_corpus import get_corpus  # type: ignore

        return get_corpus()
    except Exception:
        return None


@lru_cache(maxsize=8192)
def gloss_for(lemma: str) -> str:
    """返回某个词原形的中文释义；没有就返回 ""。"""
    lemma = (lemma or "").strip()
    if not lemma:
        return ""
    d = _reader_dict()
    if d is not None:
        try:
            row = d.lookup(lemma)
            if row and row.get("zh"):
                return str(row["zh"]).strip()
        except Exception:
            pass
    c = _corpus()
    if c is not None:
        for name in CORPUS_LOOKUPS:
            try:
                row = getattr(c, name)(lemma)
            except Exception:
                row = None
            if row and row.get("zh"):
                return str(row["zh"]).strip()
    return ""


def gloss_sources() -> dict:
    """告诉调用方当前有哪些释义来源可用（给 `info` 子命令用）。"""
    return {
        "yasno_reader": _reader_dict() is not None,
        "yasno_corpus": _corpus() is not None,
    }
