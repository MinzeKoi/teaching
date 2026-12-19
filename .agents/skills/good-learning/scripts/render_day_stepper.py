#!/usr/bin/env python3
"""Progressive full-page step-by-step renderer for Good Learning daily study HTML.

Wraps sibling `render_study_html.py` without duplicating its 2,000-line core:
- Splits a daily lesson into fine-grained sequential steps (map, segmented concepts,
  pitfalls, each interactive widget, each worked example, each exercise, mixed
  exercises, and final review/submit).
- Reveals Step 1 by default with a sticky stepper bar, per-step "Continue to Step N+1"
  button, collapsible TOC jump pills, localStorage progress persistence, and a one-click
  "Expand All" toggle for full-page screenshots.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import render_study_html as base  # noqa: E402


EXTRA_CSS = """
/* Progressive full-page step-by-step layout & segmented readability */
.goal-fold { padding: 12px 16px; }
.goal-summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.goal-summary::-webkit-details-marker { display: none; }
.goal-tip { font-size: 0.84rem; color: var(--muted); font-weight: 400; }
.goal-body { margin-top: 10px; display: flex; flex-direction: column; gap: 8px; line-height: 1.75; }
.dual-progress { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; margin-top: 12px; }
.progress-fill-step { background: linear-gradient(90deg, #2F5241, #4E7A63); }
.day-stepper-nav { flex-direction: column; align-items: stretch; gap: 10px; }
.stepper-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.step-toc-fold summary { cursor: pointer; font-size: 0.88rem; color: var(--muted); user-select: none; }
.step-toc-grid { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
.step-jump-btn { cursor: pointer; font-size: 0.82rem; padding: 4px 10px; border: 1px solid var(--border); background: #fff; color: var(--muted); }
.step-jump-btn.step-unlocked { color: var(--ink); border-color: #C7D4CC; background: #F5F9F6; }
.step-jump-btn.step-current { border-color: #2F5241; background: #2F5241; color: #fff; font-weight: 600; }
.day-step-card { scroll-margin-top: 96px; padding: 22px 24px; }
.day-step-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid var(--surface-soft); }
.day-step-head h2 { margin: 0; font-size: 1.22rem; line-height: 1.4; flex: 1 1 240px; }
.step-seq-badge { font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.04em; padding: 3px 9px; border-radius: 999px; background: #2F5241; color: #fff; }
.day-step-body { line-height: 1.85; font-size: 0.98rem; }
.day-step-body p { margin: 0 0 12px; }
.day-step-body p:last-child { margin-bottom: 0; }
.explain-stack { display: flex; flex-direction: column; gap: 12px; }
.explain-block { display: grid; grid-template-columns: 34px 1fr; gap: 12px; align-items: start; padding: 14px 16px; border-radius: 10px; background: #FAF9F6; border: 1px solid var(--border); border-left: 3px solid #2F5241; }
.explain-index { font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.8rem; font-weight: 700; color: #2F5241; background: #E9F1EC; border-radius: 8px; text-align: center; padding: 3px 0; margin-top: 2px; }
.explain-body { line-height: 1.85; }
.pitfall-stack { display: flex; flex-direction: column; gap: 10px; }
.pitfall-item { display: grid; grid-template-columns: 26px 1fr; gap: 10px; align-items: start; padding: 12px 15px; border-radius: 10px; background: #FFF9F0; border: 1px solid #F1DEC2; line-height: 1.8; }
.pitfall-dot { width: 24px; height: 24px; border-radius: 999px; background: #D97706; color: #fff; font-weight: 700; font-size: 0.82rem; display: inline-flex; align-items: center; justify-content: center; margin-top: 2px; }
.example-box-flat { border: none; padding: 0; margin: 0; background: transparent; }
.day-step-footer { margin-top: 20px; padding-top: 14px; border-top: 1px dashed var(--border); display: flex; justify-content: flex-end; }
.day-step-advance { padding: 10px 18px; font-size: 0.94rem; border-radius: 10px; }
.day-step-done { justify-content: center; color: #2F5241; font-weight: 600; font-size: 0.95rem; }
.review-submit-bar { margin-top: 16px; padding: 14px 16px; border-radius: 10px; background: #F5F9F6; border: 1px solid #C7D4CC; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; font-size: 0.92rem; }
@keyframes stepReveal {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
.step-reveal-anim { animation: stepReveal 0.28s ease-out; }
"""


def render_day_progressive(data: dict[str, Any]) -> tuple[str, str]:
    pills = []
    for key, cls in [("date", "pill"), ("mode", "pill pill-accent"), ("duration", "pill")]:
        if data.get(key):
            pills.append(f'<span class="{cls}">{html.escape(str(data[key]))}</span>')

    goals_li = "".join(f"<li>{base.render_inline(str(g))}</li>" for g in data.get("goals", []))
    prereq_tags = "".join(f'<span class="mini-tag">{base.render_inline(str(p))}</span>' for p in data.get("prerequisites", []))

    page_steps: list[dict[str, str]] = []

    def add_page_step(step_id: str, category: str, title: str, inner_html: str) -> None:
        page_steps.append({
            "id": step_id,
            "category": category,
            "title": title,
            "html": inner_html,
        })

    map_cfg = data.get("map")
    top_widgets_html = base.render_widgets(data.get("widgets"))
    if (isinstance(map_cfg, dict) and map_cfg.get("steps")) or top_widgets_html:
        parts = []
        if isinstance(map_cfg, dict) and map_cfg.get("steps"):
            steps_html = "".join(
                f'<div class="path-node"><div class="path-num">{i+1:02d}</div>'
                f'<div class="path-title">{base.render_inline(str(s.get("title", "")))}</div>'
                f'<div class="path-detail">{base.render_inline(str(s.get("detail", "")))}</div></div>'
                for i, s in enumerate(map_cfg["steps"])
            )
            parts.append(f'<div class="path-grid">{steps_html}</div>')
        if top_widgets_html:
            parts.append(top_widgets_html)
        add_page_step(
            "step-map",
            "导览",
            str(map_cfg.get("title", "今日学习路径")) if isinstance(map_cfg, dict) else "今日导览",
            "".join(parts),
        )

    def render_segmented_explanation(value: Any) -> str:
        blocks = base.as_paragraphs(value)
        if not blocks:
            return ""
        cards = []
        for idx, blk in enumerate(blocks, start=1):
            cards.append(
                f'<div class="explain-block">'
                f'<div class="explain-index">{idx:02d}</div>'
                f'<div class="explain-body">{base.render_rich_block(blk)}</div>'
                f'</div>'
            )
        return f'<div class="explain-stack">{"".join(cards)}</div>'

    units = data.get("units", [])
    for i, u in enumerate(units, start=1):
        uid = str(u.get("id", f"U{i}"))
        utitle = str(u.get("title", f"单元 {i}"))

        if u.get("explanation"):
            add_page_step(
                f"step-{uid}-explain",
                f"单元 {i} · 精讲",
                f"{utitle}｜核心概念",
                f'<div class="unit-explain">{render_segmented_explanation(u.get("explanation"))}</div>',
            )

        pitfalls = u.get("pitfalls", [])
        if pitfalls:
            pit_cards = "".join(
                f'<div class="pitfall-item"><span class="pitfall-dot">!</span><div>{base.render_inline(str(p))}</div></div>'
                for p in pitfalls
            )
            add_page_step(
                f"step-{uid}-pitfalls",
                f"单元 {i} · 避坑",
                f"{utitle}｜适用条件与高频易错点",
                f'<div class="pitfall-stack">{pit_cards}</div>',
            )

        for w_idx, w in enumerate(u.get("widgets") or [], start=1):
            w_title = str(w.get("title", f"交互实验 {w_idx}")) if isinstance(w, dict) else f"交互实验 {w_idx}"
            add_page_step(
                f"step-{uid}-widget-{w_idx}",
                f"单元 {i} · 实验",
                w_title,
                base.render_widgets([w]),
            )

        for j, ex in enumerate(u.get("examples", []), start=1):
            ex_steps = ex.get("steps", [])
            steps_li = []
            for s_idx, step in enumerate(ex_steps, start=1):
                if isinstance(step, dict):
                    act = base.render_rich_block(step.get("action"))
                    rsn = base.render_rich_block(step.get("reason"))
                    steps_li.append(
                        f'<div class="step-row" data-step-idx="{s_idx}">'
                        f'<div class="step-badge">第 {s_idx} 步</div>'
                        f'<div class="step-content"><div class="step-action">{act}</div>'
                        + (f'<div class="step-reason"><strong>理由：</strong>{rsn}</div>' if rsn else "")
                        + "</div></div>"
                    )
                else:
                    steps_li.append(
                        f'<div class="step-row" data-step-idx="{s_idx}">'
                        f'<div class="step-badge">第 {s_idx} 步</div>'
                        f'<div class="step-content">{base.render_rich_block(step)}</div></div>'
                    )
            ex_html = (
                f'<div class="example-box example-box-flat">'
                f'<div class="ex-head"><div class="ex-title-wrap">'
                f'<span class="pill pill-accent">例题</span>'
                + (f'<span class="pill pill-subtle">{html.escape(str(ex["source"]))}</span>' if ex.get("source") else "")
                + f'</div>'
                f'<div class="step-controls">'
                f'<button type="button" class="btn-ghost step-next-btn">逐步显示</button>'
                f'<button type="button" class="btn-ghost step-all-btn">展开全部</button>'
                f'</div></div>'
                f'<div class="ex-prompt">{base.render_rich_block(ex.get("prompt"))}</div>'
                f'<div class="steps-container" data-visible-steps="{len(ex_steps)}">'
                f'<div class="steps-hint">点击右上角“显示第 1 步”逐步查看推导，或点“展开全部”查看完整解答。</div>'
                f'{"".join(steps_li)}</div>'
                + (f'<div class="ex-note"><strong>结果检验：</strong>{base.render_inline(str(ex["check"]))}</div>' if ex.get("check") else "")
                + (f'<div class="ex-note warn-text"><strong>适用边界：</strong>{base.render_inline(str(ex["boundaries"]))}</div>' if ex.get("boundaries") else "")
                + "</div>"
            )
            add_page_step(
                f"step-{uid}-ex-{j}",
                f"单元 {i} · 例题",
                str(ex.get("title", f"例题 {j}")),
                ex_html,
            )

        for k, ex in enumerate(u.get("exercises", []), start=1):
            ex_id = str(ex.get("id", f"{uid}-Q{k}"))
            ex_type = str(ex.get("type", "练习"))
            add_page_step(
                f"step-{uid}-q-{k}",
                f"单元 {i} · 练习",
                f"{ex_id}｜{ex_type}",
                base.render_exercise_card(ex, f"{uid}-Q{k}"),
            )

    for k, ex in enumerate(data.get("mixed_exercises", []), start=1):
        ex_id = str(ex.get("id", f"M{k}"))
        ex_type = str(ex.get("type", "跨单元混合题"))
        add_page_step(
            f"step-mixed-{k}",
            "跨单元综合",
            f"{ex_id}｜{ex_type}",
            base.render_exercise_card(ex, f"M{k}"),
        )

    if data.get("review_points"):
        r_cards = "".join(
            f'<div class="explain-block"><div class="explain-index">{idx:02d}</div><div class="explain-body">{base.render_inline(str(r))}</div></div>'
            for idx, r in enumerate(data["review_points"], start=1)
        )
        add_page_step(
            "step-review",
            "收尾复盘",
            "今日复习要点与反馈提交",
            f'<div class="explain-stack">{r_cards}</div>'
            f'<div class="review-submit-bar"><span>完成全部题目后，可点右上角「展开全部」整页截图，或直接点击下方按钮复制反馈。</span>'
            f'<button type="button" class="btn-primary day-copy-trigger">复制作答与错题反馈</button></div>',
        )

    total_steps = len(page_steps)
    steps_dom: list[str] = []
    step_nav_pills: list[str] = []
    for idx, st in enumerate(page_steps, start=1):
        next_title = page_steps[idx]["title"] if idx < total_steps else ""
        short_nav = st["title"].split("｜")[0].strip()
        if len(short_nav) > 14:
            short_nav = short_nav[:13] + "…"
        step_nav_pills.append(
            f'<button type="button" class="nav-pill step-jump-btn" data-jump-step="{idx}" '
            f'title="{base.esc_attr(st["title"])}">{idx:02d} {html.escape(short_nav)}</button>'
        )
        footer_html = (
            f'<div class="day-step-footer" data-step-footer="{idx}">'
            f'<button type="button" class="btn-primary day-step-advance" data-next-step="{idx + 1}">'
            f'继续第 {idx + 1} 步：{html.escape(next_title)} →</button>'
            f'</div>'
            if idx < total_steps
            else f'<div class="day-step-footer day-step-done" data-step-footer="{idx}"><span>🎉 今日全部步骤已展开！</span></div>'
        )
        steps_dom.append(
            f'<section class="card day-step-card" id="{base.esc_attr(st["id"])}" data-page-step="{idx}">'
            f'<div class="day-step-head">'
            f'<span class="step-seq-badge">STEP {idx:02d} / {total_steps:02d}</span>'
            f'<span class="pill pill-subtle">{html.escape(st["category"])}</span>'
            f'<h2>{base.render_inline(st["title"])}</h2>'
            f'</div>'
            f'<div class="day-step-body">{st["html"]}</div>'
            f'{footer_html}'
            f'</section>'
        )

    body = f"""
<header class="page-header">
  <div class="header-pills">{"".join(pills)}</div>
  <h1>{base.render_inline(str(data.get("title", "每日课程")))}</h1>
  <details class="callout goal-fold" open>
    <summary class="goal-summary"><strong>今日目标、前置知识与完成标准</strong><span class="goal-tip">（点击可收起，腾出阅读空间）</span></summary>
    <div class="goal-body">
      {f'<div><strong>今日目标：</strong><ul>{goals_li}</ul></div>' if goals_li else ""}
      {f'<div class="tag-row"><span class="k">前置知识：</span>{prereq_tags}</div>' if prereq_tags else ""}
      {f'<div><strong>完成标准：</strong>{base.render_inline(str(data["completion_criteria"]))}</div>' if data.get("completion_criteria") else ""}
    </div>
  </details>
  <div class="dual-progress">
    <div class="progress-wrap">
      <div class="progress-meta"><span>阅读推进</span><span id="page-step-text">已展开 1 / {total_steps} 步</span></div>
      <div class="progress-bar"><div id="page-step-fill" class="progress-fill progress-fill-step"></div></div>
    </div>
    <div class="progress-wrap">
      <div class="progress-meta"><span>练习完成与自评</span><span id="day-progress-text">0 / 0</span></div>
      <div class="progress-bar"><div id="day-progress-fill" class="progress-fill"></div></div>
    </div>
  </div>
</header>
<nav class="sticky-nav card day-stepper-nav">
  <div class="stepper-controls">
    <button type="button" id="page-next-btn" class="btn-primary">显示第 2 步 (1/{total_steps})</button>
    <button type="button" id="page-all-btn" class="btn-ghost">展开全部（便于截图）</button>
    <button type="button" id="day-copy-btn" class="btn-ghost day-copy-trigger">复制作答反馈</button>
  </div>
  <details class="step-toc-fold">
    <summary>步骤目录（{total_steps} 步 · 点击任意步直达）</summary>
    <div class="nav-links step-toc-grid">{"".join(step_nav_pills)}</div>
  </details>
</nav>
<main class="stack day-steps-flow" id="day-steps-flow">
  {"".join(steps_dom)}
</main>
"""
    script = r"""
(() => {
  const state = loadState({ evals: {}, drafts: {}, modes: {}, unlockedStep: 1 });
  if (!state.modes) state.modes = {};
  const exCards = [...document.querySelectorAll('.exercise-card')];
  const pageSteps = [...document.querySelectorAll('.day-step-card')];
  const totalSteps = pageSteps.length;
  let unlocked = Math.min(Math.max(parseInt(state.unlockedStep || 1, 10), 1), Math.max(totalSteps, 1));

  const pageNextBtn = document.getElementById('page-next-btn');
  const pageAllBtn = document.getElementById('page-all-btn');
  const pageStepText = document.getElementById('page-step-text');
  const pageStepFill = document.getElementById('page-step-fill');
  const jumpBtns = [...document.querySelectorAll('.step-jump-btn')];

  function renderPageSteps(scrollToStep) {
    pageSteps.forEach((sec, idx) => {
      const stepNum = idx + 1;
      const visible = stepNum <= unlocked;
      const wasHidden = sec.hidden;
      sec.hidden = !visible;
      if (visible && wasHidden) {
        sec.classList.remove('step-reveal-anim');
        void sec.offsetWidth;
        sec.classList.add('step-reveal-anim');
      }
      const footer = sec.querySelector('.day-step-footer');
      if (footer) {
        footer.hidden = stepNum !== unlocked;
      }
    });
    jumpBtns.forEach(btn => {
      const n = parseInt(btn.dataset.jumpStep, 10);
      btn.classList.toggle('step-unlocked', n <= unlocked);
      btn.classList.toggle('step-current', n === unlocked);
    });
    const pct = totalSteps ? Math.round((unlocked / totalSteps) * 100) : 100;
    if (pageStepText) pageStepText.textContent = `已展开 ${unlocked} / ${totalSteps} 步`;
    if (pageStepFill) pageStepFill.style.width = `${pct}%`;
    if (pageNextBtn) {
      if (unlocked < totalSteps) {
        pageNextBtn.textContent = `显示第 ${unlocked + 1} 步 (${unlocked}/${totalSteps})`;
        pageNextBtn.disabled = false;
      } else {
        pageNextBtn.textContent = `已全部展开 (${totalSteps}/${totalSteps})`;
        pageNextBtn.disabled = true;
      }
    }
    if (pageAllBtn) {
      pageAllBtn.textContent = unlocked >= totalSteps ? '收起到第 1 步' : '展开全部（便于截图）';
    }
    state.unlockedStep = unlocked;
    saveState(state);
    if (scrollToStep && pageSteps[scrollToStep - 1]) {
      setTimeout(() => {
        pageSteps[scrollToStep - 1].scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 40);
    }
  }

  if (pageNextBtn) {
    pageNextBtn.addEventListener('click', () => {
      if (unlocked < totalSteps) {
        unlocked += 1;
        renderPageSteps(unlocked);
      }
    });
  }
  if (pageAllBtn) {
    pageAllBtn.addEventListener('click', () => {
      if (unlocked >= totalSteps) {
        unlocked = 1;
        renderPageSteps(1);
      } else {
        unlocked = totalSteps;
        renderPageSteps(null);
      }
    });
  }
  document.querySelectorAll('.day-step-advance').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = Math.min(parseInt(btn.dataset.nextStep, 10), totalSteps);
      if (target > unlocked) unlocked = target;
      renderPageSteps(target);
    });
  });
  jumpBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const target = parseInt(btn.dataset.jumpStep, 10);
      if (target > unlocked) unlocked = target;
      renderPageSteps(target);
    });
  });

  function refreshProgress() {
    const done = exCards.filter(c => Boolean(state.evals[c.dataset.exId])).length;
    const ok = exCards.filter(c => state.evals[c.dataset.exId] === '独立做对').length;
    const total = exCards.length;
    const pct = total ? Math.round((done / total) * 100) : 0;
    document.getElementById('day-progress-text').textContent =
      `已自评 ${done} / ${total} 题（独立做对 ${ok} 题）`;
    document.getElementById('day-progress-fill').style.width = `${pct}%`;
  }

  exCards.forEach(card => {
    const id = card.dataset.exId;
    const savedEval = state.evals[id] || '';
    card.querySelectorAll('.eval-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.eval === savedEval);
      btn.addEventListener('click', () => {
        const next = state.evals[id] === btn.dataset.eval ? '' : btn.dataset.eval;
        if (next) state.evals[id] = next;
        else delete state.evals[id];
        saveState(state);
        card.querySelectorAll('.eval-btn').forEach(b => b.classList.toggle('active', b.dataset.eval === next));
        refreshProgress();
      });
    });

    const ta = card.querySelector('.scratch-input');
    if (ta) {
      ta.value = state.drafts[id] || '';
      renderTypstPreview(ta);
      ta.addEventListener('input', () => {
        state.drafts[id] = ta.value;
        saveState(state);
        renderTypstPreview(ta);
      });
    }

    const typstPane = card.querySelector('.typst-pane');
    const imgPlaceholder = card.querySelector('.image-answer-placeholder');
    const modeBtns = [...card.querySelectorAll('.mode-btn')];
    function applyAnswerMode(mode) {
      const m = mode === 'image' ? 'image' : 'typst';
      card.dataset.answerMode = m;
      modeBtns.forEach(b => b.classList.toggle('active', b.dataset.mode === m));
      if (typstPane) typstPane.hidden = m === 'image';
      if (imgPlaceholder) imgPlaceholder.hidden = m !== 'image';
    }
    applyAnswerMode(state.modes[id] || 'typst');
    modeBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        state.modes[id] = btn.dataset.mode === 'image' ? 'image' : 'typst';
        saveState(state);
        applyAnswerMode(state.modes[id]);
      });
    });
  });

  document.querySelectorAll('.example-box').forEach(box => {
    const rows = [...box.querySelectorAll('.step-row')];
    if (!rows.length) return;
    const hint = box.querySelector('.steps-hint');
    const nextBtn = box.querySelector('.step-next-btn');
    const allBtn = box.querySelector('.step-all-btn');
    let shown = 0;
    function renderSteps() {
      rows.forEach((r, idx) => { r.hidden = idx >= shown; });
      if (hint) hint.hidden = shown > 0;
      if (nextBtn) {
        if (shown === 0) nextBtn.textContent = `显示第 1 步 (0/${rows.length})`;
        else if (shown < rows.length) nextBtn.textContent = `显示第 ${shown + 1} 步 (${shown}/${rows.length})`;
        else nextBtn.textContent = `从第 1 步重看 (${rows.length}/${rows.length})`;
      }
      if (allBtn) {
        allBtn.textContent = shown === rows.length ? '收起全部' : '展开全部';
      }
    }
    renderSteps();
    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        shown = shown < rows.length ? shown + 1 : 1;
        renderSteps();
      });
    }
    if (allBtn) {
      allBtn.addEventListener('click', () => {
        shown = shown === rows.length ? 0 : rows.length;
        renderSteps();
      });
    }
  });

  function copyFeedback(triggerBtn) {
    const lines = [`【${document.title}】今日练习反馈（公式采用 Typst 语法）：`];
    exCards.forEach(card => {
      const id = card.dataset.exId;
      const ev = state.evals[id] || '待完成';
      const mode = state.modes[id] || 'typst';
      const draft = (state.drafts[id] || '').replace(/\r\n/g, '\n').trim();
      if (mode === 'image') {
        lines.push(`- ${id}：${ev} | 作答：答案在图片上（详见另附图片）`);
      } else if (!draft) {
        lines.push(`- ${id}：${ev}`);
      } else if (draft.includes('\n')) {
        lines.push(`- ${id}：${ev}`);
        draft.split('\n').forEach(ln => lines.push(`  ${ln}`));
      } else {
        lines.push(`- ${id}：${ev} | 作答：${draft}`);
      }
    });
    copyText(lines.join('\n'), triggerBtn);
  }

  document.querySelectorAll('.day-copy-trigger').forEach(btn => {
    btn.addEventListener('click', () => copyFeedback(btn));
  });

  renderPageSteps(null);
  refreshProgress();
})();
"""
    return body, script


def main() -> None:
    parser = argparse.ArgumentParser(description="Render progressive step-by-step daily study HTML")
    parser.add_argument("source", type=Path, help="Input daily JSON file")
    parser.add_argument("output", type=Path, help="Output HTML file")
    args = parser.parse_args()

    data = json.loads(args.source.read_text(encoding="utf-8"))
    base.render_day = render_day_progressive
    if ".day-step-card" not in base.CSS:
        base.CSS = base.CSS + "\n" + EXTRA_CSS
    html_out = base.build_html("day", data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html_out, encoding="utf-8")
    print(f"Rendered {args.output} (day · progressive stepper)")


if __name__ == "__main__":
    main()
