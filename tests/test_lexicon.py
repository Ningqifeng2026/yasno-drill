# -*- coding: utf-8 -*-
"""词库专项练习（yasno_drill.lexicon）的测试：合成词条部分不依赖 yasno_corpus，
真实词库部分在 yasno_corpus 可用时才运行（pytest.importorskip）。"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yasno_drill import Question, check_answer, normalize_answer, to_html  # noqa: E402
from yasno_drill.cli import main as cli_main  # noqa: E402
from yasno_drill.lexicon import (  # noqa: E402
    LEX_KINDS,
    aspect_question,
    build_lexicon_questions,
    cloze_question,
    comp_question,
    conj_questions,
    decl_questions,
    lexicon_entry_count,
    lexicon_info,
    lexicon_pool,
    load_lexicon_tsv,
    parse_kinds,
    past_questions,
    short_question,
    stress_index,
    stress_question,
    stressed,
    verb_conjugation_forms,
    verb_past_forms,
    vowel_ordinal,
)
from yasno_drill.render import TSV_COLUMNS, render  # noqa: E402


def _row(**kw):
    base = {
        "ru": "", "stress": "", "zh": "", "pos": "", "gender": "", "aspect": "", "pair": "",
        "level": "A2", "domain": "daily", "example_ru": "", "example_zh": "", "note": "",
        "source": "yasno-original", "status": "verified",
    }
    base.update(kw)
    return base


MILK = _row(ru="молоко", stress="6", zh="牛奶", pos="noun", gender="n", level="A1",
            example_ru="Дети пьют молоко на завтрак.", example_zh="孩子们早餐喝牛奶。")
DO = _row(ru="делать", stress="2", zh="做", pos="verb", aspect="ipf", pair="сделать",
          example_ru="Я делаю уроки каждый вечер.", example_zh="我每天晚上做作业。")
MADE = _row(ru="сделать", stress="3", zh="做完", pos="verb", aspect="pf", pair="делать",
            example_ru="Он уже сделал домашнее задание.", example_zh="他已经做完家庭作业了。")
BREAD = _row(ru="хлеб", stress="3", zh="面包", pos="noun", gender="m", level="A1",
             example_ru="На столе не было хлеба.", example_zh="桌上没有面包。")
BEAUTIFUL = _row(ru="красивый", stress="5", zh="美丽的", pos="adj", gender="m", level="A2",
                 example_ru="Это очень красивый город.", example_zh="这是一座非常美丽的城市。")


# ---------------------------------------------------------------- 重音工具

def test_stress_helpers():
    assert stress_index("молоко", "6") == 6
    assert stress_index("молоко", "0") == 0          # 无元音前置词
    assert stress_index("молоко", "3") == 0          # 指向辅音 л
    assert stress_index("молоко", "99") == 0
    assert stress_index("молоко", "bad") == 0
    assert stressed("молоко", "6") == "молоко\u0301"
    assert stressed("в", "0") == "в"
    assert vowel_ordinal("молоко", "6") == 3
    assert vowel_ordinal("молоко", "2") == 1
    assert vowel_ordinal("молоко", "0") == 0


def test_stress_question_synthetic():
    q = stress_question(MILK, "q-0001")
    assert q is not None and q.kind == "stress" and q.source == "lexicon"
    assert q.prompt == "молоко" and q.lemma == "молоко"
    assert q.word == "3" and q.answer_display == "молоко\u0301"
    assert q.instruction and q.context_label == "例句" and q.sentence == MILK["example_ru"]
    assert q.features == ["重音在第 3 个元音「о」"]
    assert q.pos == "NOUN" and q.pos_zh == "名词" and q.level == "A1"
    assert check_answer(q, "3") and check_answer(q, " 3 ") and not check_answer(q, "2")
    # cue 仍用「原形 · 词性 · 释义」格式
    assert q.cue == "молоко · 名词 · 牛奶"
    # 单音节、无重音、多词固定搭配不出重音题
    assert stress_question(_row(ru="дом", stress="2", zh="房子", pos="noun"), "q-1") is None
    assert stress_question(_row(ru="молоко", stress="0", zh="牛奶", pos="noun"), "q-1") is None
    assert stress_question(_row(ru="до свидания", stress="2", zh="再见", pos="phrase"), "q-1") is None


# ---------------------------------------------------------------- 体对应

def test_aspect_question_synthetic():
    by_ru = {"делать": DO, "сделать": MADE}
    q = aspect_question(DO, "q-0002", by_ru)
    assert q is not None and q.kind == "aspect"
    assert q.prompt == "делать → ___" and q.word == "сделать" and q.lemma == "делать"
    assert q.answer_display == "сде\u0301лать"  # 用对应词条的重音展示
    assert q.instruction == "写出体对应词（未完成体 → 完成体）。"
    assert q.features == ["未完成体 → 完成体", "做完"]
    assert q.extra == {"aspect": "ipf", "target_aspect": "pf", "pair_zh": "做完"}
    assert check_answer(q, "сделать") and check_answer(q, "СДЕЛАТЬ")
    # 方向反过来：完成体 → 未完成体
    back = aspect_question(MADE, "q-0003", by_ru)
    assert back is not None and back.word == "делать" and "完成体 → 未完成体" in back.instruction
    # 没有对应词 / 体未知 / 自己对应自己 → 不出题
    assert aspect_question(_row(ru="делать", stress="2", aspect="ipf", pair=""), "q-1", by_ru) is None
    assert aspect_question(_row(ru="делать", stress="2", aspect="", pair="сделать"), "q-1", by_ru) is None
    assert aspect_question(_row(ru="делать", stress="2", aspect="ipf", pair="делать"), "q-1", by_ru) is None


# ---------------------------------------------------------------- 例句挖空

def test_cloze_question_synthetic():
    q = cloze_question(BREAD, "q-0004")
    assert q is not None and q.kind == "cloze"
    assert q.lemma == "хлеб" and q.word == "хлеба" and q.answer_display == "хлеба"
    assert q.prompt == "На столе не было ___." and "___" in q.prompt
    assert q.sentence == BREAD["example_ru"] and q.context_label == "完整例句"
    assert q.instruction and q.features == ["名词", "阳性"]
    assert check_answer(q, "хлеба") and not check_answer(q, "хлеб")
    # 例句里就是原形 → 太简单，跳过
    assert cloze_question(dict(BREAD, example_ru="Утром мы едим хлеб с маслом."), "q-1") is None
    # 例句里找不到目标词 / 没有例句 → 跳过
    assert cloze_question(dict(BREAD, example_ru="Это очень вкусно."), "q-1") is None
    assert cloze_question(dict(BREAD, example_ru=""), "q-1") is None


# ---------------------------------------------------------------- 0.3.0：名词变格 / 比较级 / 短尾

def test_decl_questions_synthetic():
    qs = decl_questions(MILK)
    slots = {(q.extra["case"], q.extra["number"]): q for q in qs}
    assert slots[("gent", "sing")].word == "молока"
    assert slots[("datv", "sing")].word == "молоку"
    assert slots[("ablt", "sing")].word == "молоком"
    assert slots[("loct", "sing")].word == "молоке"
    # 主格单数 / 同形的宾格不考；молоко 是单数-only，不出复数格子
    assert ("nomn", "sing") not in slots and ("accs", "sing") not in slots
    assert all(num == "sing" for _, num in slots)
    q = slots[("gent", "sing")]
    assert q.kind == "decl" and q.source == "lexicon"
    assert q.prompt == "молоко → ___" and q.lemma == "молоко" and q.answer_display == "молока"
    assert "属格单数" in q.instruction and "родительный падеж" in q.instruction
    assert q.features == ["属格单数", "中性"] and q.context_label == "例句"
    assert q.gloss == "牛奶" and q.zh == MILK["example_zh"]
    assert check_answer(q, "молока") and not check_answer(q, "молоко")
    # 变格名词也有复数格子（хлеб 的属格复数 хлебов）
    khleb = {(x.extra["case"], x.extra["number"]): x for x in decl_questions(BREAD)}
    assert khleb[("gent", "plur")].word == "хлебов"
    assert khleb[("gent", "sing")].word == "хлеба"
    # 不变格词 / 非名词不出题
    assert decl_questions(_row(ru="кофе", stress="4", zh="咖啡", pos="noun", gender="m")) == []
    assert decl_questions(DO) == []


def test_comp_and_short_questions_synthetic():
    comp = comp_question(BEAUTIFUL, "q-1")
    assert comp is not None and comp.kind == "comp"
    assert comp.prompt == "красивый → ___" and comp.word == "красивее" and comp.lemma == "красивый"
    assert comp.accepted == ["красивей", "краше"]  # -ей / 异干变体：等价写法
    assert comp.features == ["比较级", "也可：красивей / краше"]
    assert comp.instruction == "写出形容词的比较级（сравнительная степень）。"
    assert check_answer(comp, "красивее") and check_answer(comp, "красивей") and check_answer(comp, "КРАШЕ")
    assert not check_answer(comp, "красивеее") and not check_answer(comp, "")
    short_m = short_question(BEAUTIFUL, "q-2", gender="masc")
    assert short_m is not None and short_m.kind == "short" and short_m.word == "красив"
    assert short_m.features == ["短尾形式", "阳性"] and "阳性" in short_m.instruction
    assert short_m.extra == {"form": "красив", "gender": "masc"}
    assert short_question(BEAUTIFUL, "q-3", gender="femn").word == "красива"
    assert short_question(BEAUTIFUL, "q-4", gender="neut").word == "красиво"
    assert short_question(BEAUTIFUL, "q-5", gender="plur").word == "красивы"
    # 默认性别按原形稳定选择（不传 rng，同一个词两次结果一致）
    d1 = short_question(BEAUTIFUL, "q-6")
    d2 = short_question(BEAUTIFUL, "q-7")
    assert d1 is not None and d1.word == d2.word and d1.extra["gender"] in {"masc", "femn", "neut", "plur"}
    # 非形容词 / 关系形容词不出题
    assert comp_question(MILK, "q-1") is None and short_question(MILK, "q-1") is None
    assert comp_question(_row(ru="русский", stress="2", zh="俄语的", pos="adj"), "q-1") is None
    # 词典漏标 Qual 的常用性质形容词（родной / гордый）仍能出题
    assert comp_question(_row(ru="родной", stress="5", zh="亲的", pos="adj"), "q-1").word == "роднее"
    assert short_question(_row(ru="гордый", stress="2", zh="骄傲的", pos="adj"), "q-1", gender="masc").word == "горд"


def test_conj_and_past_questions_synthetic():
    # 未完成体：现在时变位（я делаю … они делают）
    conj = {(q.extra["person"], q.extra["number"]): q for q in conj_questions(DO)}
    assert len(conj) == 6 and all(q.kind == "conj" for q in conj.values())
    assert conj[("1per", "sing")].word == "делаю"
    assert conj[("2per", "sing")].word == "делаешь"
    assert conj[("3per", "sing")].word == "делает"
    assert conj[("1per", "plur")].word == "делаем"
    assert conj[("2per", "plur")].word == "делаете"
    assert conj[("3per", "plur")].word == "делают"
    q = conj[("1per", "sing")]
    assert q.prompt == "делать → я ___" and q.lemma == "делать" and q.answer_display == "делаю"
    assert q.instruction == "写出动词的现在时第一人称单数形式（настоящее время, 1-е лицо единственное число）。"
    assert q.features == ["现在时", "第一人称单数"] and q.context_label == "例句"
    assert q.extra == {"tense": "pres", "person": "1per", "number": "sing", "form": "делаю"}
    assert q.gloss == "做" and q.zh == DO["example_zh"] and q.pos == "VERB" and q.pos_zh == "动词"
    assert check_answer(q, "делаю") and check_answer(q, "ДЕЛАЮ") and not check_answer(q, "делаешь")
    # 完成体：将来时变位（сделаю … сделают），指令标将来时
    made = {(x.extra["person"], x.extra["number"]): x for x in conj_questions(MADE)}
    assert made[("1per", "sing")].word == "сделаю" and made[("3per", "plur")].word == "сделают"
    assert made[("1per", "sing")].extra["tense"] == "futr"
    assert "将来时第一人称单数" in made[("1per", "sing")].instruction
    # 过去时：阳性 / 阴性 / 中性 / 复数
    past = {x.extra["gender"]: x for x in past_questions(DO)}
    assert len(past) == 4 and all(x.kind == "past" for x in past.values())
    assert past["masc"].word == "делал" and past["femn"].word == "делала"
    assert past["neut"].word == "делало" and past["plur"].word == "делали"
    pm = past["masc"]
    assert pm.prompt == "делать → ___" and pm.features == ["过去时", "阳性"]
    assert pm.instruction == "写出动词的过去时阳性形式（прошедшее время, мужской род）。"
    assert pm.extra == {"gender": "masc", "form": "делал"}
    assert check_answer(pm, "делал") and not check_answer(pm, "делала")
    made_past = {x.extra["gender"]: x.word for x in past_questions(MADE)}
    assert made_past == {"masc": "сделал", "femn": "сделала", "neut": "сделало", "plur": "сделали"}
    # 非动词 / 无解析 → 不出题
    assert conj_questions(MILK) == [] and past_questions(BEAUTIFUL) == []
    # pymorphy 对不认识的 -ть 形式会猜词形；拿解析不成动词的词（名词）验证跳过
    assert conj_questions(_row(ru="молоко", pos="verb", aspect="ipf")) == []
    assert past_questions(_row(ru="молоко", pos="verb")) == []
    # 底层解析：6 人称格子 + 4 个过去时格子
    forms = verb_conjugation_forms("делать", "ipf")
    assert [t for t, _, _, _ in forms] == ["pres"] * 6
    assert forms[0][3][0] == "делаю" and len(verb_past_forms("делать")) == 4


# ---------------------------------------------------------------- 题型解析 / 抽样 / 判分兼容

def test_parse_kinds():
    assert parse_kinds(None) == list(LEX_KINDS)
    assert parse_kinds("stress,aspect") == ["stress", "aspect"]
    assert parse_kinds("重音，体,挖空") == ["stress", "aspect", "cloze"]
    assert parse_kinds(("aspect", "aspect", "cloze")) == ["aspect", "cloze"]
    assert parse_kinds("") == list(LEX_KINDS)
    with pytest.raises(ValueError):
        parse_kinds("stress,bogus")


def test_normalize_answer_ignores_stress_mark():
    assert normalize_answer("молоко\u0301") == normalize_answer("молоко") == "молоко"
    q = Question(id="q-1", sentence="Он сделал это.", prompt="Он ___ это.", word="сделал",
                 lemma="сделать", pos="VERB", pos_zh="动词", features=[])
    assert check_answer(q, "сде́лал") and check_answer(q, "СДЕЛАЛ")


def test_build_lexicon_questions_synthetic_rows():
    rows = [MILK, DO, MADE, BREAD, BEAUTIFUL]
    qs = build_lexicon_questions(count=10, seed=5, rows=rows)
    kinds = [q.kind for q in qs]
    # 合成数据里八种题型都能出：重音 / 体对应 / 挖空 / 变格 / 比较级 / 短尾 / 动词变位 / 过去时
    assert set(kinds) == set(LEX_KINDS)
    assert [q.id for q in qs] == ["q-%04d" % i for i in range(1, len(qs) + 1)]
    # seed 可复现
    assert [q.to_dict() for q in qs] == [q.to_dict() for q in build_lexicon_questions(count=10, seed=5, rows=rows)]
    # 按题型过滤、按难度过滤
    only_aspect = build_lexicon_questions(count=5, seed=1, kinds=("aspect",), rows=rows)
    assert len(only_aspect) == 2 and all(q.kind == "aspect" for q in only_aspect)
    a1 = build_lexicon_questions(count=10, seed=1, levels=("A1",), rows=rows)
    assert a1 and all(q.level == "A1" for q in a1)
    assert build_lexicon_questions(count=0, rows=rows) == []
    assert build_lexicon_questions(count=5, seed=1, levels=("C2",), rows=rows) == []
    pools = lexicon_pool(None, rows=rows)
    assert set(pools) == set(LEX_KINDS) and all(pools[k] for k in LEX_KINDS)


def test_lexicon_question_renders_html_and_tsv():
    rows = [MILK, DO, MADE, BREAD]
    qs = build_lexicon_questions(count=6, seed=5, rows=rows)
    page = to_html(qs, title="词库专项测试")
    assert page.startswith("<!DOCTYPE html>") and "词库专项测试" in page and "俄语词形填空" in page
    assert '"kind": "stress"' in page or '"kind":"stress"' in page
    # JSON 往返后 answer_display / instruction / kind 都在
    data = json.loads(render(qs, "json"))
    assert {"kind", "instruction", "answer_display", "context_label", "extra"} <= set(data[0])
    # TSV 追加了新列且旧列顺序不变
    lines = render(qs, "tsv").strip("\n").split("\n")
    assert lines[0] == "\t".join(TSV_COLUMNS)
    assert TSV_COLUMNS[:8] == ("id", "prompt", "cue", "answer", "features", "gloss", "source", "sentence")
    assert TSV_COLUMNS[8:] == ("kind", "answer_display", "instruction")


# ---------------------------------------------------------------- 真实词库（需要 yasno_corpus）

def _require_corpus():
    pytest.importorskip("yasno_corpus", reason="需要 yasno_corpus 才能测真实词库")


def test_lexicon_real_corpus_pools():
    _require_corpus()
    assert lexicon_entry_count() >= 1500
    info = lexicon_info()
    assert info["available"] and info["entries"] == lexicon_entry_count()
    pools = info["pools"]
    assert pools["stress"] >= 1000 and pools["aspect"] >= 400 and pools["cloze"] >= 500
    assert pools["decl"] >= 1000 and pools["comp"] >= 200 and pools["short"] >= 200
    assert pools["conj"] >= 3000 and pools["past"] >= 2000
    # 真实抽题：八种题型都出现、可判分、约束成立
    qs = build_lexicon_questions(count=18, seed=11)
    assert len(qs) == 18 and {q.kind for q in qs} == set(LEX_KINDS)
    for q in qs:
        assert q.source == "lexicon" and q.instruction and q.gloss and q.level and q.domain
        assert check_answer(q, q.word)
        for alt in q.accepted:
            assert check_answer(q, alt)
        if q.kind == "stress":
            assert q.word.isdigit() and q.answer_display != q.prompt
            assert q.answer_display.replace("\u0301", "") == q.prompt
        elif q.kind == "aspect":
            assert "___" in q.prompt and q.word != q.lemma
        elif q.kind == "cloze":
            assert "___" in q.prompt and q.word in q.sentence
            assert q.word.casefold() != q.lemma.casefold()
            assert "___" not in q.word
        elif q.kind == "decl":
            assert q.prompt == "%s → ___" % q.lemma and q.word != q.lemma.casefold()
            assert q.extra["case"] in {"nomn", "gent", "datv", "accs", "ablt", "loct"}
            assert q.extra["number"] in {"sing", "plur"} and q.word == q.extra["form"]
            assert q.features and q.features[0].endswith(("单数", "复数"))
        elif q.kind == "comp":
            assert q.prompt == "%s → ___" % q.lemma and q.word != q.lemma.casefold()
            assert q.word == q.extra["form"] and q.pos == "ADJF"
            assert not q.word.startswith("по")
        elif q.kind == "conj":
            assert q.prompt.startswith(q.lemma + " → ") and q.prompt.endswith(" ___")
            pron = q.prompt[len(q.lemma) + 3:-4]
            assert pron in {"я", "ты", "он/она", "мы", "вы", "они"}
            assert q.extra["tense"] in {"pres", "futr", "both"}
            assert q.extra["person"] in {"1per", "2per", "3per"}
            assert q.extra["number"] in {"sing", "plur"}
            assert q.word == q.extra["form"] and q.word != q.lemma
            assert q.pos == "VERB" and q.features[0] in {"现在时", "将来时", "现在时/将来时"}
        elif q.kind == "past":
            assert q.prompt == "%s → ___" % q.lemma
            assert q.extra["gender"] in {"masc", "femn", "neut", "plur"}
            assert q.word == q.extra["form"] and q.word != q.lemma
            assert q.pos == "VERB" and q.features[0] == "过去时"
            assert q.features[1] in {"阳性", "阴性", "中性", "复数"}
        else:  # short
            assert q.kind == "short" and q.word != q.lemma.casefold()
            assert q.extra["gender"] in {"masc", "femn", "neut", "plur"}
            assert q.word == q.extra["form"] and q.features[0] == "短尾形式"
    assert [q.to_dict() for q in qs] == [q.to_dict() for q in build_lexicon_questions(count=18, seed=11)]
    # 难度 / 领域过滤
    a1 = lexicon_pool(("stress",), levels=("A1",))["stress"]
    assert a1 and all(q.level == "A1" for q in a1)
    travel = lexicon_pool(None, domains=("travel",))
    assert all(q.domain == "travel" for k in travel for q in travel[k])


def test_lexicon_cli_generate(tmp_path, capsys):
    _require_corpus()
    out = tmp_path / "lex.tsv"
    rc = cli_main(["generate", "--source", "lexicon", "--kinds", "stress,aspect,cloze",
                   "--count", "9", "--seed", "2", "--out", str(out)])
    text = capsys.readouterr().out
    assert rc == 0 and "来源：lexicon" in text and "已生成 9 道题" in text
    lines = out.read_text(encoding="utf-8").strip("\n").split("\n")
    assert lines[0] == "\t".join(TSV_COLUMNS) and len(lines) == 10
    kinds = {line.split("\t")[TSV_COLUMNS.index("kind")] for line in lines[1:]}
    assert kinds == {"stress", "aspect", "cloze"}

    html = tmp_path / "lex.html"
    rc = cli_main(["generate", "--source", "lexicon", "--kinds", "重音,挖空", "--count", "4",
                   "--seed", "2", "--levels", "A1,A2", "--out", str(html)])
    capsys.readouterr()
    assert rc == 0
    page = html.read_text(encoding="utf-8")
    assert "Yasno Drill · 词库专项练习" in page
    assert "重音在第几个元音上" in page and "根据原形和词义" in page
    data = json.loads(render(build_lexicon_questions(count=4, seed=2, kinds=("stress", "cloze")), "json"))
    assert len(data) == 4


def test_lexicon_cli_errors(tmp_path, capsys):
    _require_corpus()
    # 非法题型 → 2
    assert cli_main(["generate", "--source", "lexicon", "--kinds", "bogus", "--out", str(tmp_path / "a.html")]) == 2
    # 难度过滤后为空 → 3
    assert cli_main(["generate", "--source", "lexicon", "--levels", "Z9", "--out", str(tmp_path / "b.html")]) == 3
    # 领域过滤后为空 → 3
    assert cli_main(["generate", "--source", "lexicon", "--domains", "nope", "--out", str(tmp_path / "c.html")]) == 3
    capsys.readouterr()


def test_cli_info_reports_lexicon(capsys):
    _require_corpus()
    assert cli_main(["info", "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["lexicon"]["available"] is True and info["lexicon"]["entries"] >= 1500
    assert cli_main(["info"]) == 0
    out = capsys.readouterr().out
    assert "yasno_corpus 词库" in out and "重音填空" in out


# ---------------------------------------------------------------- 0.4.0：生词表（--words）联动

def test_words_filter_and_read_words_file(tmp_path):
    from yasno_drill.cli import read_words_file
    from yasno_drill.lexicon import build_lexicon_questions, lexicon_pool

    rows = [MILK, DO, MADE, BREAD, BEAUTIFUL]
    pools = lexicon_pool(rows=rows, words=["молоко", "красивый"])
    assert pools["stress"] and all(q.lemma in ("молоко", "красивый") for q in pools["stress"])
    assert all(q.lemma in ("молоко", "красивый") for k in LEX_KINDS for q in pools[k])
    # 大小写 / ё→е 归一生效
    qs = build_lexicon_questions(count=10, seed=1, rows=rows, words=["МОЛОКО"])
    assert qs and all(q.lemma == "молоко" for q in qs)
    # 词表里没有匹配 → 空
    assert build_lexicon_questions(count=10, seed=1, rows=rows, words=["нет такого"]) == []
    # 词表文件：每行一个（可以带注释 / 空行）
    p = tmp_path / "w.txt"
    p.write_text("молоко\n# 注释\n\nкрасивый\n", encoding="utf-8")
    assert read_words_file(str(p)) == ["молоко", "красивый"]
    # 带表头的 TSV：取 ru / lemma / word 列
    p2 = tmp_path / "w.tsv"
    p2.write_text("ru\tzh\nмолоко\t牛奶\nкрасивый\t美丽的\n", encoding="utf-8")
    assert read_words_file(str(p2)) == ["молоко", "красивый"]
    p3 = tmp_path / "w3.tsv"
    p3.write_text("lemma\taccented\nхлеб\tхлеб\n", encoding="utf-8")
    assert read_words_file(str(p3)) == ["хлеб"]
    # 第一列带空格时取第一个词
    p4 = tmp_path / "w4.txt"
    p4.write_text("красивый (美丽的)\n", encoding="utf-8")
    assert read_words_file(str(p4)) == ["красивый"]


def _write_lexicon_tsv(path, rows):
    cols = list(rows[0].keys())
    lines = ["\t".join(cols)]
    lines += ["\t".join(str(r.get(c, "")) for c in cols) for r in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_load_lexicon_tsv(tmp_path):
    p = tmp_path / "lex.tsv"
    _write_lexicon_tsv(p, [MILK, BEAUTIFUL])
    rows = load_lexicon_tsv(str(p))
    assert [r["ru"] for r in rows] == ["молоко", "красивый"]
    assert rows[0]["stress"] == "6" and rows[0]["gender"] == "n"
    # 带 BOM 也能读；空行 / 无 ru 的行跳过；缺列报 ValueError；读不了报 OSError
    p2 = tmp_path / "bom.tsv"
    p2.write_bytes(b"\xef\xbb\xbf" + "ru\tstress\tzh\n\n\t3\t\nмолоко\t6\t牛奶\n".encode("utf-8"))
    assert [r["ru"] for r in load_lexicon_tsv(str(p2))] == ["молоко"]
    p3 = tmp_path / "onlyzh.tsv"
    p3.write_text("zh\tru\n牛奶\tмолоко\n", encoding="utf-8")
    with pytest.raises(ValueError, match="stress"):
        load_lexicon_tsv(str(p3))
    with pytest.raises(OSError):
        load_lexicon_tsv(str(tmp_path / "missing.tsv"))


def test_cli_lexicon_words_file(tmp_path, monkeypatch):
    lex = tmp_path / "lex.tsv"
    _write_lexicon_tsv(lex, [MILK, DO, MADE, BREAD, BEAUTIFUL])
    words = tmp_path / "words.txt"
    words.write_text("красивый\nмолоко\n", encoding="utf-8")
    out = tmp_path / "q.json"
    # --lexicon 指定自定义词库 TSV：不需要 yasno-corpus（CI 里也能真实跑 --words 路径）
    rc = cli_main(["generate", "--source", "lexicon", "--lexicon", str(lex), "--words", str(words),
                   "--count", "8", "--seed", "3", "--format", "json", "--out", str(out)])
    assert rc == 0
    qs = json.loads(out.read_text(encoding="utf-8"))
    assert qs and all(q["lemma"] in ("красивый", "молоко") for q in qs)
    # 不用 --words：全部词条都能从 --lexicon 出题
    out2 = tmp_path / "all.json"
    rc = cli_main(["generate", "--source", "lexicon", "--lexicon", str(lex), "--kinds", "stress",
                   "--count", "10", "--seed", "1", "--format", "json", "--out", str(out2)])
    assert rc == 0
    qs2 = json.loads(out2.read_text(encoding="utf-8"))
    assert qs2 and all(q["kind"] == "stress" for q in qs2)
    assert {q["lemma"] for q in qs2} <= {"молоко", "красивый", "делать", "сделать"}
    # 空词表 / 读不了的词表 -> 退出码 2
    empty = tmp_path / "empty.txt"
    empty.write_text("\n# only comment\n", encoding="utf-8")
    assert cli_main(["generate", "--source", "lexicon", "--lexicon", str(lex), "--words", str(empty),
                     "--count", "4"]) == 2
    assert cli_main(["generate", "--source", "lexicon", "--lexicon", str(lex), "--words",
                     str(tmp_path / "missing.txt"), "--count", "4"]) == 2
    # 读不了 / 缺列 / 没有词条的 --lexicon 文件 -> 退出码 3
    assert cli_main(["generate", "--source", "lexicon", "--lexicon", str(tmp_path / "missing.tsv"),
                     "--count", "4"]) == 3
    bad = tmp_path / "bad.tsv"
    bad.write_text("ru\tzh\nмолоко\t牛奶\n", encoding="utf-8")
    assert cli_main(["generate", "--source", "lexicon", "--lexicon", str(bad), "--count", "4"]) == 3
    header_only = tmp_path / "header_only.tsv"
    header_only.write_text("ru\tstress\n", encoding="utf-8")
    assert cli_main(["generate", "--source", "lexicon", "--lexicon", str(header_only), "--count", "4"]) == 3
    # 既没有 --lexicon 又没有 yasno_corpus -> 退出码 3
    monkeypatch.setattr("yasno_drill.cli.lexicon_available", lambda: False)
    assert cli_main(["generate", "--source", "lexicon", "--count", "4", "--out", str(tmp_path / "x.html")]) == 3
