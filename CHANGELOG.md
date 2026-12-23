# Changelog

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [0.6.0] — 2026-12-23

自定义词库：`--source lexicon` 新增 `--lexicon FILE`（TSV），不装 `yasno-corpus` 也能出词库题；同时修好干净环境下的 CI。

### Added

- `lexicon.load_lexicon_tsv(path)`：读自定义词库 TSV（UTF-8 / 带 BOM 均可）——表头必需，至少含 `ru` 与 `stress` 两列（`zh / pos / gender / aspect / pair / level / domain / example_ru / example_zh / note` 有多少用多少，多余列原样保留）；空行与 `ru` 为空的行跳过，值去首尾空白；缺列抛 `ValueError`，读不了抛 `OSError`。已从 `yasno_drill` 顶层导出。
- `generate --source lexicon --lexicon FILE`：用自定义 TSV 代替 `yasno-corpus` 的 `lexicon.tsv`，可与 `--words` / `--kinds` / `--levels` / `--domains` 自由叠用；文件读不了 / 缺列 / 没有词条返回退出码 3（与未装 `yasno-corpus` 时一致）。`info` 在 `yasno_corpus` 不可用时会提示 `--lexicon` 用法。

### Fixed

- 测试 `test_cli_lexicon_words_file` 在没装 `yasno-corpus` 的干净环境（GitHub CI）里因退出码 3 失败：该用例改用 `--lexicon` 自带合成词库 TSV，**不再跳过**，CI 与本地都真实覆盖 `--words` 路径（干净 venv：38 passed, 5 skipped；本地含语料：43 passed）。
- 文档同步：README 参数表补 `--lexicon`、修正「已知限制」里过时的 C1 / C2 条目数和 `--source lexicon` 退出码说明。

## [0.5.0] — 2026-12-23

动词专项：词库题型新增 `conj`（动词变位：现在时 / 将来时）与 `past`（动词过去时），八种题型齐出。

### Added

- `lexicon.verb_conjugation_forms(ru, aspect="")` / `lexicon.verb_past_forms(ru)`（0.5.0，pymorphy3 lexeme 推形）：
  - 变位 6 个人称 / 数槽位（`я / ты / он/она / мы / вы / они`）；按词库 `aspect` 选时态：`ipf` → 现在时（`pres`）、
    `pf` → 将来时（`futr`，同一套人称词尾）、体不明 / 双向体 → 两套都全时标 `both`（现在时/将来时同形，按 pres 词形出题）；
    6 个槽位缺任何一个的动词整体跳过；
  - 过去时 4 个槽位：阳性 `masc` / 阴性 `femn` / 中性 `neut` / 复数 `plur`；
  - 用 OpenCorpora 语法标记过滤口语 / 古旧 / 错误 / 方言 / 缩写变体（`видют`、`хочем`、`ложу` 之类）；仍存在的等价变体
    （`нажмём / нажнём`、`болеет / болит`）排第一的做答案、其余进 `Question.accepted`；词形小写、ё→е。
- `lexicon.conj_questions(row)` / `lexicon.past_questions(row)`：
  - `conj`：`делать → я ___`（题面含人称代词），`instruction`「写出动词的现在时第一人称单数形式（настоящее время, 1-е лицо единственное число）。」；`extra={"tense","person","number","form"}`；
  - `past`：`делать → ___`，`instruction`「写出动词的过去时阳性形式（прошедшее время, мужской род）。」；`extra={"gender","form"}`；
  - `Kind` 中英文别名：`变位` / `动词变位` / `动词` / `verb` → `conj`，`过去时` / `动词过去时` / `past tense` → `past`。
- `LEX_KINDS` 扩为 8 类：`stress, aspect, cloze, decl, comp, short, conj, past`；`lexicon_pool` / `lexicon_info` / CLI `--kinds` / `info` 自动带上两类的题量。
- 真实词库可出：动词变位 5232 题（886 动词 × 6 人称，其中体不明 / 双向体标 `both` 的 186 题）、动词过去时 3544 题（886 × 4）；
  过滤后仅 3 个动词带等价变体（`нажать`、`болеть`、`заболеть`）。
- `tests/test_lexicon.py`：`test_conj_and_past_questions_synthetic`（合成词条六人称 + 四性数、指令 / 特征 / `extra` / 判分、
  非动词 / 非动词解析跳过）；真实词库池下限与抽题约束补 `conj` / `past` 分支。总测试数 41 → 42。

### Changed

- CLI `--source lexicon` 默认题型六种 → 八种（`--kinds` 缺省时全出）；`--kinds` 帮助文本与 `README.md` 同步。
- `examples/sample-lexicon-drill.html` 重新生成（种子 2026，20 题，含八种题型）。
- 依赖未变（仍只用 `pymorphy3`）。

## [0.4.0] — 2026-12-22

生词本联动：`--words FILE` / `words=` 只出指定原形的题（给 `yasno-reader` 生词本出的专项练习用）。

### Added

- `lexicon.lexicon_pool(..., words=None)` 与 `build_lexicon_questions(..., words=None)`：
  只保留 `ru`（ё→е、大小写归一后）在词表里的词条；`words` 为空 / 为 `None` 时不出题 / 不过滤。
- CLI `--words FILE`（仅 `--source lexicon`）：读「生词表」文件 —— 每行一个词，或带表头的 TSV
  （取 `ru` / `lemma` / `word` / `form` 列，如 `yasno-reader wordbook export --format words` 或 `--format json` 导出的词表）；
  忽略空行与 `#` 注释；第一列带空格时取第一个词。文件读不了或空 → 退出码 2；词表里没有匹配到词库词条 → 退出码 3 并给出提示。
  `yasno_drill.cli.read_words_file(path)` 为解析函数。
- `tests/test_lexicon.py`：`test_words_filter_and_read_words_file`（词表过滤 / 大小写 / ё→е / 空词表 / 词表文件三种写法）、
  `test_cli_lexicon_words_file`（CLI 端到端 + 错误退出码）。总测试数 39 → 41。

### Changed

- `yasno-reader` 0.3.0 的生词本（`~/.yasno_reader/wordbook.json`）可以直接出题：
  `python -m yasno_reader wordbook drill -o drill.html`（等价于 `wordbook drill --kinds decl,comp,short --count 20`）。

## [0.3.0] — 2026-12-22

词库专项新增三类**形态题**：名词变格、形容词比较级、形容词短尾；`Question` 支持等价答案（`accepted`）。

### Added

- `yasno_drill.lexicon`（`--source lexicon` 新增三种题型，`--kinds` 缺省时六种都出）：
  - `decl`（`decl_questions`）—— **名词变格**：题面 `книга → ___`，按「格 + 数」写词形（属格单数 `книги`、与格复数 `книгам`……）。
    用 pymorphy3 的 lexeme 推形，每个可考格子一道题；跳过与原形同形的格子（主格单数、不变格词）、
    有真正变体的格子（`дверями / дверьми`、`учители / учителя`）和与同数主格 / 属格同形的宾格；
    `-ие` 名词的口语 `-ье` 写法与 `-ою / -ею` 诗体工具格按标准写法归一。
  - `comp`（`comp_question`）—— **形容词比较级**：`красивый → красивее`；只考性质形容词（OpenCorpora `Qual` 标记 +
    常用词白名单），`-ей` / 异干变体（`красивей`、`краше`）进 `accepted`；`по-` 前缀形式（`покрасивее`「稍微…一点」）不作答案。
  - `short`（`short_question`）—— **形容词短尾**：`красивый → красив / красива / красиво / красивы`；
    性别按原形稳定选择（`gender=` 可指定），只保留与原形同词干的词形（排除 `большой → велик` 这类词典串味）。
  - `noun_case_forms`、`comparative_forms`、`short_forms`（`lru_cache` 的推形结果）、`DECL_CASE_ZH / DECL_CASE_RU /
    DECL_NUMBER_ZH / SHORT_GENDER_ZH`；`parse_kinds` 新别名 `decl / 变格 / 名词变格`、`comp / 比较级 / 形容词比较级`、
    `short / 短尾 / 短尾形式 / 形容词短尾`。
  - 当前词库（3555 条）可出：重音填空 3147 · 体对应 814 · 例句挖空 1478 · 名词变格 14419 · 形容词比较级 339 · 形容词短尾 367。
- `Question.accepted`（新字段，默认空列表）：等价答案；`check_answer` 与 HTML 判分都会接受（输入 `красивей` 判对）；
  `to_json` 里带 `accepted` 字段，TSV 列不变。
- `cli.info`：词库题量改为按 `pools` 动态列出全部六种题型。
- `tests/test_lexicon.py`：新增名词变格（`молоко / хлеб / кофе`）、比较级与短尾（`красивый`、关系形容词 `русский`、
  白名单 `родной / гордый`）用例与断言；合成数据加入形容词词条，合成抽题断言六种题型都出现。总测试数 37 → 39。

### Changed

- `--source lexicon` 默认题型从三种改为六种（`--kinds` 缺省时全出）；只要老三种可显式 `--kinds stress,aspect,cloze`。
- `LEX_KINDS` / `DEFAULT_LEX_KINDS` 扩为 `("stress","aspect","cloze","decl","comp","short")`；
  `examples/sample-lexicon-drill.html` 重新生成（种子 2026，20 题，含六种题型）。

## [0.2.0] — 2026-12-22

新增**词库专项练习**：用 `yasno-corpus` 的带重音详细词库（`lexicon.tsv`，1862 条）直接出题，不需要句子语料。

### Added

- `yasno_drill.lexicon`（新模块）：
  - `stress_question` —— **重音填空**：题面是不带重音的多音节词，答案为重读元音的序号（1 起），
    反馈展示带组合尖音符（U+0301）的标准词形（与 `yasno_corpus.apply_stress` 一致）；
  - `aspect_question` —— **体对应**：未完成体 ↔ 完成体，自动按词条的 `aspect` + `pair` 判断方向，
    反馈展示对应词（带重音）与释义；
  - `cloze_question` —— **例句挖空**：把词库例句里变格 / 变位后的目标词挖掉（例句里正好是原形的跳过），
    按「原形 · 词性 · 释义」提示填回；
  - `lexicon_pool` / `build_lexicon_questions`（各题型轮流抽取求均衡、`seed` 可复现、支持 `kinds` / `levels` / `domains` 过滤）、
    `lexicon_info`、`parse_kinds`（接受 `stress / aspect / cloze` 与中文 `重音 / 体 / 挖空`）、
    `stressed`、`stress_index`、`vowel_ordinal`。
  - 当前词库（1862 条）可出：重音填空 1603 题 · 体对应 474 题 · 例句挖空 848 题。
  - 需要可选依赖 `yasno-corpus`（`pip install yasno-corpus` 或兄弟仓库）；缺失时 `lexicon_available()` 为 False，不抛异常。
- `Question` 新增字段（均有默认值，向后兼容）：`kind`（`form / stress / aspect / cloze`）、`instruction`（题面作答说明）、
  `answer_display`（反馈里展示的标准答案，如带重音的词形）、`context_label`（原句 / 例句 / 完整例句）、`extra`（题型相关元数据）。
- `cli.generate`：`--source lexicon`、`--kinds`（逗号分隔，支持中文）、`--domains`（领域过滤）；
  `--title` 默认值改为按来源自动选择（`Yasno Drill · 俄语词形填空` / `Yasno Drill · 词库专项练习`）。
- `cli.info`：输出词库是否可用、条目数与各题型可出题量（JSON 里新增 `lexicon` 字段；文本多一行）。
- `render`：
  - TSV 末尾追加三列 `kind / answer_display / instruction`（前 8 列顺序不变）；
  - HTML 模板：标题改为跟随 `--title`（副标题仍显示「俄语词形填空」），每题上方显示 `instruction`，
    输入框占位符按题型变化，反馈显示 `answer_display` 与 `context_label`，错题回顾对重音题显示「第 N 个元音」；
  - JSON 题目新增 `kind / instruction / answer_display / context_label / extra`。
- `examples/sample-lexicon-drill.html`：20 题词库专项示例（种子 2026，涵盖三种题型）。
- `tests/test_lexicon.py`：12 项测试（重音 / 体对应 / 例句挖空的合成词条用例、题型解析、抽样与复现、HTML/TSV/JSON 渲染、
  真实词库题量、CLI 端到端与错误码、`info` 输出）。总测试数 25 → 37。
- `pyproject.toml`：新增可选依赖组 `lexicon = ["yasno-corpus>=1.7.0"]`。

### Changed

- `normalize_answer`：额外去掉组合重音符（U+0301），输入 `сде́лать` 与 `сделать` 等价；HTML 判分同步。
- `render.to_html`：`<h1>` 改用 `--title`；未传 `--title` 时 CLI 仍默认「Yasno Drill · 俄语词形填空」，旧调用行为不变。

## [0.1.0] — 2026-12-22

首个版本：从俄语句子生成词形填空练习。

### Added

- `yasno_drill.morph`：基于 `pymorphy3` 的分词与形态标注（`Token`、`parse_word`、`tokenize`），
  中文标注格 / 数 / 性 / 时 / 人称，按「高分解析共享签名」判定置信度。
- `yasno_drill.generator`：句源（`builtin` 16 句 / `corpus` 可选 / `text` 任意文本）→
  候选词筛选（跳过不变格、专名、平凡题、歧义词）→ `Question` 列表；`build_questions` 支持随机种子、
  词性过滤、每句空数上限、`normalize_answer` / `check_answer`。
- `yasno_drill.gloss`：可选中文释义，依次尝试 `yasno_reader` 词典与 `yasno_corpus` 的术语 / 专名 / 外来词查询；
  两者都缺失时自动降级为空。
- `yasno_drill.render`：单文件离线 HTML 测验（进度条、得分、检查/看答案/下一题/重来、错题回顾、完整句子与译文）、
  Anki 友好 TSV（`id / prompt / cue / answer / features / gloss / source / sentence`）、JSON。
- `yasno_drill.cli`：`generate`（`--source / --file / --levels / --only / --count / --seed / --out / --format / --title / --no-gloss / --keep-ambiguous`）
  与 `info` 子命令；退出码 0 / 2 / 3。
- `yasno_drill._paths`：本地开发布局下自动发现并加入兄弟仓库 `yasno-corpus` / `live-subtitle`。
- `examples/sample-drill.html`：20 题示例（A2–B1，种子 2024）。
- 25 项 pytest 测试（形态、出题规则、渲染、CLI 端到端）与 GitHub Actions CI（Python 3.10 / 3.12）。
