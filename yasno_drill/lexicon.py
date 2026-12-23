# -*- coding: utf-8 -*-
"""基于 `yasno_corpus` 详细词库（lexicon.tsv）的专项练习。

八种题型（`Question.kind`）：

- ``stress``：重音填空 —— 给出不带重音的词，回答重音落在第几个元音上（1 起，从左到右）；
  反馈里展示带组合重音符（U+0301）的标准重音词形。
- ``aspect``：体对应 —— 给出未完成体 / 完成体动词，写出对应的完成体 / 未完成体。
- ``cloze``：例句挖空 —— 把词库例句里变格 / 变位后的目标词挖掉，按原形 + 释义填回
  （例句里正好是原形的跳过，太简单）。
- ``decl``：名词变格 —— 给出名词原形，按「格 + 数」（属格单数、与格复数……）写出词形；
  用 pymorphy3 的 lexeme 推出词形，变体（дверьми / дверями）和与原形同形的格子不考。
- ``comp``：形容词比较级 —— 给出原形，写出比较级（красивее）；-ей 变体（красивей）
  列为可接受答案。
- ``short``：形容词短尾 —— 给出原形，按性别 / 复数写短尾形式（красив / красива /
  красиво / красивы）；只保留与原形同词干的词形（большой → велик 这类 pymorphy 串味跳过）。
- ``conj``：动词变位 —— 给出原形与人称代词，写出对应的人称 / 数词形（делать → я делаю；
  完成体取将来时，双向体标「现在时/将来时」）；6 个人称 / 数槽位各一题。
- ``past``：动词过去时 —— 给出原形，按 阳性 / 阴性 / 中性 / 复数 写过去时词形
  （делал / делала / делало / делали）。

词库来自可选依赖 `yasno_corpus`（``pip install yasno-corpus``，或把 `yasno-corpus`
仓库与本仓库并排放置，`_paths.add_sibling_paths()` 会自动发现）。没有它时
`lexicon_available()` 返回 False，本模块不抛异常、只是取不到词库。
"""

from __future__ import annotations

import csv
import random
import re
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .generator import Question
from .morph import get_morph, tokenize

LEX_KINDS: Tuple[str, ...] = ("stress", "aspect", "cloze", "decl", "comp", "short", "conj", "past")
DEFAULT_LEX_KINDS: Tuple[str, ...] = LEX_KINDS

LEX_KIND_ZH = {
    "stress": "重音填空",
    "aspect": "体对应",
    "cloze": "例句挖空",
    "decl": "名词变格",
    "comp": "形容词比较级",
    "short": "形容词短尾",
    "conj": "动词变位",
    "past": "动词过去时",
}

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
    "decl": "decl",
    "变格": "decl",
    "名词变格": "decl",
    "comp": "comp",
    "比较级": "comp",
    "形容词比较级": "comp",
    "short": "short",
    "短尾": "short",
    "短尾形式": "short",
    "形容词短尾": "short",
    "conj": "conj",
    "变位": "conj",
    "动词变位": "conj",
    "动词": "conj",
    "verb": "conj",
    "past": "past",
    "过去时": "past",
    "动词过去时": "past",
    "past tense": "past",
}

#: 名词变格 / 形容词短尾的格 / 数 / 性（маленькие словарики для подсказок）
DECL_CASES: Tuple[str, ...] = ("nomn", "gent", "datv", "accs", "ablt", "loct")
DECL_CASE_ZH = {
    "nomn": "主格", "gent": "属格", "datv": "与格",
    "accs": "宾格", "ablt": "工具格", "loct": "前置格",
}
DECL_CASE_RU = {
    "nomn": "именительный падеж", "gent": "родительный падеж", "datv": "дательный падеж",
    "accs": "винительный падеж", "ablt": "творительный падеж", "loct": "предложный падеж",
}
DECL_NUMBER_ZH = {"sing": "单数", "plur": "复数"}
DECL_NUMBER_RU = {"sing": "единственное число", "plur": "множественное число"}
SHORT_GENDERS: Tuple[str, ...] = ("masc", "femn", "neut", "plur")
SHORT_GENDER_ZH = {"masc": "阳性", "femn": "阴性", "neut": "中性", "plur": "复数"}

#: 动词变位的人称 / 数槽位与代词（0.5.0）
CONJ_SLOTS: Tuple[Tuple[str, str, str], ...] = (
    ("1per", "sing", "я"), ("2per", "sing", "ты"), ("3per", "sing", "он/она"),
    ("1per", "plur", "мы"), ("2per", "plur", "вы"), ("3per", "plur", "они"),
)
CONJ_PERSON_ZH = {"1per": "第一人称", "2per": "第二人称", "3per": "第三人称"}
CONJ_PERSON_RU = {"1per": "1-е лицо", "2per": "2-е лицо", "3per": "3-е лицо"}
CONJ_TENSE_ZH = {"pres": "现在时", "futr": "将来时", "both": "现在时/将来时"}
CONJ_TENSE_RU = {
    "pres": "настоящее время",
    "futr": "будущее время",
    "both": "настоящее/будущее время, формы совпадают",
}
#: 动词过去时的性 / 复数槽位
PAST_GENDERS: Tuple[str, ...] = ("masc", "femn", "neut", "plur")
PAST_GENDER_ZH = {"masc": "阳性", "femn": "阴性", "neut": "中性", "plur": "复数"}
PAST_GENDER_RU = {
    "masc": "мужской род", "femn": "женский род",
    "neut": "средний род", "plur": "множественное число",
}

#: -ие 名词的口语 -ье 写法（заданье / заданья……）
_YE_VARIANT_RE = re.compile(r"ь(?=[еёюяи])")

#: pymorphy3 的 OpenCorpora 词典对部分常用性质形容词漏标 Qual（仍能派生比较级 / 短尾），这里补上
_QUAL_WHITELIST = frozenset({
    "гордый", "неясный", "нестабильный", "аскетичный", "последовательный",
    "обязательный", "аутентичный", "восторженный", "доброжелательный",
    "закономерный", "недопустимый", "обоснованный", "прагматичный", "радикальный",
    "занятой", "занятый", "старший", "младший", "родной",
})

#: 词典把标准比较级排在后面的少数词（дешёвый 的标准比较级是 дешевле）
_COMP_PREFER = {"дешевый": "дешевле"}

#: 比较级 / 短尾词形存疑的词：одинокий 的 одиноче 是词典残留，学习者通常写 одинокее /
#: более одинокий；其余是词典误标 Qual 的相对形容词（песчанее / судебнее 并不是俄语）
_COMP_BLOCK = frozenset({
    "одинокий", "социальный", "научный", "частный", "личный", "публичный",
    "мирный", "местный", "квадратный", "старинный", "песчаный", "каменный",
    "кожаный", "серебряный", "железный", "парниковый", "облачный", "судебный",
    "разный",
})

VOWELS = frozenset("аеёиоуыэюяАЕЁИОУЫЭЮЯ")

#: OpenCorpora 里标成口语 / 古旧 / 错误 / 方言 / 缩写的词形不进题面答案
#: （видют、хочем、ложу、победю 这类词典残留）
_NONSTANDARD_GRAMMEMES = frozenset({
    "Infr", "Arch", "Dist", "Erro", "Slng", "Abbr", "Trad", "Fixd", "Litr2",
    "Impe", "Name", "Surn", "Patr", "Geox", "Orgn",
    "V-be", "V-en", "V-er", "V-oy", "V-ej",
})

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


def load_lexicon_tsv(path: str) -> List[Dict[str, str]]:
    """读取自定义词库 TSV（与 ``yasno-corpus`` 的 ``lexicon.tsv`` 同列即可，至少要有 ``ru`` 和 ``stress``）。

    表头必需；空行（``ru`` 为空）跳过；多余列原样保留；值去掉首尾空白。
    文件读不了 / 缺列抛 ``OSError`` / ``ValueError``。
    """
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fields = [(name or "").strip() for name in (reader.fieldnames or [])]
        missing = [c for c in ("ru", "stress") if c not in fields]
        if missing:
            raise ValueError(
                "词库 TSV 缺少列: %s（需要表头，至少含 ru 和 stress 两列）" % "、".join(missing)
            )
        rows: List[Dict[str, str]] = []
        for raw in reader:
            row = {
                (k or "").strip(): (v or "").strip()
                for k, v in raw.items()
                if isinstance(k, str)
            }
            if not row.get("ru"):
                continue
            rows.append(row)
    return rows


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


# ------------------------------------------------- 0.3.0：变格 / 比较级 / 短尾（pymorphy3 推形）

def _dedupe(items: Iterable[str]) -> List[str]:
    out: List[str] = []
    for x in items:
        if x not in out:
            out.append(x)
    return out


@lru_cache(maxsize=8192)
def _word_parse(ru: str, pos_tags: Tuple[str, ...]):
    """取 normal_form 与词库原形一致（ё→е 后）的解析；找不到 / 没装 pymorphy3 返回 None。"""
    try:
        morph = get_morph()
    except Exception:
        return None
    key = _fold(ru)
    for p in morph.parse(ru):
        if getattr(p.tag, "POS", "") in pos_tags and _fold(p.normal_form) == key:
            return p
    return None


def _canonical_slot_forms(forms: Sequence[str], lemma_key: str) -> List[str]:
    """同一（格, 数）里只留正字法标准写法：-ие 名词的 -ье 口语变体、-ою / -ею 诗体工具格。"""
    folded = [_fold(f) for f in forms]
    if lemma_key.endswith(("ие", "ье")):
        groups: Dict[str, List[str]] = {}
        order: List[str] = []
        for f in folded:
            k = _YE_VARIANT_RE.sub("и", f)
            if k not in groups:
                groups[k] = []
                order.append(k)
            groups[k].append(f)
        folded = [next((x for x in groups[k] if "ь" not in x), groups[k][0]) for k in order]
    plain = [x for x in folded if not x.endswith(("ою", "ею"))]
    return _dedupe(plain or folded)


@lru_cache(maxsize=8192)
def noun_case_forms(ru: str) -> Tuple[Tuple[str, str, str], ...]:
    """名词每个可考格子的 ``(格, 数, 词形)``（小写、ё→е）。

    跳过：与原形同形的格子（主格单数、不变格词）、有真正变体的格子
    （дверями / дверьми、учители / учителя）、与同数主格 / 属格同形的宾格。
    """
    p = _word_parse(ru, ("NOUN",))
    if p is None:
        return ()
    lemma_key = _fold(ru)
    groups: Dict[Tuple[str, str], List[str]] = {}
    for f in p.lexeme:
        tag = f.tag
        if getattr(tag, "POS", "") != "NOUN":
            continue
        case = getattr(tag, "case", "") or ""
        number = getattr(tag, "number", "") or ""
        if case in DECL_CASE_ZH and number in DECL_NUMBER_ZH:
            groups.setdefault((case, number), []).append(f.word)
    slots: Dict[Tuple[str, str], str] = {}
    for key, forms in groups.items():
        canon = _canonical_slot_forms(forms, lemma_key)
        if len(canon) != 1:
            continue  # 有真正变体，不考以免把等价写法误判成错
        form = canon[0]
        if form == lemma_key:
            continue
        slots[key] = form
    out: List[Tuple[str, str, str]] = []
    for (case, number), form in sorted(slots.items()):
        if case == "accs" and form in (slots.get(("nomn", number)), slots.get(("gent", number))):
            continue  # 宾格跟同数主格 / 属格同形，形态已被覆盖
        out.append((case, number, form))
    return tuple(out)


def _is_qualitative(p, lemma_key: str) -> bool:
    """只有性质形容词才考比较级 / 短尾；OpenCorpora 的 Qual 标记不全，缺标的常用词进白名单。"""
    return "Qual" in p.tag.grammemes or lemma_key in _QUAL_WHITELIST


@lru_cache(maxsize=4096)
def comparative_forms(ru: str) -> Tuple[str, ...]:
    """形容词比较级的可接受词形（标准形在前、小写、ё→е；去掉 по-「稍微…一点」形式）。"""
    p = _word_parse(ru, ("ADJF", "ADJS"))
    if p is None:
        return ()
    lemma_key = _fold(ru)
    if lemma_key in _COMP_BLOCK or not _is_qualitative(p, lemma_key):
        return ()
    out: List[str] = []
    for f in p.lexeme:
        if getattr(f.tag, "POS", "") != "COMP":
            continue
        w = _fold(f.word)
        if w == lemma_key or " " in w or w.startswith("по"):
            continue
        out.append(w)
    out = _dedupe(out)
    prefer = _COMP_PREFER.get(lemma_key)
    if prefer in out:
        out.remove(prefer)
        out.insert(0, prefer)
    return tuple(out)


def _adj_stem(lemma_key: str) -> str:
    for end in ("ый", "ий", "ой"):
        if lemma_key.endswith(end) and len(lemma_key) > len(end) + 1:
            return lemma_key[: -len(end)]
    return lemma_key


def _same_stem(stem: str, form: str) -> bool:
    """短尾词形必须与原形同词干（排除 большой → велик 这类 pymorphy 串味）。"""
    n = 0
    for a, b in zip(stem, form):
        if a != b:
            break
        n += 1
    return n >= min(3, len(form)) and n >= len(form) - 2


@lru_cache(maxsize=4096)
def short_forms(ru: str) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
    """形容词短尾形式 ``((性别, (词形...)), ...)``，性别取 masc / femn / neut / plur。"""
    p = _word_parse(ru, ("ADJF", "ADJS"))
    if p is None:
        return ()
    lemma_key = _fold(ru)
    if not _is_qualitative(p, lemma_key):
        return ()
    stem = _adj_stem(lemma_key)
    groups: Dict[str, List[str]] = {}
    for f in p.lexeme:
        tag = f.tag
        if getattr(tag, "POS", "") != "ADJS":
            continue
        gender = getattr(tag, "gender", "") or ""
        number = getattr(tag, "number", "") or ""
        key = gender if (number == "sing" and gender in SHORT_GENDER_ZH) else ("plur" if number == "plur" else "")
        if key not in SHORT_GENDER_ZH:
            continue
        w = _fold(f.word)
        if w == lemma_key or " " in w or not _same_stem(stem, w):
            continue
        groups.setdefault(key, []).append(w)
    return tuple((g, tuple(_dedupe(groups[g]))) for g in SHORT_GENDERS if groups.get(g))


def _variants_note(accepted: Sequence[str]) -> List[str]:
    return ["也可：%s" % " / ".join(accepted)] if accepted else []


def decl_questions(row: Dict[str, str]) -> List[Question]:
    """名词变格：给原形，按「格 + 数」写出词形（每个可考格子一道题）。"""
    if (row.get("pos") or "").strip().lower() != "noun":
        return []
    ru = (row.get("ru") or "").strip()
    if not ru:
        return []
    slots = noun_case_forms(ru)
    if not slots:
        return []
    pos, pos_zh = _pos_fields(row)
    gender = (row.get("gender") or "").strip().lower()
    out: List[Question] = []
    for case, number, form in slots:
        case_zh, num_zh = DECL_CASE_ZH[case], DECL_NUMBER_ZH[number]
        feats = [case_zh + num_zh]
        if gender in GENDER_ZH:
            feats.append(GENDER_ZH[gender])
        out.append(Question(
            id="q-0000",
            sentence=(row.get("example_ru") or "").strip(),
            prompt="%s → ___" % ru,
            word=form,
            lemma=ru,
            pos=pos,
            pos_zh=pos_zh,
            features=feats,
            gloss=(row.get("zh") or "").strip(),
            source="lexicon",
            level=(row.get("level") or "").strip(),
            domain=(row.get("domain") or "").strip(),
            zh=(row.get("example_zh") or "").strip(),
            kind="decl",
            instruction="写出名词的%s%s形式（%s, %s）。"
            % (case_zh, num_zh, DECL_CASE_RU[case], DECL_NUMBER_RU[number]),
            answer_display=form,
            context_label="例句",
            extra={"case": case, "number": number, "form": form},
        ))
    return out


def comp_question(row: Dict[str, str], qid: str) -> Optional[Question]:
    """形容词比较级：给原形写比较级（красивее）；-ей 等变体放进 `accepted`。"""
    if (row.get("pos") or "").strip().lower() != "adj":
        return None
    ru = (row.get("ru") or "").strip()
    forms = comparative_forms(ru) if ru else ()
    if not forms:
        return None
    answer, accepted = forms[0], list(forms[1:])
    pos, pos_zh = _pos_fields(row)
    return Question(
        id=qid,
        sentence=(row.get("example_ru") or "").strip(),
        prompt="%s → ___" % ru,
        word=answer,
        lemma=ru,
        pos=pos,
        pos_zh=pos_zh,
        features=["比较级"] + _variants_note(accepted),
        gloss=(row.get("zh") or "").strip(),
        source="lexicon",
        level=(row.get("level") or "").strip(),
        domain=(row.get("domain") or "").strip(),
        zh=(row.get("example_zh") or "").strip(),
        kind="comp",
        instruction="写出形容词的比较级（сравнительная степень）。",
        answer_display=answer,
        context_label="例句",
        extra={"form": answer},
        accepted=accepted,
    )


def short_question(row: Dict[str, str], qid: str, gender: Optional[str] = None) -> Optional[Question]:
    """形容词短尾：给原形，按性别 / 复数写短尾形式；`gender` 不传则按原形稳定地选一个。"""
    if (row.get("pos") or "").strip().lower() != "adj":
        return None
    ru = (row.get("ru") or "").strip()
    groups = short_forms(ru) if ru else ()
    if not groups:
        return None
    by_gender = dict(groups)
    if gender not in by_gender:
        gender = SHORT_GENDERS[sum(ord(ch) for ch in ru) % len(SHORT_GENDERS)]
        if gender not in by_gender:
            gender = groups[0][0]
    forms = by_gender[gender]
    answer, accepted = forms[0], list(forms[1:])
    gender_zh = SHORT_GENDER_ZH[gender]
    pos, pos_zh = _pos_fields(row)
    return Question(
        id=qid,
        sentence=(row.get("example_ru") or "").strip(),
        prompt="%s → ___" % ru,
        word=answer,
        lemma=ru,
        pos=pos,
        pos_zh=pos_zh,
        features=["短尾形式", gender_zh] + _variants_note(accepted),
        gloss=(row.get("zh") or "").strip(),
        source="lexicon",
        level=(row.get("level") or "").strip(),
        domain=(row.get("domain") or "").strip(),
        zh=(row.get("example_zh") or "").strip(),
        kind="short",
        instruction="写出形容词的短尾形式（%s，краткая форма）。" % gender_zh,
        answer_display=answer,
        context_label="例句",
        extra={"form": answer, "gender": gender},
        accepted=accepted,
    )


# ---------------------------------------------------------------- 动词变位 / 过去时（0.5.0）

def _verb_lexeme(ru: str):
    """动词原形 lexeme → (pres, futr, past) 三个「槽位 → 词形列表」字典；解析失败返回 None。

    过滤 OpenCorpora 标成口语 / 古旧 / 错误 / 缩写等的词形（видют、хочем、ложу 之类）。
    """
    p = _word_parse(ru, ("INFN", "VERB"))
    if p is None:
        return None
    pres: Dict[Tuple[str, str], List[str]] = {}
    futr: Dict[Tuple[str, str], List[str]] = {}
    past: Dict[str, List[str]] = {}
    for f in p.lexeme:
        tag = f.tag
        if {str(x) for x in tag.grammemes} & _NONSTANDARD_GRAMMEMES:
            continue
        if getattr(tag, "POS", "") != "VERB" or getattr(tag, "mood", "") != "indc":
            continue
        tense = getattr(tag, "tense", "") or ""
        number = getattr(tag, "number", "") or ""
        w = _fold(f.word)
        if not w or " " in w:
            continue
        if tense in ("pres", "futr"):
            person = getattr(tag, "person", "") or ""
            if person in CONJ_PERSON_ZH and number in DECL_NUMBER_ZH:
                (pres if tense == "pres" else futr).setdefault((person, number), []).append(w)
        elif tense == "past":
            gender = getattr(tag, "gender", "") or ""
            key = gender if (number == "sing" and gender in PAST_GENDER_ZH) else ("plur" if number == "plur" else "")
            if key:
                past.setdefault(key, []).append(w)
    return pres, futr, past


@lru_cache(maxsize=4096)
def verb_conjugation_forms(ru: str, aspect: str = "") -> Tuple[Tuple[str, str, str, Tuple[str, ...]], ...]:
    """动词现在时 / 将来时变位 ``((时态, 人称, 数, (词形...)), ...)``，按 ``CONJ_SLOTS`` 顺序。

    时态按词库的 ``aspect`` 选：``ipf`` → ``pres``（现在时）、``pf`` → ``futr``（将来时，
    形式上就是同一套人称词尾）、体不明 / 双向体 ``""`` → 两套都全时取 ``both``
    （现在时与将来时同形，出题用 pres 词形）。6 个人称 / 数槽位缺任何一个的动词
    整体放弃。词形小写、ё→е；同一槽位的等价变体排第一的是答案，其余进 ``accepted``
    （нажмём / нажнём、болеет / болит）。
    """
    lex = _verb_lexeme(ru) if ru else None
    if lex is None:
        return ()
    pres, futr, _ = lex
    need = {(person, number) for person, number, _ in CONJ_SLOTS}
    pres_ok = need <= set(pres)
    futr_ok = need <= set(futr)
    if aspect == "pf":
        if not futr_ok:
            return ()
        tense, slots = "futr", futr
    elif aspect == "ipf":
        if not pres_ok:
            return ()
        tense, slots = "pres", pres
    elif pres_ok and futr_ok:
        tense, slots = "both", pres
    elif pres_ok:
        tense, slots = "pres", pres
    elif futr_ok:
        tense, slots = "futr", futr
    else:
        return ()
    out: List[Tuple[str, str, str, Tuple[str, ...]]] = []
    for person, number, _ in CONJ_SLOTS:
        forms = _dedupe(slots.get((person, number), []))
        if forms:
            out.append((tense, person, number, tuple(forms)))
    return tuple(out)


@lru_cache(maxsize=4096)
def verb_past_forms(ru: str) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
    """动词过去时词形 ``((性 / 复数, (词形...)), ...)``，槽位取 masc / femn / neut / plur。"""
    lex = _verb_lexeme(ru) if ru else None
    if lex is None:
        return ()
    past = lex[2]
    out: List[Tuple[str, Tuple[str, ...]]] = []
    for key in PAST_GENDERS:
        forms = _dedupe(past.get(key, []))
        if forms:
            out.append((key, tuple(forms)))
    return tuple(out)


def conj_questions(row: Dict[str, str]) -> List[Question]:
    """动词变位：6 个人称 / 数槽位各出一题（делать → я ___ / ты ___ …）。"""
    if (row.get("pos") or "").strip().lower() != "verb":
        return []
    ru = (row.get("ru") or "").strip()
    slots = verb_conjugation_forms(ru, (row.get("aspect") or "").strip()) if ru else ()
    if not slots:
        return []
    pos, pos_zh = _pos_fields(row)
    pronouns = {(person, number): pron for person, number, pron in CONJ_SLOTS}
    out: List[Question] = []
    for tense, person, number, forms in slots:
        answer, accepted = forms[0], list(forms[1:])
        tense_zh, person_zh, num_zh = CONJ_TENSE_ZH[tense], CONJ_PERSON_ZH[person], DECL_NUMBER_ZH[number]
        out.append(Question(
            id="q-0000",
            sentence=(row.get("example_ru") or "").strip(),
            prompt="%s → %s ___" % (ru, pronouns[(person, number)]),
            word=answer,
            lemma=ru,
            pos=pos,
            pos_zh=pos_zh,
            features=[tense_zh, person_zh + num_zh] + _variants_note(accepted),
            gloss=(row.get("zh") or "").strip(),
            source="lexicon",
            level=(row.get("level") or "").strip(),
            domain=(row.get("domain") or "").strip(),
            zh=(row.get("example_zh") or "").strip(),
            kind="conj",
            instruction="写出动词的%s%s%s形式（%s, %s %s）。"
            % (tense_zh, person_zh, num_zh, CONJ_TENSE_RU[tense], CONJ_PERSON_RU[person], DECL_NUMBER_RU[number]),
            answer_display=answer,
            context_label="例句",
            extra={"tense": tense, "person": person, "number": number, "form": answer},
            accepted=accepted,
        ))
    return out


def past_questions(row: Dict[str, str]) -> List[Question]:
    """动词过去时：阳性 / 阴性 / 中性 / 复数 各出一题。"""
    if (row.get("pos") or "").strip().lower() != "verb":
        return []
    ru = (row.get("ru") or "").strip()
    slots = verb_past_forms(ru) if ru else ()
    if not slots:
        return []
    pos, pos_zh = _pos_fields(row)
    out: List[Question] = []
    for key, forms in slots:
        answer, accepted = forms[0], list(forms[1:])
        gender_zh = PAST_GENDER_ZH[key]
        out.append(Question(
            id="q-0000",
            sentence=(row.get("example_ru") or "").strip(),
            prompt="%s → ___" % ru,
            word=answer,
            lemma=ru,
            pos=pos,
            pos_zh=pos_zh,
            features=["过去时", gender_zh] + _variants_note(accepted),
            gloss=(row.get("zh") or "").strip(),
            source="lexicon",
            level=(row.get("level") or "").strip(),
            domain=(row.get("domain") or "").strip(),
            zh=(row.get("example_zh") or "").strip(),
            kind="past",
            instruction="写出动词的过去时%s形式（прошедшее время, %s）。" % (gender_zh, PAST_GENDER_RU[key]),
            answer_display=answer,
            context_label="例句",
            extra={"gender": key, "form": answer},
            accepted=accepted,
        ))
    return out


_BUILDERS = {
    "stress": stress_question,
    "aspect": aspect_question,
    "cloze": cloze_question,
    "comp": comp_question,
    "short": short_question,
}

#: 一个词条出多题的题型（池里直接 extend）
_MULTI_BUILDERS = {
    "decl": decl_questions,
    "conj": conj_questions,
    "past": past_questions,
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
    words: Optional[Iterable[str]] = None,
) -> Dict[str, List[Question]]:
    """按题型构造候选题目池（未抽样；题目 id 为占位符，由 `build_lexicon_questions` 重编号）。

    ``words``（0.4.0）：只出这些原形的题（「生词本 → 练习」联动用；按 ё→е、大小写归一后比对 ru）。
    """
    wanted = parse_kinds(kinds)
    all_rows = [dict(r) for r in rows] if rows is not None else lexicon_rows()
    by_ru = {_fold(r.get("ru", "")): r for r in all_rows if (r.get("ru") or "").strip()}
    lv = {str(x).strip().upper() for x in levels} if levels else None
    dm = {str(x).strip().lower() for x in domains} if domains else None
    wd = {_fold(w) for w in words if _fold(w)} if words else None
    pools: Dict[str, List[Question]] = {k: [] for k in wanted}
    for r in all_rows:
        if lv and (r.get("level") or "").strip().upper() not in lv:
            continue
        if dm and (r.get("domain") or "").strip().lower() not in dm:
            continue
        if wd is not None and _fold(r.get("ru", "")) not in wd:
            continue
        for k in wanted:
            if k in _MULTI_BUILDERS:
                pools[k].extend(_MULTI_BUILDERS[k](r))
                continue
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
    words: Optional[Iterable[str]] = None,
) -> List[Question]:
    """从词库生成至多 `count` 道专项练习：各题型轮流抽取以求均衡，`seed` 可复现。

    ``words``（0.4.0）：只出这些原形的题（「生词本 → 练习」联动用）。
    """
    if count <= 0:
        return []
    wanted = parse_kinds(kinds)
    pools = lexicon_pool(wanted, rows=rows, levels=levels, domains=domains, words=words)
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
