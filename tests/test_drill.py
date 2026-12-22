# -*- coding: utf-8 -*-
"""yasno_drill 的单元测试（不依赖 yasno_corpus / yasno_reader，二者存在时才有额外用例）。"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from yasno_drill import (  # noqa: E402
    SAMPLE_SENTENCES,
    Question,
    build_questions,
    check_answer,
    normalize_answer,
    sentences_from_text,
    to_html,
    to_json,
    to_tsv,
)
from yasno_drill.cli import main as cli_main  # noqa: E402
from yasno_drill.generator import sentences_from_corpus  # noqa: E402
from yasno_drill.gloss import gloss_for  # noqa: E402
from yasno_drill.morph import parse_word, tokenize  # noqa: E402
from yasno_drill.render import TSV_COLUMNS, render  # noqa: E402


# ---------------------------------------------------------------- morph

def test_parse_word_noun():
    tok = parse_word("книгу")
    assert tok.pos == "NOUN" and tok.lemma == "книга"
    assert tok.case == "accs" and tok.case_zh == "宾格"
    assert tok.number == "sing" and tok.number_zh == "单数"
    assert tok.gender == "femn" and tok.gender_zh == "阴性"
    assert tok.confident is True
    assert tok.features_zh() == ["宾格", "单数", "阴性"]


def test_parse_word_adj_and_verb():
    adj = parse_word("новую")
    assert adj.pos == "ADJF" and adj.lemma == "новый" and adj.case_zh == "宾格"
    verb = parse_word("читает")
    assert verb.pos == "VERB" and verb.lemma == "читать"
    assert verb.tense == "pres" and verb.tense_zh == "现在时"
    assert verb.person_zh == "第三人称" and verb.number_zh == "单数"
    assert verb.features_zh() == ["现在时", "第三人称", "单数"]


def test_parse_word_past_verb_and_empty():
    tok = parse_word("посоветовал")
    assert tok.pos == "VERB" and tok.tense == "past"
    assert tok.features_zh() == ["过去时", "阳性", "单数"]
    assert parse_word("") is None
    assert parse_word("   ") is None


def test_tokenize_offsets():
    text = "Привет, мир!"
    toks = tokenize(text)
    assert [t.text for t in toks] == ["Привет", "мир"]
    assert text[toks[0].start:toks[0].end] == "Привет"
    assert text[toks[1].start:toks[1].end] == "мир"


# ---------------------------------------------------------------- generator

def test_build_questions_from_builtin():
    qs = build_questions(SAMPLE_SENTENCES, count=10, seed=7)
    assert len(qs) == 10
    ids = [q.id for q in qs]
    assert len(set(ids)) == len(ids)
    for q in qs:
        assert "___" in q.prompt
        assert q.word in q.sentence
        assert "__" not in q.prompt.replace("___", "")
        assert q.pos in ("NOUN", "ADJF", "VERB")
        assert q.features
        # 平凡题被排除：答案词形不能和原形一样
        assert q.word.casefold() != q.lemma.casefold()
        assert q.source


def test_build_questions_deterministic_with_seed():
    a = build_questions(SAMPLE_SENTENCES, count=8, seed=123)
    b = build_questions(SAMPLE_SENTENCES, count=8, seed=123)
    c = build_questions(SAMPLE_SENTENCES, count=8, seed=124)
    assert [(q.prompt, q.word) for q in a] == [(q.prompt, q.word) for q in b]
    assert [(q.prompt, q.word) for q in a] != [(q.prompt, q.word) for q in c]


def test_build_questions_count_and_pos_filter():
    qs = build_questions(SAMPLE_SENTENCES, count=6, seed=1, pos=("NOUN",))
    assert len(qs) == 6 and all(q.pos == "NOUN" for q in qs)
    assert all(q.pos_zh == "名词" for q in qs)
    assert build_questions(SAMPLE_SENTENCES, count=0) == []


def test_build_questions_max_per_sentence():
    sent = [{"id": "s-1", "ru": "Я читаю интересную книгу в библиотеке."}]
    qs = build_questions(sent, count=10, seed=1)
    assert len(qs) == 1
    assert qs[0].source == "s-1"


def test_build_questions_skips_indeclinable_and_trivial():
    # кофе / кафе 是不变格（Fixd），没有可练的名词词形
    assert build_questions([{"id": "x", "ru": "Я пью кофе в кафе."}], count=10, seed=1,
                           pos=("NOUN",)) == []
    # 主格单数 == 原形，属于平凡题
    assert build_questions([{"id": "y", "ru": "Книга лежит."}], count=10, seed=1,
                           pos=("NOUN",)) == []


def test_build_questions_skips_ambiguous():
    # «мыла» 的高分解析不唯一（мыло 名词属格 / мыть 动词过去时），默认跳过
    qs = build_questions([{"id": "a", "ru": "Мама мыла раму."}], count=5, seed=1,
                         max_per_sentence=5)
    assert all(q.word != "мыла" for q in qs)
    # 允许歧义时才会把 мыла 当候选
    qs2 = build_questions([{"id": "a", "ru": "Мама мыла раму."}], count=5, seed=1,
                          skip_ambiguous=False, max_per_sentence=5)
    assert any(q.word == "мыла" for q in qs2)


def test_sentences_from_text():
    rows = sentences_from_text("Привет, как дела? Я читаю книгу. Это третье предложение! А?")
    text = [r["ru"] for r in rows]
    assert text == ["Привет, как дела?", "Я читаю книгу.", "Это третье предложение!"]
    assert rows[0]["id"] == "t-0001" and rows[2]["id"] == "t-0003"
    assert sentences_from_text("") == []


def test_sentences_from_corpus_optional():
    pytest.importorskip("yasno_corpus")
    rows = sentences_from_corpus()
    assert rows and all("ru" in r and "id" in r for r in rows)
    only_a2 = sentences_from_corpus(levels=["A2"])
    assert all(r["level"] == "A2" for r in only_a2)


# ---------------------------------------------------------------- 判分 / 提示

def test_normalize_answer_and_check_answer():
    assert normalize_answer("  Ёлка  ") == "елка"
    assert normalize_answer("ЖИВЁМ") == "живем"
    q = next(q for q in build_questions(SAMPLE_SENTENCES, count=20, seed=1) if "ё" in q.word.lower())
    assert check_answer(q, q.word) is True
    assert check_answer(q, q.word.upper()) is True
    assert check_answer(q, q.word.replace("ё", "е").replace("Ё", "Е")) is True
    assert check_answer(q, "неверно") is False


def test_question_cue():
    q = Question(id="q-1", sentence="s", prompt="s", word="w", lemma="книга",
                 pos="NOUN", pos_zh="名词", features=["宾格"], gloss="书")
    assert q.cue == "книга · 名词 · 书"
    q2 = Question(id="q-2", sentence="s", prompt="s", word="w", lemma="книга",
                  pos="NOUN", pos_zh="名词", features=["宾格"])
    assert q2.cue == "книга · 名词"
    assert q.to_dict()["cue"] == "книга · 名词 · 书"


def test_gloss_for_returns_string():
    assert isinstance(gloss_for("книга"), str)
    assert gloss_for("") == ""


# ---------------------------------------------------------------- 渲染

def test_to_tsv_columns_and_cleaning():
    qs = build_questions(SAMPLE_SENTENCES, count=5, seed=2)
    tsv = to_tsv(qs)
    lines = tsv.strip("\n").split("\n")
    assert lines[0] == "\t".join(TSV_COLUMNS)
    assert len(lines) == 6
    for line in lines[1:]:
        cells = line.split("\t")
        assert len(cells) == len(TSV_COLUMNS)
        assert "\n" not in line and "\r" not in line
    # 带制表符/换行的字段会被清洗掉
    dirty = Question(id="q-1", sentence="a\tb\nc", prompt="p\tq", word="w", lemma="l",
                     pos="NOUN", pos_zh="名词", features=["宾格", "单数"])
    row = to_tsv([dirty]).strip("\n").split("\n")[1].split("\t")
    assert len(row) == len(TSV_COLUMNS)
    assert row[TSV_COLUMNS.index("sentence")] == "a b c"


def test_to_json_structure():
    qs = build_questions(SAMPLE_SENTENCES, count=4, seed=2)
    data = json.loads(to_json(qs))
    assert len(data) == 4
    assert {"id", "prompt", "cue", "answer", "lemma", "features", "gloss", "sentence", "source"} <= set(data[0])


def test_to_html_contains_quiz_and_escapes_script():
    qs = build_questions(SAMPLE_SENTENCES, count=3, seed=2)
    page = to_html(qs, title="测试标题")
    assert "<!DOCTYPE html>" in page and "测试标题" in page and "俄语词形填空" in page
    assert "QUESTIONS" in page and qs[0].prompt.split("___")[0][:5] in page
    # 恶意文本不能闭合 <script>
    bad = Question(id="q-9", sentence="x </script><script>alert(1)</script>", prompt="x ___",
                   word="w", lemma="l", pos="NOUN", pos_zh="名词", features=["宾格"])
    page2 = to_html([bad])
    assert page2.count("</script>") == 1
    assert "</script><script>alert" not in page2


def test_render_formats_and_unknown():
    qs = build_questions(SAMPLE_SENTENCES, count=2, seed=2)
    assert render(qs, "tsv").startswith("id\t")
    assert json.loads(render(qs, "json"))[0]["id"] == "q-0001"
    assert render(qs, "html").lstrip().startswith("<!DOCTYPE html>")
    with pytest.raises(ValueError):
        render(qs, "xml")


# ---------------------------------------------------------------- CLI

def test_cli_generate_html(tmp_path, capsys):
    out = tmp_path / "d.html"
    rc = cli_main(["generate", "--source", "builtin", "--count", "6", "--seed", "5", "--out", str(out)])
    text = capsys.readouterr().out
    assert rc == 0
    assert "已生成 6 道题" in text and "builtin" in text
    page = out.read_text(encoding="utf-8")
    assert page.startswith("<!DOCTYPE html>") and "俄语词形填空" in page


def test_cli_generate_tsv_and_json(tmp_path):
    tsv = tmp_path / "d.tsv"
    js = tmp_path / "d.json"
    assert cli_main(["generate", "--source", "builtin", "--count", "4", "--seed", "1", "--out", str(tsv)]) == 0
    assert cli_main(["generate", "--source", "builtin", "--count", "4", "--seed", "1", "--out", str(js)]) == 0
    lines = tsv.read_text(encoding="utf-8").strip("\n").split("\n")
    assert lines[0] == "\t".join(TSV_COLUMNS) and len(lines) == 5
    data = json.loads(js.read_text(encoding="utf-8"))
    assert len(data) == 4 and data[0]["answer"] in data[0]["sentence"]


def test_cli_generate_from_text_file(tmp_path):
    src = tmp_path / "book.txt"
    src.write_text("Я читаю интересную книгу. Мой брат работает в банке. Мы живём в большом городе.",
                   encoding="utf-8")
    out = tmp_path / "t.json"
    rc = cli_main(["generate", "--source", "text", "--file", str(src), "--only", "nouns",
                   "--count", "5", "--seed", "3", "--out", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data and all(d["pos"] == "NOUN" for d in data)
    assert all(d["source"].startswith("t-") for d in data)


def test_cli_errors(tmp_path, capsys):
    # --source text 缺 --file
    assert cli_main(["generate", "--source", "text", "--out", str(tmp_path / "a.html")]) == 2
    # --only 非法词性
    assert cli_main(["generate", "--source", "builtin", "--only", "bogus", "--out", str(tmp_path / "b.html")]) == 2
    # --format 非法
    assert cli_main(["generate", "--source", "builtin", "--format", "xml", "--out", str(tmp_path / "c.html")]) == 2
    # 文件不存在
    assert cli_main(["generate", "--source", "text", "--file", str(tmp_path / "nope.txt")]) == 2
    # 没有可用句子（难度过滤后为空）→ 3
    assert cli_main(["generate", "--source", "builtin", "--levels", "Z9", "--out", str(tmp_path / "d.html")]) == 3
    assert cli_main(["generate", "--source", "corpus", "--levels", "Z9", "--out", str(tmp_path / "e.html")]) == 3
    capsys.readouterr()


def test_cli_info(capsys):
    assert cli_main(["info", "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["name"] == "yasno-drill" and info["pymorphy3"] is True
    assert info["builtin_sentences"] == len(SAMPLE_SENTENCES)
    assert cli_main(["info"]) == 0
    assert "yasno-drill" in capsys.readouterr().out


def test_cli_no_subcommand_prints_help(capsys):
    assert cli_main([]) == 0
    assert "generate" in capsys.readouterr().out
