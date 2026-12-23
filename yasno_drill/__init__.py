# -*- coding: utf-8 -*-
"""Yasno Drill — 俄语词形填空 & 词库专项练习生成器。

把俄语句子变成「括号里的词该用哪种形式」的练习题：
去掉目标词留空，提示原形（+ 可选中文释义），答案就是原句里的词形，
并附带格 / 数 / 时态 / 人称的中文解析。可导出离线 HTML 测验页、Anki 友好 TSV 或 JSON。

0.2.0 起新增词库专项练习（需要可选的 `yasno_corpus`，`--source lexicon`）：
重音填空（重音在第几个元音）、体对应（未完成体 ↔ 完成体）、例句挖空（例句里的变格 / 变位词形）。
0.3.0 起词库专项再增三类形态题：名词变格（格 + 数）、形容词比较级、形容词短尾；
`Question.accepted` 支持等价答案（如比较级 красивей / 短尾变体）。
0.5.0 起增动词两类：动词变位（现在时 / 将来时，6 个人称 / 数槽位，按体貌选时态）与
动词过去时（阳性 / 阴性 / 中性 / 复数，带词形变体 accepted）。
0.6.0 起 `--source lexicon` 支持 `--lexicon FILE` 自定义词库 TSV（`load_lexicon_tsv`），
不装 `yasno-corpus` 也能出题。

快速开始::

    from yasno_drill import build_questions, SAMPLE_SENTENCES, check_answer, to_html

    qs = build_questions(SAMPLE_SENTENCES, count=5, seed=42)
    print(qs[0].prompt, "|", qs[0].cue)
    print(check_answer(qs[0], qs[0].word))   # True
    open("drill.html", "w", encoding="utf-8").write(to_html(qs))

    from yasno_drill import build_lexicon_questions
    lex_qs = build_lexicon_questions(count=12, seed=7)   # 八类题：重音 / 体 / 挖空 / 变格 / 比较级 / 短尾 / 变位 / 过去时

命令行::

    python -m yasno_drill generate --source builtin --count 10
    python -m yasno_drill generate --source lexicon --kinds decl,comp,short --count 20 --out forms.html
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
from .lexicon import (
    LEX_KINDS,
    build_lexicon_questions,
    lexicon_available,
    lexicon_info,
    lexicon_pool,
    load_lexicon_tsv,
    verb_conjugation_forms,
    verb_past_forms,
)
from .render import render, to_html, to_json, to_tsv

__version__ = "0.6.0"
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
    "LEX_KINDS",
    "build_lexicon_questions",
    "lexicon_available",
    "lexicon_info",
    "lexicon_pool",
    "load_lexicon_tsv",
    "verb_conjugation_forms",
    "verb_past_forms",
]
