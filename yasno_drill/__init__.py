# -*- coding: utf-8 -*-
"""Yasno Drill — 俄语词形填空练习生成器。

把俄语句子变成「括号里的词该用哪种形式」的练习题：
去掉目标词留空，提示原形（+ 可选中文释义），答案就是原句里的词形，
并附带格 / 数 / 时态 / 人称的中文解析。可导出离线 HTML 测验页、Anki 友好 TSV 或 JSON。

快速开始::

    from yasno_drill import build_questions, SAMPLE_SENTENCES, check_answer, to_html

    qs = build_questions(SAMPLE_SENTENCES, count=5, seed=42)
    print(qs[0].prompt, "|", qs[0].cue)
    print(check_answer(qs[0], qs[0].word))   # True
    open("drill.html", "w", encoding="utf-8").write(to_html(qs))

命令行::

    python -m yasno_drill generate --source builtin --count 10
    python -m yasno_drill info
"""

from .generator import (
    DEFAULT_POS,
    SAMPLE_SENTENCES,
    Question,
    build_questions,
    check_answer,
    normalize_answer,
    sentences_from_corpus,
    sentences_from_text,
)
from .gloss import gloss_for
from .render import render, to_html, to_json, to_tsv

__version__ = "0.1.0"
__all__ = [
    "__version__",
    "DEFAULT_POS",
    "SAMPLE_SENTENCES",
    "Question",
    "build_questions",
    "check_answer",
    "normalize_answer",
    "sentences_from_corpus",
    "sentences_from_text",
    "gloss_for",
    "render",
    "to_html",
    "to_json",
    "to_tsv",
]
