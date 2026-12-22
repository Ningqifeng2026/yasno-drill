# Changelog

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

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
