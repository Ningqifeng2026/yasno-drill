# -*- coding: utf-8 -*-
"""把题目渲染成三种格式：TSV（Anki/表格）、JSON、单文件离线 HTML 测验页。"""

from __future__ import annotations

import html
import json
from typing import Dict, List, Sequence

from .generator import Question

TSV_COLUMNS = (
    "id",
    "prompt",
    "cue",
    "answer",
    "features",
    "gloss",
    "source",
    "sentence",
    "kind",
    "answer_display",
    "instruction",
)


def _clean(value: object) -> str:
    """TSV 字段清洗：去掉制表符与换行。"""
    return str(value if value is not None else "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()


def to_tsv(questions: Sequence[Question]) -> str:
    """TSV 文本（首行表头，UTF-8、无引号、字段内无制表符/换行）。"""
    lines = ["\t".join(TSV_COLUMNS)]
    for q in questions:
        d: Dict[str, object] = q.to_dict()
        d["features"] = " / ".join(q.features)
        lines.append("\t".join(_clean(d.get(c, "")) for c in TSV_COLUMNS))
    return "\n".join(lines) + "\n"


def to_json(questions: Sequence[Question]) -> str:
    """JSON 文本：题目对象数组。"""
    return json.dumps([q.to_dict() for q in questions], ensure_ascii=False, indent=2)


def _safe_json_for_script(questions: Sequence[Question]) -> str:
    """嵌进 <script> 的 JSON：转义 </ 防止提前闭合标签，并转义 U+2028/2029。"""
    raw = json.dumps([q.to_dict() for q in questions], ensure_ascii=False)
    return (
        raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%%TITLE%%</title>
<style>
  :root { --bg: #f6f7fb; --card: #ffffff; --ink: #1d2433; --muted: #6b7385;
          --line: #e3e7f0; --accent: #2f6feb; --ok: #17864a; --bad: #c0392b; --soft: #eef3ff; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px 14px 48px; background: var(--bg); color: var(--ink);
         font-family: -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif; }
  .wrap { max-width: 720px; margin: 0 auto; }
  h1 { font-size: 20px; margin: 0 0 4px; font-weight: 700; }
  .sub { color: var(--muted); font-size: 13px; margin-bottom: 16px; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 14px;
          padding: 20px 20px 18px; box-shadow: 0 1px 2px rgba(20,30,60,.04); }
  .top { display: flex; justify-content: space-between; align-items: center;
         color: var(--muted); font-size: 13px; margin-bottom: 14px; gap: 10px; flex-wrap: wrap; }
  .bar { height: 6px; background: var(--line); border-radius: 99px; overflow: hidden; flex: 1; min-width: 120px; }
  .bar > i { display: block; height: 100%; width: 0; background: var(--accent); transition: width .25s; }
  .prompt { font-size: 24px; line-height: 1.55; margin: 6px 0 10px; word-break: break-word; }
  .instr { color: var(--muted); font-size: 14px; margin: 2px 0 2px; }
  .prompt .blank { display: inline-block; min-width: 3em; border-bottom: 2px solid var(--accent);
                   color: var(--accent); text-align: center; font-weight: 700; }
  .cue { display: inline-block; background: var(--soft); color: #24407a; border-radius: 8px;
         padding: 4px 10px; font-size: 14px; margin-bottom: 14px; }
  .meta { color: var(--muted); font-size: 12px; margin-left: 8px; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 6px; }
  input[type=text] { flex: 1; min-width: 180px; font-size: 20px; padding: 10px 12px; border-radius: 10px;
                     border: 1.5px solid var(--line); outline: none; font-family: inherit; }
  input[type=text]:focus { border-color: var(--accent); }
  button { font-size: 15px; padding: 10px 14px; border-radius: 10px; border: 1px solid var(--line);
           background: #fff; color: var(--ink); cursor: pointer; font-family: inherit; }
  button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  button:hover { filter: brightness(.97); }
  button:disabled { opacity: .45; cursor: default; }
  .fb { margin-top: 14px; border-radius: 10px; padding: 12px 14px; display: none; font-size: 15px; line-height: 1.6; }
  .fb.ok { display: block; background: #eaf7ef; border: 1px solid #bfe6cd; color: #125c38; }
  .fb.bad { display: block; background: #fdeeee; border: 1px solid #f3c6c1; color: #8e2a20; }
  .fb b.ans { font-size: 20px; }
  .fb .feat { color: var(--muted); }
  .fb .full { margin-top: 6px; }
  .fb .zh { color: var(--muted); font-size: 14px; }
  .summary { display: none; }
  .summary h2 { font-size: 22px; margin: 4px 0 8px; }
  .summary .score { font-size: 40px; font-weight: 800; color: var(--accent); }
  .summary ul { padding-left: 18px; color: var(--muted); font-size: 14px; }
  .foot { color: var(--muted); font-size: 12px; margin-top: 14px; text-align: center; }
  kbd { background: #fff; border: 1px solid var(--line); border-bottom-width: 2px; border-radius: 5px;
        padding: 1px 6px; font-size: 12px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>%%TITLE%%</h1>
  <div class="sub">俄语词形填空 · 词形变化 / 重音填空 / 体对应 / 例句挖空。按 <kbd>Enter</kbd> 检查，再按 <kbd>Enter</kbd> 下一题。</div>

  <div class="card" id="quiz">
    <div class="top">
      <span id="counter">第 1 / 1 题</span>
      <span class="bar"><i id="progress"></i></span>
      <span id="score">✓ 0</span>
    </div>
    <div class="instr" id="instr"></div>
    <div class="prompt" id="prompt"></div>
    <div>
      <span class="cue" id="cue"></span>
      <span class="meta" id="meta"></span>
    </div>
    <div class="row">
      <input type="text" id="answer" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="输入正确形式…">
      <button class="primary" id="checkBtn">检查</button>
      <button id="showBtn">看答案</button>
      <button id="nextBtn" style="display:none">下一题</button>
    </div>
    <div class="fb" id="fb"></div>
  </div>

  <div class="card summary" id="summary">
    <h2>完成！</h2>
    <div class="score" id="finalScore"></div>
    <div id="finalText" class="sub" style="margin:6px 0 10px"></div>
    <ul>
      <li>答错的题建议抄到生词本，隔天再做一遍。</li>
      <li>想练更多题：回到命令行重新生成（可换 <code>--seed</code> / <code>--levels</code> / <code>--kinds</code> / <code>--source lexicon</code>）。</li>
    </ul>
    <div class="row">
      <button class="primary" id="restartBtn">重新开始</button>
    </div>
  </div>

  <div class="foot">Yasno Drill · 离线单文件 · 题目数据只保存在本页面</div>
</div>

<script>
(function () {
  var QUESTIONS = %%QUESTIONS%%;
  var state = { order: [], idx: 0, ok: 0, bad: 0, answered: false, wrong: [] };

  var $ = function (id) { return document.getElementById(id); };
  var promptEl = $("prompt"), cueEl = $("cue"), metaEl = $("meta"), fbEl = $("fb"), instrEl = $("instr");
  var inputEl = $("answer"), checkBtn = $("checkBtn"), showBtn = $("showBtn"), nextBtn = $("nextBtn");
  var counterEl = $("counter"), progressEl = $("progress"), scoreEl = $("score");
  var quizEl = $("quiz"), summaryEl = $("summary");

  function norm(s) {
    return (s || "").trim().toLowerCase().replace(/ё/g, "е").replace(/\u0301/g, "").replace(/\s+/g, " ");
  }

  var KIND_PLACEHOLDER = {
    stress: "输入数字（第几个元音）…",
    aspect: "写出体对应词…",
    cloze: "补全 ___ 处的词形…"
  };

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function renderPrompt(q) {
    promptEl.textContent = "";
    var parts = q.prompt.split("___");
    parts.forEach(function (part, i) {
      promptEl.appendChild(document.createTextNode(part));
      if (i < parts.length - 1) {
        var sp = document.createElement("span");
        sp.className = "blank";
        sp.textContent = "____";
        promptEl.appendChild(sp);
      }
    });
  }

  function showQuestion() {
    var q = QUESTIONS[state.order[state.idx]];
    state.answered = false;
    fbEl.className = "fb";
    fbEl.textContent = "";
    renderPrompt(q);
    instrEl.textContent = q.instruction || "根据原形提示，写出 ___ 处应填的正确词形。";
    inputEl.placeholder = KIND_PLACEHOLDER[q.kind] || "输入正确形式…";
    cueEl.textContent = q.cue || (q.lemma + " · " + q.pos_zh);
    var meta = [];
    if (q.level) meta.push(q.level);
    if (q.domain) meta.push(q.domain);
    if (q.source) meta.push(q.source);
    metaEl.textContent = meta.length ? "· " + meta.join(" · ") : "";
    inputEl.value = "";
    inputEl.disabled = false;
    checkBtn.disabled = false;
    showBtn.disabled = false;
    nextBtn.style.display = "none";
    checkBtn.style.display = "";
    showBtn.style.display = "";
    counterEl.textContent = "第 " + (state.idx + 1) + " / " + state.order.length + " 题";
    progressEl.style.width = (state.order.length ? (state.idx / state.order.length * 100) : 0) + "%";
    scoreEl.textContent = "✓ " + state.ok;
    inputEl.focus();
  }

  function reveal(q, correct, userAnswer) {
    state.answered = true;
    fbEl.textContent = "";
    fbEl.className = "fb " + (correct ? "ok" : "bad");

    var head = document.createElement("div");
    if (correct) {
      head.textContent = "✓ 正确！";
    } else {
      head.textContent = userAnswer === null ? "答案：" : "✗ 不对，正确答案是：";
    }
    fbEl.appendChild(head);

    var ans = document.createElement("div");
    var b = document.createElement("b");
    b.className = "ans";
    b.textContent = q.answer_display || q.answer;
    ans.appendChild(b);
    if (q.features && q.features.length) {
      var feat = document.createElement("span");
      feat.className = "feat";
      feat.textContent = "　" + q.features.join(" · ");
      ans.appendChild(feat);
    }
    fbEl.appendChild(ans);

    var full = document.createElement("div");
    full.className = "full";
    full.textContent = (q.context_label || "原句") + "：" + q.sentence;
    fbEl.appendChild(full);

    if (q.zh) {
      var zh = document.createElement("div");
      zh.className = "zh";
      zh.textContent = q.zh;
      fbEl.appendChild(zh);
    }
    if (q.gloss) {
      var gl = document.createElement("div");
      gl.className = "zh";
      gl.textContent = "提示词义：" + q.gloss;
      fbEl.appendChild(gl);
    }

    inputEl.disabled = true;
    checkBtn.disabled = true;
    checkBtn.style.display = "none";
    showBtn.style.display = "none";
    nextBtn.style.display = "";
    nextBtn.focus();
  }

  function check() {
    if (state.answered) { return; }
    var q = QUESTIONS[state.order[state.idx]];
    var user = inputEl.value;
    var alts = [q.answer].concat(q.accepted || []);
    var correct = alts.some(function (a) { return norm(user) === norm(a); });
    if (correct) { state.ok += 1; } else { state.bad += 1; state.wrong.push(q); }
    reveal(q, correct, user);
  }

  function showAnswer() {
    if (state.answered) { return; }
    var q = QUESTIONS[state.order[state.idx]];
    state.bad += 1;
    state.wrong.push(q);
    reveal(q, false, null);
  }

  function next() {
    if (state.idx + 1 >= state.order.length) { finish(); return; }
    state.idx += 1;
    showQuestion();
  }

  function finish() {
    quizEl.style.display = "none";
    summaryEl.style.display = "block";
    var total = state.order.length;
    var pct = total ? Math.round(state.ok / total * 100) : 0;
    $("finalScore").textContent = state.ok + " / " + total + "  （" + pct + "%）";
    var extra = state.wrong.length ? "答错 " + state.wrong.length + " 题，其中：" + state.wrong.slice(0, 8).map(function (q) {
      if (q.kind === "stress") { return (q.answer_display || q.lemma) + "（第 " + q.answer + " 个元音）"; }
      return q.lemma + "→" + (q.answer_display || q.answer);
    }).join("、") + (state.wrong.length > 8 ? " …" : "") : "全部答对，太棒了！";
    $("finalText").textContent = extra;
  }

  function start() {
    var order = [];
    for (var i = 0; i < QUESTIONS.length; i++) { order.push(i); }
    state = { order: shuffle(order), idx: 0, ok: 0, bad: 0, answered: false, wrong: [] };
    quizEl.style.display = "block";
    summaryEl.style.display = "none";
    if (!QUESTIONS.length) {
      promptEl.textContent = "（没有题目：请重新生成）";
      return;
    }
    showQuestion();
  }

  checkBtn.addEventListener("click", check);
  showBtn.addEventListener("click", showAnswer);
  nextBtn.addEventListener("click", next);
  $("restartBtn").addEventListener("click", start);
  inputEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); if (state.answered) { next(); } else { check(); } }
  });
  nextBtn.addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); next(); }
  });

  start();
})();
</script>
</body>
</html>
"""


def to_html(questions: Sequence[Question], title: str = "Yasno Drill · 俄语词形填空") -> str:
    """单文件离线 HTML 测验页（JS 判分，不依赖任何外部资源）。"""
    return HTML_TEMPLATE.replace("%%TITLE%%", html.escape(title, quote=True)).replace(
        "%%QUESTIONS%%", _safe_json_for_script(questions)
    )


def render(questions: Sequence[Question], fmt: str, title: str = "Yasno Drill · 俄语词形填空") -> str:
    """按格式名（tsv / json / html）渲染文本；未知格式抛 ValueError。"""
    fmt = (fmt or "").lower().lstrip(".")
    if fmt == "tsv":
        return to_tsv(questions)
    if fmt == "json":
        return to_json(questions)
    if fmt in ("html", "htm"):
        return to_html(questions, title=title)
    raise ValueError("不支持的输出格式: %r（可选：html / tsv / json）" % fmt)
