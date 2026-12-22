# -*- coding: utf-8 -*-
"""pymorphy3 的薄封装：分词、词形解析、中文语法标签。

只做 Yasno Drill 需要的事：给定一个俄语词形，判断它是什么词性、什么格/数/时/人称，
以及这个词形是否「足够无歧义」，可以安全地拿来做填空题。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import List, Optional, Tuple

#: 俄语词（允许连字符复合词，如 по-русски / Санкт-Петербург）
WORD_RE = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")

POS_ZH = {
    "NOUN": "名词", "ADJF": "形容词", "ADJS": "形容词短尾", "COMP": "比较级",
    "VERB": "动词", "INFN": "动词不定式", "PRTF": "形动词", "PRTS": "形动词短尾",
    "GRND": "副动词", "NUMR": "数词", "ADVB": "副词", "NPRO": "代词",
    "PRED": "述词", "PREP": "前置词", "CONJ": "连词", "PRCL": "语气词",
    "INTJ": "感叹词", "UNKN": "未知",
}
CASE_ZH = {
    "nomn": "主格", "gent": "属格", "datv": "与格", "accs": "宾格",
    "ablt": "工具格", "loct": "前置格", "voct": "呼格",
    "gen2": "第二属格", "acc2": "第二宾格", "loc2": "第二前置格",
}
NUMBER_ZH = {"sing": "单数", "plur": "复数"}
GENDER_ZH = {"masc": "阳性", "femn": "阴性", "neut": "中性"}
TENSE_ZH = {"past": "过去时", "pres": "现在时", "futr": "将来时"}
PERSON_ZH = {"1per": "第一人称", "2per": "第二人称", "3per": "第三人称"}

#: 带这些 grammeme 的词不做题：专名 / 缩写 / 不变格词（答案和原形一样，太简单或太难）
SKIP_GRAMMEMES = ("Name", "Surn", "Patr", "Geox", "Orgn", "Trad", "Fixd", "Abbr")

#: 低于该分数的解析视为「不靠谱」，不参与歧义判断
CONFIDENCE_FLOOR = 0.15


@lru_cache(maxsize=1)
def get_morph():
    """返回全局唯一的 pymorphy3.MorphAnalyzer（首次调用时才加载词典，约 1 秒）。"""
    try:
        import pymorphy3  # type: ignore
    except Exception as exc:  # pragma: no cover - 依赖缺失时的提示
        raise RuntimeError(
            "需要 pymorphy3 才能生成练习：pip install pymorphy3 pymorphy3-dicts-ru"
        ) from exc
    return pymorphy3.MorphAnalyzer()


@dataclass
class Token:
    """一个俄语词形及其解析结果。"""

    text: str
    start: int
    end: int
    lemma: str = ""
    pos: str = "UNKN"
    pos_zh: str = "未知"
    case: str = ""
    case_zh: str = ""
    number: str = ""
    number_zh: str = ""
    gender: str = ""
    gender_zh: str = ""
    tense: str = ""
    tense_zh: str = ""
    person: str = ""
    person_zh: str = ""
    score: float = 0.0
    grammemes: Tuple[str, ...] = ()
    confident: bool = False

    @property
    def unknown(self) -> bool:
        return self.pos in ("UNKN", "") or not self.lemma

    def features_zh(self) -> List[str]:
        """该词形在句中的语法特征（中文），用于题目答案的解析。"""
        out: List[str] = []
        if self.pos in ("NOUN",):
            if self.case_zh:
                out.append(self.case_zh)
            if self.number_zh:
                out.append(self.number_zh)
            if self.number == "sing" and self.gender_zh:
                out.append(self.gender_zh)
        elif self.pos in ("ADJF", "ADJS"):
            if self.case_zh:
                out.append(self.case_zh)
            if self.number_zh:
                out.append(self.number_zh)
            if self.number == "sing" and self.gender_zh:
                out.append(self.gender_zh)
        elif self.pos in ("VERB", "INFN"):
            if self.tense_zh:
                out.append(self.tense_zh)
            if self.tense == "past":
                if self.gender_zh:
                    out.append(self.gender_zh)
                if self.number_zh:
                    out.append(self.number_zh)
            elif self.tense in ("pres", "futr"):
                if self.person_zh:
                    out.append(self.person_zh)
                if self.number_zh:
                    out.append(self.number_zh)
        else:
            if self.case_zh:
                out.append(self.case_zh)
            if self.number_zh:
                out.append(self.number_zh)
        return out

    @property
    def signature(self) -> Tuple[str, str, str]:
        """用来判断歧义的签名：词性 + 格 + 数。"""
        return (self.pos, self.case, self.number)


def _str_or_empty(value) -> str:
    if value is None:
        return ""
    return str(value)


def _fill(tok: Token, parse) -> Token:
    tag = parse.tag
    tok.lemma = _str_or_empty(getattr(parse, "normal_form", ""))
    tok.pos = _str_or_empty(getattr(tag, "POS", "")) or "UNKN"
    tok.pos_zh = POS_ZH.get(tok.pos, tok.pos)
    tok.case = _str_or_empty(getattr(tag, "case", ""))
    tok.case_zh = CASE_ZH.get(tok.case, "")
    tok.number = _str_or_empty(getattr(tag, "number", ""))
    tok.number_zh = NUMBER_ZH.get(tok.number, "")
    tok.gender = _str_or_empty(getattr(tag, "gender", ""))
    tok.gender_zh = GENDER_ZH.get(tok.gender, "")
    tok.tense = _str_or_empty(getattr(tag, "tense", ""))
    tok.tense_zh = TENSE_ZH.get(tok.tense, "")
    tok.person = _str_or_empty(getattr(tag, "person", ""))
    tok.person_zh = PERSON_ZH.get(tok.person, "")
    try:
        tok.score = float(getattr(parse, "score", 0.0) or 0.0)
    except Exception:
        tok.score = 0.0
    grammemes = getattr(tag, "grammemes", ()) or ()
    tok.grammemes = tuple(_str_or_empty(g) for g in grammemes)
    return tok


def parse_word(word: str, morph=None) -> Optional[Token]:
    """解析单个词形；空串返回 None。第二个返回值语义在 Token 里：confident 标记是否无歧义。"""
    if not word or not word.strip():
        return None
    m = morph or get_morph()
    parses = m.parse(word)
    if not parses:
        return None
    top = parses[0]
    tok = Token(text=word, start=0, end=len(word))
    _fill(tok, top)
    # 歧义判断：所有「够格」的解析在 词性+格+数 上一致才认为无歧义
    sigs = set()
    for p in parses:
        try:
            sc = float(getattr(p, "score", 0.0) or 0.0)
        except Exception:
            sc = 0.0
        if sc < CONFIDENCE_FLOOR:
            continue
        tag = p.tag
        sigs.add(
            (
                _str_or_empty(getattr(tag, "POS", "")) or "UNKN",
                _str_or_empty(getattr(tag, "case", "")),
                _str_or_empty(getattr(tag, "number", "")),
            )
        )
    tok.confident = len(sigs) <= 1
    return tok


def tokenize(text: str, morph=None) -> List[Token]:
    """把一段俄语文本切成词，并附上偏移量与解析结果。"""
    m = morph or get_morph()
    out: List[Token] = []
    for match in WORD_RE.finditer(text or ""):
        tok = parse_word(match.group(0), morph=m)
        if tok is None:
            continue
        tok.start = match.start()
        tok.end = match.end()
        out.append(tok)
    return out


def is_declinable_word(word: str, morph=None) -> bool:
    """判断词形是否可变（不是 Fixd / 缩写）。"""
    tok = parse_word(word, morph=morph)
    if tok is None:
        return False
    return not any(g in SKIP_GRAMMEMES for g in tok.grammemes)


def has_excluded_grammeme(tok: Token) -> bool:
    return any(g in SKIP_GRAMMEMES for g in tok.grammemes)
