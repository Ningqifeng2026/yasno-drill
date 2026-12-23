# -*- coding: utf-8 -*-
"""命令行入口：`python -m yasno_drill generate ...` / `info`。

示例::

    python -m yasno_drill generate                                  # 自动选来源，输出 drill.html
    python -m yasno_drill generate --source builtin --count 10 --seed 7 --out demo.html
    python -m yasno_drill generate --source corpus --levels A2,B1 --count 30 --format tsv --out drills.tsv
    python -m yasno_drill generate --source text --file book.txt --only nouns,verbs --out drills.json
    python -m yasno_drill generate --source lexicon --kinds decl,comp,short --count 20 --out forms.html
    python -m yasno_drill generate --source lexicon --count 20 --out lex.html   # 八类题默认都出
    python -m yasno_drill generate --source lexicon --lexicon my-words.tsv --words words.txt --out lex.html
    python -m yasno_drill info

退出码：0 成功；2 参数/文件错误；3 没有生成任何题目（来源里没有可出题的词）。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Sequence

from . import __version__
from .generator import (
    DEFAULT_POS,
    SAMPLE_SENTENCES,
    build_questions,
    sentences_from_corpus,
    sentences_from_text,
)
from .gloss import gloss_sources
from .lexicon import (
    LEX_KIND_ZH,
    build_lexicon_questions,
    lexicon_available,
    lexicon_info,
    load_lexicon_tsv,
    parse_kinds,
)
from .morph import get_morph
from .render import render

ONLY_ALIASES = {
    "noun": "NOUN", "nouns": "NOUN", "名词": "NOUN",
    "adj": "ADJF", "adjective": "ADJF", "adjectives": "ADJF", "形容词": "ADJF",
    "verb": "VERB", "verbs": "VERB", "动词": "VERB",
}
FORMATS = ("html", "tsv", "json")


def _parse_only(only: Optional[str]) -> List[str]:
    if not only:
        return list(DEFAULT_POS)
    out: List[str] = []
    for part in only.replace("，", ",").split(","):
        key = part.strip().casefold()
        if not key:
            continue
        if key not in ONLY_ALIASES:
            raise ValueError("未知的词性: %r（可选：nouns, adjectives, verbs）" % part.strip())
        pos = ONLY_ALIASES[key]
        if pos not in out:
            out.append(pos)
    return out or list(DEFAULT_POS)


def _parse_levels(levels: Optional[str]) -> Optional[List[str]]:
    if not levels:
        return None
    items = [x.strip().upper() for x in levels.replace("，", ",").split(",") if x.strip()]
    return items or None


def _parse_kinds(kinds: Optional[str]) -> List[str]:
    """词库题型（仅 --source lexicon 用）；未知题型抛 ValueError。"""
    if not kinds:
        return parse_kinds(None)
    return parse_kinds(kinds)


def _parse_domains(domains: Optional[str]) -> Optional[List[str]]:
    if not domains:
        return None
    items = [x.strip().lower() for x in domains.replace("，", ",").split(",") if x.strip()]
    return items or None


def _write_output(text: str, out: str) -> bool:
    try:
        parent = os.path.dirname(os.path.abspath(out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except OSError as exc:
        print("写入失败：%s" % exc, file=sys.stderr)
        return False
    return True


def _guess_format(out: str, fmt: Optional[str]) -> str:
    if fmt:
        f = fmt.lower().lstrip(".")
        if f not in FORMATS:
            raise ValueError("不支持的输出格式: %r（可选：%s）" % (fmt, " / ".join(FORMATS)))
        return f
    ext = os.path.splitext(out)[1].lower().lstrip(".")
    if ext in FORMATS:
        return ext
    if ext == "htm":
        return "html"
    if ext in ("jsonl",):
        return "json"
    return "html"


def _load_sentences(source: str, file_path: Optional[str], levels: Optional[List[str]]):
    if source == "builtin":
        rows = SAMPLE_SENTENCES
        if levels:
            rows = [r for r in rows if r.get("level", "").upper() in levels]
        return rows, "builtin"
    if source == "corpus":
        rows = sentences_from_corpus(levels=levels)
        if not rows and not levels:
            return [], "corpus"
        return rows, "corpus"
    if source == "text":
        if not file_path:
            raise ValueError("--source text 需要同时给 --file 指定文本文件")
        if not os.path.isfile(file_path):
            raise ValueError("找不到文件: %s" % file_path)
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        rows = sentences_from_text(text, prefix="t")
        if levels:
            rows = [r for r in rows if r.get("level", "").upper() in levels]
        return rows, "text"
    if source == "auto":
        rows = sentences_from_corpus(levels=levels)
        if rows:
            return rows, "corpus"
        rows = SAMPLE_SENTENCES
        if levels:
            rows = [r for r in rows if r.get("level", "").upper() in levels]
        return rows, "builtin"
    raise ValueError("未知来源: %r（可选：auto / builtin / corpus / text）" % source)


def cmd_generate(args) -> int:
    try:
        pos = _parse_only(args.only)
        levels = _parse_levels(args.levels)
        fmt = _guess_format(args.out, args.format)
        kinds = _parse_kinds(getattr(args, "kinds", None))
        domains = _parse_domains(getattr(args, "domains", None))
    except ValueError as exc:
        print("参数错误：" + str(exc), file=sys.stderr)
        return 2

    if args.source == "lexicon":
        return _cmd_generate_lexicon(args, fmt, kinds, levels, domains)

    try:
        sentences, used_source = _load_sentences(args.source, args.file, levels)
    except ValueError as exc:
        print("参数错误：" + str(exc), file=sys.stderr)
        return 2

    if not sentences:
        print(
            "没有可用句子（来源 %s%s）。"
            "提示：--source corpus 需要先安装 yasno-corpus；或改用 --source builtin / --source text --file xxx.txt / --source lexicon。"
            % (used_source, ("，levels=" + ",".join(levels)) if levels else ""),
            file=sys.stderr,
        )
        return 3

    try:
        questions = build_questions(
            sentences,
            count=args.count,
            seed=args.seed,
            pos=pos,
            gloss=not args.no_gloss,
            skip_ambiguous=not args.keep_ambiguous,
        )
    except RuntimeError as exc:  # pymorphy3 缺失
        print(str(exc), file=sys.stderr)
        return 2

    if not questions:
        print("这些句子里没有找到可出题的词（试试换来源或 --only）。", file=sys.stderr)
        return 3

    title = args.title or "Yasno Drill · 俄语词形填空"
    text = render(questions, fmt, title=title)
    if not _write_output(text, args.out):
        return 2

    print(
        "已生成 %d 道题（来源：%s，词性：%s，格式：%s）→ %s"
        % (len(questions), used_source, ",".join(pos), fmt, os.path.abspath(args.out))
    )
    return 0


def read_words_file(path: str) -> List[str]:
    """读「生词表」文件（UTF-8）：每行一个词，或带表头的 TSV（取 ru / lemma / word 列）。

    忽略空行与 ``#`` 注释；每行只看第一列，第一列里有空格时取第一个词。
    """
    with open(path, encoding="utf-8-sig") as fh:
        lines = [ln.strip() for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return []
    head = [c.strip().lower() for c in lines[0].split("\t")]
    if len(head) > 1:
        for name in ("ru", "lemma", "word", "form"):
            if name in head:
                idx = head.index(name)
                out: List[str] = []
                for ln in lines[1:]:
                    cells = ln.split("\t")
                    if idx < len(cells) and cells[idx].strip():
                        out.append(cells[idx].strip())
                return out
    out = []
    for ln in lines:
        cell = ln.split("\t")[0].strip()
        if " " in cell:
            cell = cell.split()[0]
        if cell:
            out.append(cell)
    return out


def _cmd_generate_lexicon(args, fmt: str, kinds: List[str], levels: Optional[List[str]], domains: Optional[List[str]]) -> int:
    """--source lexicon：用 yasno_corpus 详细词库（或 --lexicon 指定的 TSV）出八种词库题。"""
    rows: Optional[List[Dict[str, str]]] = None
    lex_path = getattr(args, "lexicon", None)
    if lex_path:
        try:
            rows = load_lexicon_tsv(lex_path)
        except (OSError, ValueError) as exc:
            print("读不了词库文件 %s：%s" % (lex_path, exc), file=sys.stderr)
            return 3
        if not rows:
            print("词库文件 %s 里没有词条。" % lex_path, file=sys.stderr)
            return 3
    elif not lexicon_available():
        print(
            "没有可用的词库（--source lexicon 默认读 yasno-corpus 的 lexicon.tsv：请先 pip install yasno-corpus，"
            "或把 yasno-corpus 仓库与本仓库并排放置；也可以加 --lexicon FILE 指定自定义词库 TSV）。",
            file=sys.stderr,
        )
        return 3
    words: Optional[List[str]] = None
    if getattr(args, "words", None):
        try:
            words = read_words_file(args.words)
        except OSError as exc:
            print("读不了词表文件 %s：%s" % (args.words, exc), file=sys.stderr)
            return 2
        if not words:
            print("词表文件 %s 里没有词（每行一个词，或带 ru / lemma / word 列的 TSV）。" % args.words, file=sys.stderr)
            return 2
    questions = build_lexicon_questions(
        count=args.count,
        seed=args.seed,
        kinds=kinds,
        levels=levels,
        domains=domains,
        rows=rows,
        words=words,
    )
    if not questions:
        hint = "（词表里没有匹配到词库词条，或这些词没有该题型的题目）" if words else ""
        print(
            "词库里没有符合条件的题目（试试换 --kinds / --levels / --domains，或调大 --count）。" + hint,
            file=sys.stderr,
        )
        return 3

    title = args.title or "Yasno Drill · 词库专项练习"
    text = render(questions, fmt, title=title)
    if not _write_output(text, args.out):
        return 2

    print(
        "已生成 %d 道题（来源：lexicon，题型：%s，格式：%s）→ %s"
        % (len(questions), ",".join(kinds), fmt, os.path.abspath(args.out))
    )
    return 0


def cmd_info(args) -> int:
    morph_ok = True
    try:
        get_morph()
    except Exception:
        morph_ok = False
    try:
        corpus_sentences = len(sentences_from_corpus())
    except Exception:
        corpus_sentences = 0
    try:
        lex = lexicon_info()
    except Exception:
        lex = {"available": False, "entries": 0, "pools": {}}
    info = {
        "name": "yasno-drill",
        "version": __version__,
        "pymorphy3": morph_ok,
        "builtin_sentences": len(SAMPLE_SENTENCES),
        "corpus_sentences": corpus_sentences,
        "lexicon": lex,
        "gloss_sources": gloss_sources(),
    }
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        print("yasno-drill %s" % info["version"])
        print("  pymorphy3        : %s" % ("可用" if morph_ok else "不可用（pip install pymorphy3 pymorphy3-dicts-ru）"))
        print("  内置示范句       : %d" % info["builtin_sentences"])
        print("  yasno_corpus 句子: %d" % info["corpus_sentences"])
        if lex.get("available"):
            pools = lex.get("pools") or {}
            parts = " / ".join(
                "%s %d 题" % (LEX_KIND_ZH.get(k, k), n) for k, n in pools.items()
            )
            print("  yasno_corpus 词库: %d 条（%s）" % (lex.get("entries", 0), parts))
        else:
            print("  yasno_corpus 词库: 不可用（pip install yasno-corpus，或用 --source lexicon --lexicon FILE 指定自定义词库 TSV）")
        gs = info["gloss_sources"]
        print("  中文释义来源     : yasno_reader=%s, yasno_corpus=%s" % (gs["yasno_reader"], gs["yasno_corpus"]))
        print("  提示：没有任何释义来源也能出题，只是少了中文提示；--source lexicon 需要 yasno-corpus 词库。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="python -m yasno_drill",
        description="Yasno Drill — 生成俄语词形填空练习题（离线 HTML 测验 / TSV / JSON）",
    )
    ap.add_argument("--version", action="version", version="yasno-drill " + __version__)
    sub = ap.add_subparsers(dest="command")

    g = sub.add_parser("generate", help="生成练习题（默认输出 drill.html）")
    g.add_argument("--source", default="auto", choices=("auto", "builtin", "corpus", "text", "lexicon"),
                   help="题目来源：auto（优先 yasno_corpus 句子，否则内置）/ builtin / corpus / text / "
                        "lexicon（yasno_corpus 词库专项：重音填空 / 体对应 / 例句挖空 / 名词变格 / "
                        "形容词比较级 / 形容词短尾 / 动词变位 / 动词过去时）（默认 auto）")
    g.add_argument("--file", default=None, help="--source text 时的文本文件（UTF-8）")
    g.add_argument("--levels", default=None, help="只看某些难度，逗号分隔，如 A2,B1（builtin / corpus / lexicon）")
    g.add_argument("--only", default=None, help="出题词性，逗号分隔：nouns, adjectives, verbs（默认三者都出；lexicon 不用）")
    g.add_argument("--kinds", default=None,
                   help="词库题型（仅 --source lexicon），逗号分隔：stress（重音填空）/ aspect（体对应）/ "
                        "cloze（例句挖空）/ decl（名词变格）/ comp（形容词比较级）/ short（形容词短尾）/ "
                        "conj（动词变位，现在时 / 将来时结合体貌）/ past（动词过去时），"
                        "也可用中文：重音 / 体 / 挖空 / 变格 / 比较级 / 短尾 / 变位 / 过去时（默认八种都出）")
    g.add_argument("--domains", default=None,
                   help="词库领域过滤（仅 --source lexicon），逗号分隔，如 daily,business；"
                        "可选 daily / tech / travel / business / news / literature / education / health / science / language / general")
    g.add_argument("--words", default=None,
                   help="生词表文件（仅 --source lexicon）：每行一个词，或带 ru / lemma / word 列的 TSV"
                        "（如 yasno-reader 生词本导出的词表）；只出这些词的题")
    g.add_argument("--lexicon", default=None,
                   help="自定义词库 TSV 文件（仅 --source lexicon）：与 yasno-corpus 的 lexicon.tsv 同列"
                        "（至少含 ru 和 stress 表头）；给了它就不需要装 yasno-corpus，也可搭配 --words")
    g.add_argument("--count", type=int, default=20, help="最多生成多少道题（默认 20）")
    g.add_argument("--seed", type=int, default=None, help="随机种子（便于复现同一套题）")
    g.add_argument("--out", default="drill.html", help="输出文件（默认 drill.html；扩展名决定格式）")
    g.add_argument("--format", default=None, help="输出格式：html / tsv / json（默认按 --out 扩展名推断）")
    g.add_argument("--title", default=None, help="HTML 标题（默认按来源：词形填空 / 词库专项练习）")
    g.add_argument("--no-gloss", action="store_true", help="不在题面提示中文释义")
    g.add_argument("--keep-ambiguous", action="store_true", help="保留有歧义的词形（默认跳过）")
    g.set_defaults(func=cmd_generate)

    i = sub.add_parser("info", help="显示版本与可用依赖")
    i.add_argument("--json", action="store_true", help="输出 JSON")
    i.set_defaults(func=cmd_info)

    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass
    ap = build_parser()
    args = ap.parse_args(list(argv) if argv is not None else None)
    if not getattr(args, "command", None):
        ap.print_help()
        return 0
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
