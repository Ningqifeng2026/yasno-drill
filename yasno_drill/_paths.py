# -*- coding: utf-8 -*-
"""本地开发布局下的「兄弟仓库」路径补丁。

Yasno Drill 的释义与语料都是**可选**依赖：
- `yasno_reader` 在独立仓库 F:\\yasno-reader（旧布局在 F:\\live-subtitle）
- `yasno_corpus` 在 F:\\yasno-corpus

如果这些包已经 `pip install`，直接 import 即可；否则当本仓库与它们并排放置时，
把兄弟目录临时加进 `sys.path` 就能直接用（无需安装）。
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from typing import Tuple

SIBLING_REPOS: Tuple[str, ...] = ("yasno-corpus", "yasno-reader", "live-subtitle")

@lru_cache(maxsize=1)
def sibling_roots() -> Tuple[str, ...]:
    """返回仓库同级父目录下真实存在的兄弟仓库路径（可能为空元组）。"""
    here = os.path.dirname(os.path.abspath(__file__))          # ...\yasno-drill\yasno_drill
    root = os.path.dirname(here)                               # ...\yasno-drill
    parent = os.path.dirname(root)                             # ...\
    found = []
    for name in SIBLING_REPOS:
        p = os.path.join(parent, name)
        if os.path.isdir(p) and p not in sys.path:
            found.append(p)
    return tuple(found)

def add_sibling_paths() -> Tuple[str, ...]:
    """把存在的兄弟仓库目录加入 `sys.path`（幂等），返回新增的路径。"""
    added = []
    for p in sibling_roots():
        if p not in sys.path:
            sys.path.insert(0, p)
            added.append(p)
    return tuple(added)
