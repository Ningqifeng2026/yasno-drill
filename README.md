# Yasno Drill · 俄语词形填空练习生成器

> 从俄语句子中自动挖空**可练的词形**，生成一份**单文件、离线可用**的 HTML 测验；
> 也能导出 Anki 友好的 TSV 与结构化 JSON。中文界面，零联网，专为俄语学习者设计。

[![CI](https://github.com/Ningqifeng2026/yasno-drill/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/yasno-drill/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

---

## 为什么做这个

俄语学习的「最后一公里」不是背单词，而是**词形变化**（格、数、性、时、人称）。
市面上的题库大多固定、要联网、或者绑在某个 App 里。
Yasno Drill 只做一件事：**把你手上的任何俄语句子，变成可练的词形填空题**。

- 句源：内置 16 句 + 可选 `yasno-corpus`（601 句，A1–C2）+ 你自己的任意文本（小说/课文/新闻）
- 形态：`pymorphy3`（OpenCorpora 词典），给出格/数/性/时/人称的中文标注
- 释义：可选，自动从 `yasno_reader` / `yasno_corpus` 查中文释义
- 产物：单文件 HTML 测验（手机/电脑都能直接打开）、Anki TSV、JSON
- 出题规则：跳过不变格词、跳过「原形 == 题面」的平凡题、默认跳过高分歧义解析

## 安装

```powershell
git clone https://github.com/Ningqifeng2026/yasno-drill
cd yasno-drill
python -m pip install -e ".[dev]"
```

需要 Python 3.10+。运行时会自动装 `pymorphy3` 与俄语词典。

## 快速开始

```powershell
# 1) 用内置句子出 20 道题 → drill.html（双击即可作答）
python -m yasno_drill generate --count 20 --out drill.html

# 2) 用 yasno-corpus 语料（若已安装或与本仓库并排放置，自动识别）
python -m yasno_drill generate --source corpus --levels A2,B1 --count 30 --seed 42 --out drill.html

# 3) 用你自己的文本（UTF-8）
python -m yasno_drill generate --source text --file book.txt --only nouns,adjectives --count 25 --out drill.html

# 4) 导出 Anki 友好的 TSV / 结构化 JSON
python -m yasno_drill generate --format tsv  --out drill.tsv --count 50 --seed 1
python -m yasno_drill generate --format json --out drill.json --count 50 --seed 1

# 5) 查看环境（pymorphy3 / 语料句数 / 释义来源）
python -m yasno_drill info
```

安装后也可以用命令行入口 `yasno-drill`（与 `python -m yasno_drill` 等价）。

## 参数一览

| 参数 | 说明 |
| --- | --- |
| `--source {auto,builtin,corpus,text}` | 句子来源；`auto` 优先 `yasno_corpus`，否则用内置句 |
| `--file FILE` | `--source text` 时的文本文件（UTF-8，按 `.!?…` 切句） |
| `--levels A2,B1` | 只保留指定难度（仅 `builtin` / `corpus`） |
| `--only nouns,adjectives,verbs` | 出题词性，逗号分隔（默认三种都出） |
| `--count 20` | 最多生成多少道题 |
| `--seed 42` | 随机种子，便于复现同一套题 |
| `--out drill.html` | 输出文件；**扩展名决定格式**（`.html` / `.tsv` / `.json`） |
| `--format html\|tsv\|json` | 显式指定格式（优先于扩展名） |
| `--title "…"` | HTML 标题 |
| `--no-gloss` | 不在题面提示中文释义 |
| `--keep-ambiguous` | 保留高分歧义词形（默认跳过） |

退出码：`0` 成功 · `2` 参数/文件错误或缺少 `pymorphy3` · `3` 没有可用句子/题目。

## 生成的东西长什么样

**HTML 测验**（默认）：把一道题的题面渲染成带下划线的句子，下面是「原形 · 词性 · 释义」提示、输入框、
「检查 / 看答案 / 下一题 / 重新开始」按钮，带进度条、得分与错题回顾；答完给出完整句子、中文翻译与词形标注。
整个文件没有外部请求（字体、脚本全部内联），可以直接通过微信/邮件发给学生，或放到 U 盘离线用。
仓库里有一份可直接打开的示例：[`examples/sample-drill.html`](examples/sample-drill.html)。

**TSV**（Anki 友好，制表符分隔，无引号）：

```
id	prompt	cue	answer	features	gloss	source	sentence
q-0001	Не забудьте приложить к ___ копию счёта.	письмо · 名词 · 信	письму	与格 / 单数 / 中性	信	sn-0152	Не забудьте приложить к письму копию счёта.
q-0002	Многие ___ предпочитают жить в больших городах.	человек · 名词 · 人	люди	主格 / 复数	人	sn-0288	Многие люди предпочитают жить в больших городах.
```

**JSON**：题目数组，字段 `id / sentence / prompt / word / answer / lemma / pos / pos_zh / features / gloss / source / level / domain / zh / cue`。
（`word` 与 `answer` 同值；`features` 是数组，TSV 里用 ` / ` 连接。）

## 出题规则（为什么某些词不会被挖）

1. 只选 `NOUN` / `ADJF` / `VERB` 三种词性（可用 `--only` 收窄）；
2. 跳过不变格、缩写、专名/姓氏/地名/机构名/商标（`Fixd / Abbr / Name / Surn / …`）；
3. 跳过「题面 == 原形」的平凡题（例如 `книга` 主格单数）；
4. 默认要求该词的高分解析在「词性 + 格 + 数」上一致（`confidence >= 0.15` 的解析共享同一签名），
   否则视为歧义跳过；`--keep-ambiguous` 可关闭；
5. 词长下限 3 个字符；每句默认只挖 1 个空（`max_per_sentence=1`，库调用可改）。

## 作为库使用

```python
from yasno_drill import build_questions, render, check_answer

qs = build_questions(
    [{"id": "s1", "ru": "Не забудьте приложить к письму копию счёта."}],
    count=5, seed=1, pos=("NOUN",),
)
print(qs[0].prompt, "→", qs[0].word, qs[0].features)
print(check_answer(qs[0], qs[0].word))   # 忽略大小写、ё/е、多余空格
html = render(qs, "html", title="我的题组")
```

## 项目结构

```
yasno_drill/
  __init__.py     对外导出（build_questions / render / check_answer / …）
  __main__.py     python -m yasno_drill
  morph.py        形态分析封装：分词、pymorphy3 Token、中文标注、置信度判定
  generator.py    句源（内置 / 语料 / 文本）→ 候选词筛选 → Question 列表
  gloss.py        可选中文释义（yasno_reader 词典 → yasno_corpus 术语/专名/外来词/词库）
  render.py       HTML（单文件测验）/ TSV / JSON 渲染
  cli.py          命令行：generate / info
  _paths.py       本地开发时自动把兄弟仓库（yasno-corpus / live-subtitle）加入 sys.path
examples/
  sample-drill.html   一份 20 题的示例输出（A2–B1，种子 2024）
tests/
  test_drill.py   25 项测试：形态/出题/渲染/CLI 端到端
```

## 与 Yasno 生态的关系

| 项目 | 作用 | 与本项目 |
| --- | --- | --- |
| [yasnosub](https://github.com/Ningqifeng2026/yasnosub)（Yasno / ясно） | 俄语视频实时字幕（「听」） | 同属 Yasno 家族；无直接依赖 |
| [yasno-reader](https://github.com/Ningqifeng2026/yasno-reader) | 俄语精读阅读器：变格还原 / 重音 / 中文释义 / 生词本 Anki（「读」） | 提供 `yasno_reader` 词典作为可选释义源 |
| [yasno-corpus](https://github.com/Ningqifeng2026/yasno-corpus) | 俄汉平行句 / 评测集 / 专名 / 术语 / 外来词 / 带重音详细词库（CC-BY-4.0）（「查」） | 作为可选句源（`--source corpus`）与释义源 |
| **yasno-drill**（本项目） | 从句子生成词形填空（「练」） | 只读取上面三者（均可选），不需要它们也能独立运行 |

## 数据与许可

- 代码：**GPL-3.0**，见 [LICENSE](LICENSE)。© 2026 大连逍遥游咨询服务有限公司（Dalian Xiaoyaoyou Consulting Services Co., Ltd.）
- 语料：来自 `yasno-corpus` 的句子，遵循其 **CC-BY-4.0** 许可（署名：Yasno Corpus / 大连逍遥游咨询服务有限公司）
- 内置 16 句：本项目原创（GPL-3.0）
- 形态分析：依赖 [pymorphy3](https://github.com/no-plagiarism/pymorphy3) 及其俄语词典（源自 OpenCorpora），作为运行时依赖安装，不随本仓库分发

## 已知限制

- 形态分析只看词本身，**不做句法消歧**：`мыла`（мыло 属格 / мыть 过去时）这类词默认跳过，不要指望它总能选对；
- 语料句子质量取决于来源；`yasno-corpus` 的句子带四级难度与领域标注，内置句只有 16 句；
- 中文释义是可选增强：未安装 `yasno_reader` / `yasno_corpus` 时题面只显示原形与词性；
- 切句是简单的 `.!?…` 规则，处理不了引号内句号等复杂情况。

## 参与

问题与建议请开 [Issue](https://github.com/Ningqifeng2026/yasno-drill/issues)。
欢迎 PR：新的内置句子（带难度/领域标注）、更多出题词性（如形动词）、导出的 Anki 模板等。
