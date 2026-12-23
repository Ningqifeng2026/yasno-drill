# Yasno Drill · 俄语词形填空 & 词库专项练习生成器

> 从俄语句子中自动挖空**可练的词形**，生成一份**单文件、离线可用**的 HTML 测验；
> 也能导出 Anki 友好的 TSV 与结构化 JSON。中文界面，零联网，专为俄语学习者设计。
> 0.2.0 起新增**词库专项练习**：用 Yasno 的带重音详细词库出「重音填空 / 体对应 / 例句挖空」三类题；
> 0.3.0 起再增「名词变格 / 形容词比较级 / 形容词短尾」三类形态题。

[![CI](https://github.com/Ningqifeng2026/yasno-drill/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/yasno-drill/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

---

## 为什么做这个

俄语学习的「最后一公里」不是背单词，而是**词形变化**（格、数、性、时、人称）。
市面上的题库大多固定、要联网、或者绑在某个 App 里。
Yasno Drill 只做一件事：**把你手上的任何俄语句子，变成可练的词形填空题**。

- 句源：内置 16 句 + 可选 `yasno-corpus`（601 句，A1–C2）+ 你自己的任意文本（小说/课文/新闻）
- 词库专项（`--source lexicon`，可选）：`yasno-corpus` 的 4000 条带重音详细词库 →
  重音填空 / 体对应（未完成体 ↔ 完成体）/ 例句挖空 / 名词变格（格 + 数）/ 形容词比较级 / 形容词短尾 / 动词变位（现在时 / 将来时）/ 动词过去时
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

# 5) 词库专项练习（需要 yasno-corpus；八类题：重音填空 / 体对应 / 例句挖空 / 名词变格 / 形容词比较级 / 形容词短尾 / 动词变位 / 动词过去时）
python -m yasno_drill generate --source lexicon --count 20 --seed 7 --out lexicon.html
python -m yasno_drill generate --source lexicon --kinds aspect --levels A2,B1 --out aspect.html
python -m yasno_drill generate --source lexicon --kinds 重音,挖空 --domains daily,travel --out mix.html
python -m yasno_drill generate --source lexicon --kinds decl,comp,short --count 24 --seed 3 --out forms.html
python -m yasno_drill generate --source lexicon --kinds 变格 --levels A1,A2 --out decl.html
python -m yasno_drill generate --source lexicon --kinds conj,past --levels A1,A2,B1 --count 36 --seed 5 --out verbs.html

# 6) 查看环境（pymorphy3 / 语料句数 / 词库题量 / 释义来源）
python -m yasno_drill info
```

安装后也可以用命令行入口 `yasno-drill`（与 `python -m yasno_drill` 等价）。

## 参数一览

| 参数 | 说明 |
| --- | --- |
| `--source {auto,builtin,corpus,text,lexicon}` | 题目来源；`auto` 优先 `yasno_corpus` 句子，否则用内置句；`lexicon` = 词库专项练习（需要 `yasno-corpus`） |
| `--file FILE` | `--source text` 时的文本文件（UTF-8，按 `.!?…` 切句） |
| `--levels A2,B1` | 只保留指定难度（`builtin` / `corpus` / `lexicon`） |
| `--only nouns,adjectives,verbs` | 出题词性，逗号分隔（默认三种都出；`lexicon` 不用） |
| `--kinds stress,aspect,cloze` | 词库题型（仅 `--source lexicon`），也接受中文 `重音 / 体 / 挖空 / 变格 / 比较级 / 短尾 / 变位 / 过去时`；可选 `stress`（重音填空）/ `aspect`（体对应）/ `cloze`（例句挖空）/ `decl`（名词变格）/ `comp`（形容词比较级）/ `short`（形容词短尾）/ `conj`（动词变位，0.5.0）/ `past`（动词过去时，0.5.0）（默认八种都出） |
| `--domains daily,business` | 词库领域过滤（仅 `--source lexicon`），可选 `daily / tech / travel / business / news / literature / education / health / science / language / general` |
| `--words FILE` | **生词表过滤**（仅 `--source lexicon`，0.4.0）：每行一个词，或带表头的 TSV（取 `ru` / `lemma` / `word` 列）；只出这些原形的题 —— 给 `yasno-reader` 生词本出专项练习用（`python -m yasno_reader wordbook drill -o drill.html` 内部就走这个） |
| `--lexicon FILE` | **自定义词库 TSV**（仅 `--source lexicon`，0.6.0）：与 `yasno-corpus` 的 `lexicon.tsv` 同列即可（表头至少含 `ru` 和 `stress`，`zh / pos / gender / aspect / pair / level / domain / example_ru / example_zh / note` 有多少用多少，多余列保留）；给了它就不需要装 `yasno-corpus`，可和 `--words` / `--levels` / `--domains` / `--kinds` 叠用 |
| `--count 20` | 最多生成多少道题 |
| `--seed 42` | 随机种子，便于复现同一套题 |
| `--out drill.html` | 输出文件；**扩展名决定格式**（`.html` / `.tsv` / `.json`） |
| `--format html\|tsv\|json` | 显式指定格式（优先于扩展名） |
| `--title "…"` | HTML 标题（默认按来源：俄语词形填空 / 词库专项练习） |
| `--no-gloss` | 不在题面提示中文释义 |
| `--keep-ambiguous` | 保留高分歧义词形（默认跳过） |

退出码：`0` 成功 · `2` 参数/文件错误或缺少 `pymorphy3` · `3` 没有可用句子/题目（或没有 `yasno-corpus` 词库）。

## 生成的东西长什么样

**HTML 测验**（默认）：把一道题的题面渲染成带下划线的句子，下面是「原形 · 词性 · 释义」提示、输入框、
「检查 / 看答案 / 下一题 / 重新开始」按钮，带进度条、得分与错题回顾；答完给出完整句子、中文翻译与词形标注。
整个文件没有外部请求（字体、脚本全部内联），可以直接通过微信/邮件发给学生，或放到 U 盘离线用。
仓库里有一份可直接打开的示例：[`examples/sample-drill.html`](examples/sample-drill.html)。

**TSV**（Anki 友好，制表符分隔，无引号）：

```
id	prompt	cue	answer	features	gloss	source	sentence	kind	answer_display	instruction
q-0001	Врач ___ ему больше отдыхать и меньше работать.	посоветовать · 动词 · 建议（一次）	посоветовал	过去时 / 阳性 / 单数	建议（一次）	b-0014	Врач посоветовал ему больше отдыхать и меньше работать.	form		
q-0002	Я читаю интересную ___ в библиотеке.	книга · 名词 · 书	книгу	宾格 / 单数 / 阴性	书	b-0001	Я читаю интересную книгу в библиотеке.	form		
```

0.2.0 起在末尾**追加**三列 `kind / answer_display / instruction`（前 8 列顺序不变，旧的 Anki 模板不受影响）：
`kind` 是题型（`form` / `stress` / `aspect` / `cloze` / `decl` / `comp` / `short` / `conj` / `past`），`answer_display` 是反馈里展示的标准答案（如带重音的词形），
`instruction` 是题面作答说明（词形填空题留空，由页面给默认说明）。

**JSON**：题目数组，字段 `id / sentence / prompt / word / answer / lemma / pos / pos_zh / features / gloss / source / level / domain / zh / cue`，
0.2.0 起另有 `kind / instruction / answer_display / context_label / extra`，0.3.0 起再有 `accepted`（等价答案数组，多数题为空）。
（`word` 与 `answer` 同值；`features` 是数组，TSV 里用 ` / ` 连接。）

## 词库专项练习（`--source lexicon`，0.2.0 新增）

用 `yasno-corpus` 的**带重音详细词库**（`lexicon.tsv`，当前 4000 条，A1–C2）直接出题，不需要句子语料：

| `kind` | 题型 | 题面 | 答案 | 反馈 |
| --- | --- | --- | --- | --- |
| `stress` | 重音填空 | 不带重音的词（`молоко`）+ 作答说明「重音在第几个元音上？」 | 重读元音的序号（`3`，从左到右，1 起） | `молоко́`（组合尖音符 U+0301）+「重音在第 3 个元音「о」」+ 词库例句 |
| `aspect` | 体对应 | `делать → ___` +「写出体对应词（未完成体 → 完成体）」 | 对应体动词（`сделать`） | `сде́лать` + 体方向 + 对应词释义 + 词库例句 |
| `cloze` | 例句挖空 | 词库例句里挖掉变格 / 变位后的目标词（`На столе не было ___.`） | 该词形（`хлеба`） | 完整例句 + 中文翻译 +「名词 / 阳性」 |
| `decl` | 名词变格（0.3.0） | `книга → ___` +「写出名词的属格单数形式（родительный падеж, единственное число）。」 | 该格 / 数的词形（`книги`） | 目标词形 +「属格单数 / 阴性」+ 词库例句 |
| `comp` | 形容词比较级（0.3.0） | `красивый → ___` +「写出形容词的比较级（сравнительная степень）。」 | `красивее`（`красивей` / `краше` 等价） | 比较级 +「也可：красивей / краше」+ 词库例句 |
| `short` | 形容词短尾（0.3.0） | `красивый → ___` +「写出形容词的短尾形式（阳性，краткая форма）。」 | `красив`（阴性 `красива` / 中性 `красиво` / 复数 `красивы`） | 短尾形式 + 性别 + 词库例句 |
| `conj` | 动词变位（0.5.0） | `делать → я ___` / `ты ___` / `он/она ___` / `мы ___` / `вы ___` / `они ___` | 对应人称 / 数的变位形式（`делаю`） | 变位词形 +「现在时 / 第一人称单数」+ 词库例句 |
| `past` | 动词过去时（0.5.0） | `делать → ___` +「写出动词的过去时阳性形式（прошедшее время, мужской род）。」 | 过去时词形（`делал` / `делала` / `делало` / `делали`） | 过去时词形 +「过去时 / 阳性」+ 词库例句 |

- 当前词库能出的题量（`python -m yasno_drill info` 会显示）：重音填空 3526 · 体对应 934 · 例句挖空 1662 · 名词变格 15761 · 形容词比较级 395 · 形容词短尾 424 · 动词变位 5952 · 动词过去时 4024；
- 重音题只出**多音节单词**（单音节元音位置唯一，太简单）；固定搭配、无元音前置词不出；
- 体对应只出词库里 `aspect` 为 `ipf/pf` 且带 `pair` 的词条，自动按方向出题（未完成体 → 完成体 或 反过来）；
- 例句挖空只出「例句里是变格 / 变位词形」的词条（例句里正好是原形的跳过，否则答案等于提示原形）；
- 名词变格用 pymorphy3 的 lexeme 推形：变体（`дверями / дверьми`、`учители / учителя`）和与原形同形的格子（主格单数、不变格词）不出，
  与同数主格 / 属格同形的宾格也不单独考；`-ие` 名词的口语 `-ье` 写法（`заданья`）和 `-ою / -ею` 诗体工具格按标准写法归一；
- 比较级 / 短尾只考**性质形容词**（OpenCorpora `Qual` 标记 + 常用词白名单）；比较级去掉 `по-` 前缀形式（`покрасивее` = 稍微…一点），
  短尾只保留与原形同词干的词形（`большой → велик` 这类词典串味跳过）；
- 短尾的性别按原形稳定选一个（`short_question(row, qid, gender="femn")` 可指定）；
- 动词变位（0.5.0）用 pymorphy3 lexeme 推形：按词库 `aspect` 选时态——未完成体出**现在时**、完成体出**将来时**（同一套人称词尾），
  双向体 / 体不明标「现在时/将来时」；6 个人称 / 数槽位（`я / ты / он/она / мы / вы / они`）缺任何一个的动词整体跳过；
  过去时按阳性 / 阴性 / 中性 / 复数四个槽位出题；口语 / 古旧 / 错误 / 方言变体（`видют`、`хочем`、`ложу`）过滤不出，
  仍存在的等价变体（`нажмём / нажнём`、`болеет / болит`）排第一的做答案、其余进 `accepted`；
- 等价答案记在 `Question.accepted`（如比较级的 `красивей / краше`），`check_answer` 与页面判分都接受；
- 八种题型**轮流抽取**保证均衡，`--seed` 可复现；可用 `--levels` / `--domains` / `--words` 收窄范围；
- **生词本联动（0.4.0）**：`--words 词表.txt` 只出词表里原形的题；`yasno-reader` 0.3.0 的生词本（`~/.yasno_reader/wordbook.json`）
  可以直接 `python -m yasno_reader wordbook drill -o drill.html`，或在阅读页点「生词本专项练习 (.html)」；也可以
  `python -m yasno_reader wordbook words -o words.txt` 导出词表再 `--words words.txt`；
- `--kinds` 也接受中文：`重音`、`体`、`挖空`、`变格`、`比较级`、`短尾`、`变位`、`过去时`；
- 判分归一化同时忽略组合重音符（输入 `сде́лать` 与 `сделать` 等价）；
- 默认需要 `yasno-corpus`（`pip install yasno-corpus`，或把 `yasno-corpus` 仓库与本仓库并排放在同一目录）；没有它时 `--source lexicon` 返回退出码 3；
- **自定义词库（0.6.0）**：不想装 `yasno-corpus`（或想考自己的词表）时，用 `--lexicon FILE` 指定一个 TSV（表头至少 `ru`、`stress` 两列，其余列同 `lexicon.tsv`；`stress` 是 1 起的字符位置，即重读元音前的字符数 + 1，例如 `молоко → 6`）；空行 / `ru` 为空的行跳过，缺列或读不了返回退出码 3；
- 仓库里有一份 20 题示例：[`examples/sample-lexicon-drill.html`](examples/sample-lexicon-drill.html)（种子 2026，0.5.0 起含八种题型）。

词库专项的 TSV 示例（`--source lexicon --seed 2026`）：

```
id	prompt	cue	answer	features	gloss	source	sentence	kind	answer_display	instruction
q-0001	Мы ___ контракт с новым партнёром.	подписать · 动词 · 签署（一次）	подписали	动词 / 完成体	签署（一次）	lexicon	Мы подписали контракт с новым партнёром.	cloze	подписали	根据原形和词义，把 ___ 处补成例句里应出现的词形。
q-0002	передать → ___	передать · 动词 · 转交；传递	передавать	完成体 → 未完成体 / 转交；传递；播送	转交；传递	lexicon	Пожалуйста, передай мне соль.	aspect	передава́ть	写出体对应词（完成体 → 未完成体）。
q-0004	вокруг	вокруг · 副词 · 周围；四周	2	重音在第 2 个元音「у」	周围；四周	lexicon	Вокруг было тихо.	stress	вокру́г	重音在第几个元音上？输入数字（从左到右数，1 起）。
```

## 出题规则（为什么某些词不会被挖）

1. 只选 `NOUN` / `ADJF` / `VERB` 三种词性（可用 `--only` 收窄）；
2. 跳过不变格、缩写、专名/姓氏/地名/机构名/商标（`Fixd / Abbr / Name / Surn / …`）；
3. 跳过「题面 == 原形」的平凡题（例如 `книга` 主格单数）；
4. 默认要求该词的高分解析在「词性 + 格 + 数」上一致（`confidence >= 0.15` 的解析共享同一签名），
   否则视为歧义跳过；`--keep-ambiguous` 可关闭；
5. 词长下限 3 个字符；每句默认只挖 1 个空（`max_per_sentence=1`，库调用可改）。

`--source lexicon` 的专项出题规则见上一节（多音节才出重音题、`ipf/pf + pair` 才出体对应、例句里必须是变格 / 变位词形才出挖空）。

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

# 词库专项练习（需要 yasno_corpus）
from yasno_drill import build_lexicon_questions

lex_qs = build_lexicon_questions(count=12, seed=7, kinds=("stress", "aspect", "cloze", "decl", "comp", "short", "conj", "past"))
print(lex_qs[0].kind, lex_qs[0].prompt, "→", lex_qs[0].word, "| 展示:", lex_qs[0].answer_display)
print(check_answer(lex_qs[0], lex_qs[0].accepted[0]) if lex_qs[0].accepted else "no variants")  # 等价答案也算对
```

## 项目结构

```
yasno_drill/
  __init__.py     对外导出（build_questions / render / check_answer / …）
  __main__.py     python -m yasno_drill
  morph.py        形态分析封装：分词、pymorphy3 Token、中文标注、置信度判定
  generator.py    句源（内置 / 语料 / 文本）→ 候选词筛选 → Question 列表
  lexicon.py      词库专项练习（0.2.0 三类 + 0.3.0 三类 + 0.5.0 两类）：重音填空 / 体对应 / 例句挖空 / 名词变格 / 比较级 / 短尾 / 动词变位 / 动词过去时（读取 yasno_corpus 的 lexicon.tsv）
  gloss.py        可选中文释义（yasno_reader 词典 → yasno_corpus 术语/专名/外来词/词库）
  render.py       HTML（单文件测验）/ TSV / JSON 渲染
  cli.py          命令行：generate / info
  _paths.py       本地开发时自动把兄弟仓库（yasno-corpus / live-subtitle）加入 sys.path
examples/
  sample-drill.html           一份 20 题的词形填空示例输出（A2–B1，种子 2024）
  sample-lexicon-drill.html   一份 20 题的词库专项示例输出（八种题型，种子 2026）
tests/
  test_drill.py   25 项测试：形态/出题/渲染/CLI 端到端
  test_lexicon.py 15 项测试：重音 / 体对应 / 例句挖空 / 名词变格 / 比较级 / 短尾 / 动词变位 / 动词过去时（合成词条 + 真实词库 + CLI）
```

## 与 Yasno 生态的关系

| 项目 | 作用 | 与本项目 |
| --- | --- | --- |
| [yasnosub](https://github.com/Ningqifeng2026/yasnosub)（Yasno / ясно） | 俄语视频实时字幕（「听」） | 同属 Yasno 家族；无直接依赖 |
| [yasno-reader](https://github.com/Ningqifeng2026/yasno-reader) | 俄语精读阅读器：变格还原 / 重音 / 中文释义 / 生词本 Anki（「读」） | 提供 `yasno_reader` 词典作为可选释义源 |
| [yasno-corpus](https://github.com/Ningqifeng2026/yasno-corpus) | 俄汉平行句 / 评测集 / 专名 / 术语 / 外来词 / 带重音详细词库（CC-BY-4.0）（「查」） | 作为可选句源（`--source corpus`）、**词库专项题源（`--source lexicon`）**与释义源 |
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
- 切句是简单的 `.!?…` 规则，处理不了引号内句号等复杂情况；
- 词库专项（`--source lexicon`）默认读 `yasno-corpus` 的 `lexicon.tsv`，读不到（也没给 `--lexicon FILE`）时退出码 3；`--lexicon` 读的 TSV 缺 `ru` / `stress` 列或没有词条同样返回 3；
- 重音题用「第几个元音」作答（文本输入不好直接打组合重音符），反馈里给出带重音的标准词形；
- 例句挖空依赖 `pymorphy3` 还原词形：认不出变格 / 变位对应关系的词条不会出挖空题；固定搭配不出挖空（例句里就是原形）；
- 词库的 C1 / C2 条目仍少于 A / B 级（`yasno-corpus` 1.12.0：C1 595 · C2 141），想练高级词请加 `--levels B2,C1,C2` 或用 `--lexicon` 自带词表；
- 名词变格 / 比较级 / 短尾的词形由 pymorphy3 的词典推导：变体多或词典串味的词（如 `дверьми / дверями`、`большой → велик`）直接跳过，不出存疑题；
  `short` 只给阴性 / 中性 / 复数时靠 `short_question(..., gender=...)` 指定；推导出的词形**不带重音**（词典只给词形，不给派生词的重音）；
- 比较级 / 短尾只考性质形容词（`Qual` 标记 + 白名单），个别词典标错的词（如 `песчаный`、`судебный`）已用黑名单排除，但难免还有漏网的。

## 参与

问题与建议请开 [Issue](https://github.com/Ningqifeng2026/yasno-drill/issues)。
欢迎 PR：新的内置句子（带难度/领域标注）、更多出题词性（如形动词）、导出的 Anki 模板等。
