# -*- coding: utf-8 -*-
"""基于 `yasno_corpus` 详细词库（lexicon.tsv）的专项练习。

三种题型（`Question.kind`）：

- ``stress``：重音填空 —— 给出不带重音的词，回答重音落在第几个元音上（1 起，从左到右）；
  反馈里展示带组合重音符（U+0301）的标准重音词形。
- ``aspect``：体对应 —— 给出未完成体 / 完成体动词，写出对应的完成体 / 未完成体。
- ``cloze``：例句挖空 —— 把词库例句里变格 / 变位后的目标词挖掉，按原形 + 释义填回
  （例句里正好是原形的跳过，太简单）。

词库来自可选依赖 `yasno_corpus`（``pip install yasno-corpus``，或把 `yasno-corpus`
仓库与本仓库并排放置，`_paths.add_sibling_paths()` 会自动发现）。没有它时
`lexicon_available()` 返回 False，本模块不抛异常、只是取不到词库。
"""

from __future__ import annotations

import random
import re
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .generator import Question
from .morph import tokenize

LEX_KINDS: Tuple[str, ...] = ("stress", "aspect", "cloze")
DEFAULT_LEX_KINDS: Tuple[str, ...] = LEX_KINDS

LEX_KIND_ZH = {"stress": "重音填空", "aspect": "体对应", "cloze": "例句挖空"}

KIND_ALIASES = {
    "stress": "stress",
    "重音": "stress",
    "重音填空": "stress",
    "aspect": "aspect",
    "体": "aspect",
    "体对应": "aspect",
    "cloze": "cloze",
    "挖空": "cloze",
    "例句挖空": "cloze",
}

VOWELS = frozenset("аеёиоуыэюяАЕЁИОУЫЭЮЯ")

LEX_POS_TO_DRILL = {
    "noun": "NOUN",
    "adj": "ADJF",
    "verb": "VERB",
    "adv": "ADVB",
    "pron": "NPRO",
    "num": "NUMR",
    "prep": "PREP",
    "conj": "CONJ",
    "particle": "PRCL",
    "interj": "INTJ",
    "pred": "PRED",
    "phrase": "PHRASE",
}
POS_ZH = {
    "noun": "名词",
    "verb": "动词",
    "adj": "形容词",
    "adv": "副词",
    "pron": "代词",
    "num": "数词",
    "prep": "前置词",
    "conj": "连接词",
    "particle": "语气词",
    "interj": "感叹词",
    "pred": "述语",
    "phrase": "固定搭配",
}
GENDER_ZH = {"m": "阳性", "f": "阴性", "n": "中性", "mf": "共性", "pl": "复数"}
ASPECT_ZH = {"ipf": "未完成体", "pf": "完成体"}

# 只给单词（可带连字符）出重音题；固定搭配（含空格）跳过
_WORD_RE = re.compile(r"^[А-Яа-яЁё][А-Яа-яЁё-]*$")

STRESS_INSTRUCTION = "重音在第几个元音上？输入数字（从左到右数，1 起）。"
CLOZE_INSTRUCTION = "根据原形和词义，把 ___ 处补成例句里应出现的词形。"


# ---------------------------------------------------------------- 词库读取

@lru_cache(maxsize=1)
def _load_lexicon() -> Tuple[Dict[str, str], ...]:
    try:
        from ._paths import add_sibling_paths

        add_sibling_paths()
        from yasno_corpus import get_corpus  # type: ignore

        return tuple(dict(r) for r in get_corpus().lexicon())
    except Exception:
        return ()


def lexicon_rows() -> List[Dict[str, str]]:
    """词库全部条目（`yasno_corpus.Corpus.lexicon()` 的拷贝）；没有 yasno_corpus 时为空列表。"""
    return [dict(r) for r in _load_lexicon()]


def lexicon_available() -> bool:
    """当前环境能否读到 yasno_corpus 词库。"""
    return bool(_load_lexicon())


def lexicon_entry_count() -> int:
    return len(_load_lexicon())


# ---------------------------------------------------------------- 重音工具

def _fold(text: str) -> str:
    return (text or "").strip().casefold().replace("ё", "е")


def stress_index(ru: str, stress: object) -> int:
    """把词库的 `stress` 字段（1 起的字符序号，指向重读元音）校验成合法下标；无效返回 0。"""
    ru = (ru or "").strip()
    try:
        idx = int(str(stress).strip())
    except (TypeError, ValueError):
        return 0
    if 1 <= idx <= len(ru) and ru[idx - 1] in VOWELS:
        return idx
    return 0


def stressed(ru: str, stress: object) -> str:
    """把重音标在重读元音后（组合尖音符 U+0301），与 `yasno_corpus.apply_stress` 一致。"""
    ru = (ru or "").strip()
    idx = stress_index(ru, stress)
    if not idx:
        return ru
    return ru[:idx] + "\u0301" + ru[idx:]


def vowel_ordinal(ru: str, stress: object) -> int:
    """重读元音是从左到右第几个元音（1 起）；无效返回 0。"""
    idx = stress_index(ru, stress)
    if not idx:
        return 0
    return sum(1 for ch in ru[:idx] if ch in VOWELS)


# ---------------------------------------------------------------- 题目构造

def _pos_fields(row: Dict[str, str]) -> Tuple[str, str]:
    lexpos = (row.get("pos") or "").strip().lower()
    return LEX_POS_TO_DRILL.get(lexpos, lexpos.upper() or "LEX"), POS_ZH.get(lexpos, lexpos or "词条")


def _features_for(row: Dict[str, str]) -> List[str]:
    out: List[str] = []
    pos = (row.get("pos") or "").strip().lower()
    if POS_ZH.get(pos):
        out.append(POS_ZH[pos])
    aspect = (row.get("aspect") or "").strip().lower()
    if aspect in ASPECT_ZH:
        out.append(ASPECT_ZH[aspect])
    gender = (row.get("gender") or "").strip().lower()
    if gender in GENDER_ZH:
        out.append(GENDER_ZH[gender])
    return out


def stress_question(row: Dict[str, str], qid: str) -> Optional[Question]:
    """重音填空：prompt 是不带重音的词，答案 = 重读元音的序号（字符串）。"""
    ru = (row.get("ru") or "").strip()
    if not ru or not _WORD_RE.match(ru):
        return None
    vowels = [ch for ch in ru if ch in VOWELS]
    if len(vowels) < 2:  # 单音节词只有一个元音，没有可考的重音位置
        return None
    idx = stress_index(ru, row.get("stress"))
    if not idx:
        return None
    ordinal = vowel_ordinal(ru, row.get("stress"))
    pos, pos_zh = _pos_fields(row)
    return Question(
        id=qid,
        sentence=(row.get("example_ru") or "").strip(),
        prompt=ru,
        word=str(ordinal),
        lemma=ru,
        pos=pos,
        pos_zh=pos_zh,
        features=["重音在第 %d 个元音「%s」" % (ordinal, ru[idx - 1])],
        gloss=(row.get("zh") or "").strip(),
        source="lexicon",
        level=(row.get("level") or "").strip(),
        domain=(row.get("domain") or "").strip(),
        zh=(row.get("example_zh") or "").strip(),
        kind="stress",
        instruction=STRESS_INSTRUCTION,
        answer_display=stressed(ru, row.get("stress")),
        context_label="例句",
        extra={"stress": str(idx), "vowels": " ".join(vowels)},
    )


def aspect_question(
    row: Dict[str, str], qid: str, by_ru: Optional[Dict[str, Dict[str, str]]] = None
) -> Optional[Question]:
    """体对应：给出一个体的动词，写出另一个体的对应词。"""
    ru = (row.get("ru") or "").strip()
    pair = (row.get("pair") or "").strip()
    aspect = (row.get("aspect") or "").strip().lower()
    if not ru or not pair or aspect not in ASPECT_ZH:
        return None
    if _fold(pair) == _fold(ru):
        return None
    target = "pf" if aspect == "ipf" else "ipf"
    pair_row = (by_ru or {}).get(_fold(pair), {})
    pair_zh = (pair_row.get("zh") or "").strip()
    pos, pos_zh = _pos_fields(row)
    features = [ASPECT_ZH[aspect] + " → " + ASPECT_ZH[target]]
    if pair_zh:
        features.append(pair_zh)
    return Question(
        id=qid,
        sentence=(row.get("example_ru") or "").strip(),
        prompt="%s → ___" % ru,
        word=pair,
        lemma=ru,
        pos=pos,
        pos_zh=pos_zh,
        features=features,
        gloss=(row.get("zh") or "").strip(),
        source="lexicon",
        level=(row.get("level") or "").strip(),
        domain=(row.get("domain") or "").strip(),
        zh=(row.get("example_zh") or "").strip(),
        kind="aspect",
        instruction="写出体对应词（%s → %s）。" % (ASPECT_ZH[aspect], ASPECT_ZH[target]),
        answer_display=stressed(pair, pair_row.get("stress")) if pair_row else pair,
        context_label="例句",
        extra={"aspect": aspect, "target_aspect": target, "pair_zh": pair_zh},
    )


def cloze_question(row: Dict[str, str], qid: str) -> Optional[Question]:
    """例句挖空：只出「例句里是变格 / 变位形式」的题（例句里就是原形的跳过）。"""
    ru = (row.get("ru") or "").strip()
    ex = (row.get("example_ru") or "").strip()
    if not ru or not ex:
        return None
    try:
        toks = tokenize(ex)
    except Exception:
        return None
    target = _fold(ru)
    if any(_fold(t.text) == target for t in toks):
        return None  # 例句里就是原形，答案等于提示原形，太简单
    hits = [t for t in toks if t.lemma and _fold(t.lemma) == target]
    if not hits:
        return None
    tok = hits[0]
    answer = ex[tok.start:tok.end]
    if _fold(answer) == target:
        return None
    pos, pos_zh = _pos_fields(row)
    feats = _features_for(row)
    return Question(
        id=qid,
        sentence=ex,
        prompt=ex[:tok.start] + "___" + ex[tok.end:],
        word=answer,
        lemma=ru,
        pos=pos,
        pos_zh=pos_zh,
        features=feats or [pos_zh],
        gloss=(row.get("zh") or "").strip(),
        source="lexicon",
        level=(row.get("level") or "").strip(),
        domain=(row.get("domain") or "").strip(),
        zh=(row.get("example_zh") or "").strip(),
        kind="cloze",
        instruction=CLOZE_INSTRUCTION,
        answer_display=answer,
        context_label="完整例句",
        extra={"form": answer},
    )


_BUILDERS = {
    "stress": stress_question,
    "aspect": aspect_question,
    "cloze": cloze_question,
}


# ---------------------------------------------------------------- 题型解析 / 题目池 / 抽样

def parse_kinds(kinds: Optional[object]) -> List[str]:
    """解析题型（支持 ``"stress,aspect"`` 或中文别名 ``"重音,体,挖空"``）；未知题型抛 ValueError。"""
    if kinds is None:
        return list(DEFAULT_LEX_KINDS)
    if isinstance(kinds, str):
        items = [x.strip() for x in kinds.replace("，", ",").split(",") if x.strip()]
    else:
        items = [str(x).strip() for x in kinds if str(x).strip()]
    out: List[str] = []
    for item in items:
        key = KIND_ALIASES.get(item.casefold())
        if key is None:
            raise ValueError("未知题型: %r（可选：%s）" % (item, " / ".join(LEX_KINDS)))
        if key not in out:
            out.append(key)
    return out or list(DEFAULT_LEX_KINDS)


def lexicon_pool(
    kinds: Optional[object] = None,
    rows: Optional[Sequence[Dict[str, str]]] = None,
    levels: Optional[Iterable[str]] = None,
    domains: Optional[Iterable[str]] = None,
) -> Dict[str, List[Question]]:
    """按题型构造候选题目池（未抽样；题目 id 为占位符，由 `build_lexicon_questions` 重编号）。"""
    wanted = parse_kinds(kinds)
    all_rows = [dict(r) for r in rows] if rows is not None else lexicon_rows()
    by_ru = {_fold(r.get("ru", "")): r for r in all_rows if (r.get("ru") or "").strip()}
    lv = {str(x).strip().upper() for x in levels} if levels else None
    dm = {str(x).strip().lower() for x in domains} if domains else None
    pools: Dict[str, List[Question]] = {k: [] for k in wanted}
    for r in all_rows:
        if lv and (r.get("level") or "").strip().upper() not in lv:
            continue
        if dm and (r.get("domain") or "").strip().lower() not in dm:
            continue
        for k in wanted:
            if k == "aspect":
                q = aspect_question(r, "q-0000", by_ru)
            else:
                q = _BUILDERS[k](r, "q-0000")
            if q is not None:
                pools[k].append(q)
    return pools


def build_lexicon_questions(
    count: int = 20,
    seed: Optional[int] = None,
    kinds: Optional[object] = DEFAULT_LEX_KINDS,
    levels: Optional[Iterable[str]] = None,
    domains: Optional[Iterable[str]] = None,
    rows: Optional[Sequence[Dict[str, str]]] = None,
) -> List[Question]:
    """从词库生成至多 `count` 道专项练习：各题型轮流抽取以求均衡，`seed` 可复现。"""
    if count <= 0:
        return []
    wanted = parse_kinds(kinds)
    pools = lexicon_pool(wanted, rows=rows, levels=levels, domains=domains)
    rng = random.Random(seed)
    queues: List[List[Question]] = []
    for k in wanted:
        items = list(pools.get(k, []))
        if items:
            rng.shuffle(items)
            queues.append(items)
    picked: List[Question] = []
    pos = 0
    while queues and len(picked) < count:
        progressed = False
        for queue in queues:
            if len(picked) >= count:
                break
            if pos < len(queue):
                picked.append(queue[pos])
                progressed = True
        if not progressed:
            break
        pos += 1
    picked = picked[:count]
    rng.shuffle(picked)
    for i, q in enumerate(picked, 1):
        q.id = "q-%04d" % i
    return picked


def lexicon_info(rows: Optional[Sequence[Dict[str, str]]] = None) -> Dict[str, object]:
    """给 `info` 子命令用：词库是否可用、条目数与各题型候选数。"""
    all_rows = [dict(r) for r in rows] if rows is not None else lexicon_rows()
    pools = lexicon_pool(DEFAULT_LEX_KINDS, rows=all_rows)
    return {
        "available": bool(all_rows),
        "entries": len(all_rows),
        "pools": {k: len(v) for k, v in pools.items()},
    }
