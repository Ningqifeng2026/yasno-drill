# Changelog

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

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
