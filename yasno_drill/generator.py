# -*- coding: utf-8 -*-
"""从俄语句子生成「词形填空」练习题。

规则：
- 目标词只取 名词 / 形容词 / 动词（可用 `pos` 参数改）；
- 词形必须能被 pymorphy3 解析，且所有高分解析在 词性+格+数 上一致（`confident`），
  否则跳过——宁缺毋滥；
- 排除专名、缩写、不变格词（Fixd）以及「词形 == 原形」的平凡题（例如主格单数名词）；
- 句子里把目标词替换成 `___`，提示给原形（+ 可选中文释义），答案就是原句里的那个词形。

题目结构见 :class:`Question`；输出格式见 :mod:`yasno_drill.render`。
"""

from __future__ import annotations

import random
import re
from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .gloss import gloss_for
from .morph import Token, has_excluded_grammeme, tokenize

#: 默认出题词性
DEFAULT_POS = ("NOUN", "ADJF", "VERB")

#: 原形 -> 中文提示用的词性简称（VERB 在题面里显示为「动词」）
POS_HINT_ZH = {"NOUN": "名词", "ADJF": "形容词", "VERB": "动词"}

#: 句子切分（按句末标点 + 空白）
SENT_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")

#: 内置示范句子（原创，A1–B2），没有语料库/书也能立刻生成练习
SAMPLE_SENTENCES: List[Dict[str, str]] = [
    {"id": "b-0001", "ru": "Я читаю интересную книгу в библиотеке.", "zh": "我在图书馆读一本有趣的书。", "level": "A1", "domain": "daily"},
    {"id": "b-0002", "ru": "Мой брат работает в банке.", "zh": "我哥哥在银行工作。", "level": "A1", "domain": "business"},
    {"id": "b-0003", "ru": "Мы живём в большом городе.", "zh": "我们住在一座大城市里。", "level": "A1", "domain": "daily"},
    {"id": "b-0004", "ru": "Она купила свежий хлеб в магазине.", "zh": "她在商店买了新鲜面包。", "level": "A1", "domain": "daily"},
    {"id": "b-0005", "ru": "Вчера я встретил старого друга около метро.", "zh": "昨天我在地铁站附近遇到了一个老朋友。", "level": "A2", "domain": "daily"},
    {"id": "b-0006", "ru": "Студенты готовятся к экзамену в читальном зале.", "zh": "学生们在阅览室准备考试。", "level": "A2", "domain": "education"},
    {"id": "b-0007", "ru": "Мы поедем в Петербург на следующей неделе.", "zh": "我们下周去彼得堡。", "level": "A2", "domain": "travel"},
    {"id": "b-0008", "ru": "Если вы хотите хорошо говорить по-русски, нужно каждый день читать вслух.", "zh": "如果您想说好俄语，需要每天朗读。", "level": "B1", "domain": "language"},
    {"id": "b-0009", "ru": "Компания открыла новый офис в центре города.", "zh": "公司在市中心开设了新办公室。", "level": "B1", "domain": "business"},
    {"id": "b-0010", "ru": "Учитель объяснил новую тему очень понятно.", "zh": "老师把新课题讲得很清楚。", "level": "B1", "domain": "education"},
    {"id": "b-0011", "ru": "Переводчик должен передать не только смысл, но и интонацию оригинала.", "zh": "译者不仅要传达意思，还要传达原文的语气。", "level": "B2", "domain": "language"},
    {"id": "b-0012", "ru": "Дети играют во дворе с собакой.", "zh": "孩子们在院子里和狗玩。", "level": "A1", "domain": "daily"},
    {"id": "b-0013", "ru": "Я забыл ключи дома и ждал соседа на улице.", "zh": "我把钥匙忘在家里了，在街上等邻居。", "level": "A2", "domain": "daily"},
    {"id": "b-0014", "ru": "Врач посоветовал ему больше отдыхать и меньше работать.", "zh": "医生建议他多休息，少工作。", "level": "B1", "domain": "health"},
    {"id": "b-0015", "ru": "В прошлом году мы ездили на море и познакомились с интересными людьми.", "zh": "去年我们去海边，结识了一些有趣的人。", "level": "B1", "domain": "travel"},
    {"id": "b-0016", "ru": "Новая система позволяет быстро обрабатывать большие объёмы данных.", "zh": "新系统能够快速处理大量数据。", "level": "B2", "domain": "tech"},
]


@dataclass
class Question:
    """一道填空题。"""

    id: str
    sentence: str          # 原句
    prompt: str            # 挖空后的句子（___）
    word: str              # 答案（原句中的词形）
    lemma: str             # 原形
    pos: str               # pymorphy POS（NOUN/ADJF/VERB）
    pos_zh: str            # 词性中文（名词/形容词/动词）
    features: List[str]    # 语法特征中文列表（宾格/单数/阴性 ...）
    gloss: str = ""        # 原形的中文释义（可选）
    source: str = ""       # 句子 id（来自哪个语料/文章）
    level: str = ""
    domain: str = ""
    zh: str = ""           # 原句中文（给「看译文」提示用，题面默认不显示）
    # --- 以下为 0.2.0 新增：支持词库专项练习（重音 / 体对应 / 例句挖空） ---
    kind: str = "form"          # 题型：form（词形填空）/ stress / aspect / cloze
    instruction: str = ""       # 题面中文作答说明（空则由前端给默认说明）
    answer_display: str = ""    # 反馈里展示的标准答案（如带重音的词形；空则用 word）
    context_label: str = "原句"  # 反馈里 sentence 的标签（原句 / 例句 / 完整例句）
    extra: Dict[str, str] = field(default_factory=dict)  # 题型相关的附加元数据
    accepted: List[str] = field(default_factory=list)  # 等价答案（如比较级 красивей / 短尾变体）

    @property
    def cue(self) -> str:
        """题面提示，例如：``книга · 名词 · 书``。"""
        parts = [self.lemma, self.pos_zh]
        if self.gloss:
            parts.append(self.gloss)
        return " · ".join(p for p in parts if p)

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["cue"] = self.cue
        d["answer"] = self.word  # 导出给 TSV / JSON / HTML 用的标准字段名
        return d


def _normalize_sentence(s: Dict[str, object]) -> Dict[str, str]:
    return {
        "id": str(s.get("id", "") or ""),
        "ru": str(s.get("ru", "") or "").strip(),
        "zh": str(s.get("zh", "") or "").strip(),
        "level": str(s.get("level", "") or "").strip(),
        "domain": str(s.get("domain", "") or "").strip(),
    }


def sentences_from_text(text: str, prefix: str = "t") -> List[Dict[str, str]]:
    """把任意俄语文本切成句子（简单按句末标点切分）。"""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    chunks = [c.strip() for c in SENT_SPLIT_RE.split(text) if c and len(c.strip()) >= 8]
    return [
        {"id": "%s-%04d" % (prefix, i), "ru": c, "zh": "", "level": "", "domain": ""}
        for i, c in enumerate(chunks, 1)
    ]


def sentences_from_corpus(levels: Optional[Iterable[str]] = None) -> List[Dict[str, str]]:
    """从可选的 `yasno_corpus` 语料库取平行句；未安装时返回空列表。"""
    try:
        from ._paths import add_sibling_paths

        add_sibling_paths()
        from yasno_corpus import get_corpus  # type: ignore
    except Exception:
        return []
    try:
        rows = get_corpus().sentences()
    except Exception:
        return []
    wanted = {str(x).upper() for x in levels} if levels else None
    out: List[Dict[str, str]] = []
    for r in rows:
        lv = str(r.get("level", "") or "")
        if wanted and lv.upper() not in wanted:
            continue
        out.append(
            {
                "id": str(r.get("id", "")),
                "ru": str(r.get("ru", "")),
                "zh": str(r.get("zh", "")),
                "level": lv,
                "domain": str(r.get("domain", "") or ""),
            }
        )
    return out


def _candidate_tokens(sentence: str, pos: Sequence[str], min_len: int, skip_ambiguous: bool) -> List[Token]:
    out: List[Token] = []
    for tok in tokenize(sentence):
        if tok.pos not in pos:
            continue
        if has_excluded_grammeme(tok):
            continue
        if len(tok.text) < min_len or not tok.lemma:
            continue
        if skip_ambiguous and not tok.confident:
            continue
        # 平凡题：词形 == 原形（如主格单数），没有必要练
        if tok.text.casefold() == tok.lemma.casefold():
            continue
        # 需要解析出格/数（名词、形容词），或时态+（人称/性别）（动词）
        if tok.pos in ("NOUN", "ADJF"):
            if not (tok.case_zh and tok.number_zh):
                continue
        elif tok.pos == "VERB":
            if not tok.tense_zh:
                continue
            if tok.tense == "past":
                if not tok.number_zh:
                    continue
            elif not (tok.person_zh and tok.number_zh):
                continue
        if not tok.features_zh():
            continue
        out.append(tok)
    return out


def build_questions(
    sentences: Sequence[Dict[str, object]],
    count: int = 20,
    seed: Optional[int] = None,
    pos: Sequence[str] = DEFAULT_POS,
    gloss: bool = True,
    skip_ambiguous: bool = True,
    min_len: int = 3,
    max_per_sentence: int = 1,
) -> List[Question]:
    """从句子列表生成至多 `count` 道题（按 `seed` 洗牌，可复现）。"""
    if count <= 0:
        return []
    allowed = tuple(p for p in pos if p in POS_HINT_ZH)
    rng = random.Random(seed)
    pool: List[Tuple[Dict[str, str], Token]] = []
    for raw in sentences:
        sent = _normalize_sentence(raw)
        if not sent["ru"]:
            continue
        for tok in _candidate_tokens(sent["ru"], allowed, min_len, skip_ambiguous):
            pool.append((sent, tok))
    rng.shuffle(pool)
    picked: List[Question] = []
    per_sentence: Dict[str, int] = {}
    for sent, tok in pool:
        if len(picked) >= count:
            break
        sid = sent["id"] or sent["ru"]
        if per_sentence.get(sid, 0) >= max_per_sentence:
            continue
        per_sentence[sid] = per_sentence.get(sid, 0) + 1
        prompt = sent["ru"][: tok.start] + "___" + sent["ru"][tok.end:]
        q = Question(
            id="q-%04d" % (len(picked) + 1),
            sentence=sent["ru"],
            prompt=prompt,
            word=tok.text,
            lemma=tok.lemma,
            pos=tok.pos,
            pos_zh=POS_HINT_ZH.get(tok.pos, tok.pos_zh),
            features=tok.features_zh(),
            gloss=gloss_for(tok.lemma) if gloss else "",
            source=sent["id"],
            level=sent["level"],
            domain=sent["domain"],
            zh=sent["zh"],
        )
        picked.append(q)
    return picked


def normalize_answer(text: str) -> str:
    """判分用的归一化：大小写不敏感、ё→е、去掉组合重音符（U+0301）、去首尾空白与多余空格。"""
    s = (text or "").strip().casefold()
    s = s.replace("ё", "е").replace("\u0301", "")
    s = re.sub(r"\s+", " ", s)
    return s


def check_answer(question: Question, answer: str) -> bool:
    """判断用户输入是否正确（Ё/ё 宽容；等价变体也算对）。"""
    norm = normalize_answer(answer)
    if norm == normalize_answer(question.word):
        return True
    return any(norm == normalize_answer(alt) for alt in question.accepted)
