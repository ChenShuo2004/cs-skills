# -*- coding: utf-8 -*-
"""PART 00「客户疑问与需求确认」：渲染、Markdown 输出与校验。

数据放在手册 JSON 的 ``client_qa`` 字段：

- ``questions``：我方向客户提出的确认问题（来自模式 C 来稿审读），每项含
  ``id / topic / quote / question / options / recommend / impact / blocking / status / answer / confirmed_by / date``。
- ``faq``：客户主动提出的疑问与我方答复，每项含 ``q / a / basis``。
  涉及价格、轮次、周期、免费/收费的答复必须写 ``basis``（报价单、合同或团队 SOP）。
- ``rules`` 或 ``use_business_rules``：制作规则确认卡。显式 ``rules`` 优先；
  ``use_business_rules: true`` 时从本机私有规则文件生成（不入公开仓库）。
- ``change_log``：客户回复后的需求变更记录。
"""

from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config_paths import (
    BUSINESS_RULES_ENV_VARS,
    CONFIG_DIR_LEGACY,
    CONFIG_DIR_PRIMARY,
    find_config_file,
)

STATUSES = ("待回答", "已回答待确认", "已确认")
DEFAULT_RULES_PATH = CONFIG_DIR_PRIMARY / "business-rules.json"
LEGACY_RULES_PATH = CONFIG_DIR_LEGACY / "business-rules.json"
RULES_ENV = "CS_AIGC_BUSINESS_RULES"
LEGACY_RULES_ENV = "CS_NH_BUSINESS_RULES"
# 价格、轮次、周期、免费/收费类答复必须注明依据
COMMITMENT_RE = re.compile(r"[¥￥]|\d+\s*(元|块|轮|次|天|小时|%)|免费|收费|加价|加急|退款|定金")


def _esc(text: Any) -> str:
    return html.escape(str(text if text is not None else ""), quote=False)


def _strip(text: Any) -> str:
    return re.sub(r"<[^>]+>", "", str(text or "")).strip()


def find_rules_path(explicit: Optional[str] = None) -> Optional[Path]:
    return find_config_file("business-rules.json", explicit=explicit, env_vars=BUSINESS_RULES_ENV_VARS)


def load_rules(explicit: Optional[str] = None) -> Tuple[Optional[Dict[str, Any]], Optional[Path]]:
    path = find_rules_path(explicit)
    if not path:
        return None, None
    return json.loads(path.read_text(encoding="utf-8")), path


def _join(parts) -> str:
    return "；".join(str(x).rstrip("。；; ") for x in parts if x) + "。"


def rules_from_business(biz: Dict[str, Any], show_fees: bool = False) -> List[Dict[str, Any]]:
    """把私有业务规则转换成客户可读的规则卡。"""
    cards: List[Dict[str, Any]] = []
    dl = biz.get("delivery", {})
    if dl:
        cards.append({
            "title": "交付周期",
            "body": _join((dl.get("external"), dl.get("production"))) + "资料或确认延迟时，交付日期相应顺延。",
        })
    rp = biz.get("revision_policy", {})
    if rp:
        cards.append({"title": "修改规则", "body": _join((rp.get("summary"), rp.get("batch_rule")))})
    notice = biz.get("customer_notice", [])
    change = next((n for n in notice if "另行沟通" in n or "额外" in n), "")
    if change:
        cards.append({"title": "变更与额外费用", "body": change + "所有额外收费项目在开工前报价并经您书面确认，不在成片后临时加价。"})
    opts = biz.get("screen_adapt_options", [])
    if opts:
        cards.append({
            "title": "屏幕比例与适配",
            "body": "成交前确认现场屏幕比例与播放分辨率。异形屏需选择：" + _join(f"{o['name']}——{o['desc']}" for o in opts),
        })
    if show_fees and biz.get("rework_fees", {}).get("rows"):
        cards.append({"title": "返工收费参考", "table": biz["rework_fees"]["rows"], "note": biz["rework_fees"].get("note", "")})
    return cards


def resolve_rules(qa: Dict[str, Any], biz: Optional[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    if qa.get("rules"):
        return qa["rules"], warnings
    if not qa.get("use_business_rules"):
        return [], warnings
    if not biz:
        warnings.append(
            f"未找到业务规则文件（--rules / ${RULES_ENV} / ${LEGACY_RULES_ENV} / {DEFAULT_RULES_PATH} / {LEGACY_RULES_PATH}），制作规则卡显示为待补。"
        )
        return [{"title": "制作规则", "body": "交付周期、修改轮次、变更收费与屏幕适配以报价单/合同为准（待补）。", "pending": True}], warnings
    open_issue = biz.get("revision_policy", {}).get("open_issue")
    if open_issue:
        warnings.append(f"业务规则存在未统一口径：{open_issue}")
    return rules_from_business(biz, bool(qa.get("show_rework_fees"))), warnings


def validate_client_qa(qa: Optional[Dict[str, Any]]) -> List[str]:
    if not qa:
        return []
    errors: List[str] = []
    seen = set()
    for i, q in enumerate(qa.get("questions", []), 1):
        qid = q.get("id") or f"#{i}"
        if not q.get("question"):
            errors.append(f"客户问题 {qid} 缺少 question")
        if qid in seen:
            errors.append(f"客户问题编号重复：{qid}")
        seen.add(qid)
        st = q.get("status", "待回答")
        if st not in STATUSES:
            errors.append(f"客户问题 {qid} 状态非法：{st!r}（只能是 {' / '.join(STATUSES)}）")
        if st in ("已回答待确认", "已确认") and not str(q.get("answer", "")).strip():
            errors.append(f"客户问题 {qid} 标为「{st}」但没有客户答复原文")
        if st == "已确认" and not str(q.get("confirmed_by", "")).strip():
            errors.append(f"客户问题 {qid} 标为「已确认」但没有确认人")
        if st == "待回答" and str(q.get("answer", "")).strip():
            errors.append(f"客户问题 {qid} 已有答复却仍标「待回答」，请改为「已回答待确认」")
    for i, f in enumerate(qa.get("faq", []), 1):
        if not f.get("q") or not f.get("a"):
            errors.append(f"客户疑问第 {i} 条缺少疑问或答复")
            continue
        if COMMITMENT_RE.search(_strip(f["a"])) and not str(f.get("basis", "")).strip():
            errors.append(f"客户疑问第 {i} 条答复涉及价格/轮次/周期/收费，必须填写 basis（报价单、合同或团队 SOP）")
    for i, row in enumerate(qa.get("change_log", []), 1):
        if len(row) < 8:
            errors.append(f"变更记录第 {i} 行需 8 列：变更ID/基准版本/客户原反馈/类型/最小修改方案/影响镜号/时间费用影响/确认状态")
    return errors


def _status_cls(st: str) -> str:
    return {"已确认": "st-ok", "已回答待确认": "st-opt"}.get(st, "st-wait")


def render_client_qa_html(qa: Optional[Dict[str, Any]], rules: List[Dict[str, Any]], date: str = "") -> str:
    if not qa:
        return ""
    qs = qa.get("questions", [])
    counts = {s: sum(1 for q in qs if q.get("status", "待回答") == s) for s in STATUSES}
    blocking_open = [q.get("id", "") for q in qs if q.get("blocking") and q.get("status", "待回答") != "已确认"]
    chips = "".join(
        f'<span class="st-badge {_status_cls(s)}" style="margin-right:4pt;">{s} {counts[s]}</span>' for s in STATUSES
    )
    block_banner = ""
    if blocking_open:
        block_banner = (
            '<div class="qa-block">标 <b>★</b> 的问题（'
            + "、".join(_esc(x) for x in blocking_open)
            + "）会影响报价、时长或人物范围，确认前我们不报最终价、不进入正式制作。</div>"
        )
    q_rows = []
    for q in qs:
        st = q.get("status", "待回答")
        opts = "".join(
            f'<div class="qa-opt{" qa-rec" if q.get("recommend") and str(o).startswith(str(q.get("recommend"))) else ""}">{_esc(o)}</div>'
            for o in q.get("options", [])
        )
        rec = f'<div class="qa-note">建议：{_esc(q["recommend_note"])}</div>' if q.get("recommend_note") else ""
        ans = _esc(q.get("answer", "")) if q.get("answer") else '<span class="qa-blank">请在此回复：</span>'
        who = f'<div class="qa-note">{_esc(q.get("confirmed_by", ""))} {_esc(q.get("date", ""))}</div>' if q.get("confirmed_by") else ""
        star = "★ " if q.get("blocking") else ""
        q_rows.append(
            f'<tr><td class="c-code">{star}{_esc(q.get("id", ""))}<div class="c-time-sub">{_esc(q.get("topic", ""))}</div></td>'
            f'<td class="td-muted">{_esc(q.get("quote", ""))}</td>'
            f'<td><b>{_esc(q.get("question", ""))}</b>{opts}{rec}</td>'
            f'<td>{_esc(q.get("impact", ""))}</td>'
            f'<td><span class="st-badge {_status_cls(st)}">{_esc(st)}</span><div class="qa-ans">{ans}</div>{who}</td></tr>'
        )
    q_html = ""
    if q_rows:
        q_html = (
            '<div class="sub-h">1. 需要您确认的问题（按编号回复即可）</div>'
            '<table class="compact-tbl qa-tbl"><thead><tr>'
            '<th style="width:10%;text-align:center;">编号</th><th style="width:19%;">您原稿中的意思</th>'
            '<th style="width:35%;">需要您确认 · 可选方案</th><th style="width:15%;">影响</th><th style="width:21%;">状态 / 您的答复</th>'
            f'</tr></thead><tbody>{"".join(q_rows)}</tbody></table>'
        )
    faq_html = ""
    if qa.get("faq"):
        rows = "".join(
            f'<tr><td class="td-strong">{_esc(f["q"])}</td><td>{_esc(f["a"])}</td><td class="td-muted">{_esc(f.get("basis", ""))}</td></tr>'
            for f in qa["faq"]
        )
        faq_html = (
            '<div class="sub-h">2. 您提出的疑问 · 我们的答复</div>'
            '<table class="compact-tbl"><thead><tr><th style="width:26%;">您的疑问</th><th style="width:56%;">我们的答复</th><th style="width:18%;">依据</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
        )
    rules_html = ""
    if rules:
        cards = []
        for r in rules:
            body = _esc(r.get("body", ""))
            if r.get("table"):
                trs = "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in row) + "</tr>" for row in r["table"])
                body += (
                    '<table class="compact-tbl" style="margin-top:3pt;"><thead><tr><th>类型</th><th>具体情况</th><th>处理 / 费用</th></tr></thead>'
                    f"<tbody>{trs}</tbody></table>"
                )
            if r.get("note"):
                body += f'<div class="qa-note">{_esc(r["note"])}</div>'
            cls = "qa-rule pending" if r.get("pending") else "qa-rule"
            wide = " qa-rule-wide" if r.get("table") else ""
            cards.append(f'<div class="{cls}{wide}"><h4>{_esc(r.get("title", ""))}</h4>{body}</div>')
        rules_html = (
            '<div class="sub-h">3. 制作规则确认（开工前请逐项确认）</div>'
            f'<div class="qa-rules">{"".join(cards)}</div>'
        )
    cl_html = ""
    if qa.get("change_log"):
        rows = "".join(
            "<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in row[:7])
            + f'<td class="td-center"><span class="st-badge {_status_cls(str(row[7]))}">{_esc(row[7])}</span></td></tr>'
            for row in qa["change_log"]
        )
        cl_html = (
            '<div class="sub-h">4. 需求变更记录</div><table class="compact-tbl"><thead><tr>'
            "<th>变更ID</th><th>基准版本</th><th>客户原反馈</th><th>类型</th><th>最小修改方案</th><th>影响镜号/素材</th><th>时间/费用影响</th><th>状态</th>"
            f"</tr></thead><tbody>{rows}</tbody></table>"
        )
    intro = qa.get(
        "intro",
        "为了尽量一次对齐、减少后续来回调整，我们按您的剧本整理了以下确认点。已经明确的内容我们会保留，请按编号回复即可。",
    )
    sign = (
        '<div class="qa-sign"><div>□ 以上问题与制作规则已阅读并确认</div>'
        '<div>客户确认人：________________</div><div>日期：____ / __ / __</div></div>'
    )
    return f"""
    <div class="section-break">
      <div class="sec-header"><div>
        <span class="sec-kicker">PART 00 · CLIENT QUESTIONS &amp; SCOPE CONFIRMATION</span>
        <h2 class="sec-title">客户疑问与需求确认</h2>
      </div><div class="sec-meta">{_esc(qa.get("meta_right", "回复后更新状态，未确认项不视为同意"))}<br>{_esc(date)}</div></div>
      <div class="info-banner">{_esc(intro)}<div style="margin-top:3pt;">{chips}</div></div>
      {block_banner}{q_html}{faq_html}{rules_html}{cl_html}{sign}
    </div>"""


def render_client_qa_md(qa: Optional[Dict[str, Any]], rules: List[Dict[str, Any]]) -> List[str]:
    if not qa:
        return []
    lines = ["## PART 00｜客户疑问与需求确认\n"]
    if qa.get("intro"):
        lines.append(_strip(qa["intro"]) + "\n")
    if qa.get("questions"):
        lines.append("### 需要您确认的问题\n")
        for q in qa["questions"]:
            star = "★ " if q.get("blocking") else ""
            lines.append(f"**{star}{q.get('id', '')}｜{q.get('topic', '')}**：{q.get('question', '')}")
            if q.get("quote"):
                lines.append(f"- 原稿：{q['quote']}")
            for o in q.get("options", []):
                lines.append(f"- {o}")
            if q.get("impact"):
                lines.append(f"- 影响：{q['impact']}")
            lines.append(f"- 状态：{q.get('status', '待回答')}｜答复：{q.get('answer', '') or '（待回复）'}\n")
    if qa.get("faq"):
        lines += ["### 您提出的疑问 · 我们的答复\n", "| 疑问 | 答复 | 依据 |", "|---|---|---|"]
        for f in qa["faq"]:
            lines.append(f"| {f['q']} | {f['a']} | {f.get('basis', '')} |")
        lines.append("")
    if rules:
        lines.append("### 制作规则确认\n")
        for r in rules:
            lines.append(f"- **{r.get('title', '')}**：{r.get('body', '')}")
            for row in r.get("table", []):
                lines.append(f"  - {' ｜ '.join(row)}")
        lines.append("")
    if qa.get("change_log"):
        lines += [
            "### 需求变更记录\n",
            "| 变更ID | 基准版本 | 客户原反馈 | 类型 | 最小修改方案 | 影响 | 时间/费用影响 | 状态 |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for row in qa["change_log"]:
            lines.append("| " + " | ".join(str(c) for c in row[:8]) + " |")
        lines.append("")
    return lines


CSS = """
  .qa-tbl td { font-size: 6.5pt; }
  .qa-opt { margin-top: 1.6pt; padding-left: 6pt; position: relative; color: var(--ink-soft); }
  .qa-opt::before { content: "○"; position: absolute; left: 0; color: var(--gold); font-size: 5.6pt; top: 0.4pt; }
  .qa-rec { color: var(--teal-deep); font-weight: 600; }
  .qa-rec::before { content: "●"; color: var(--teal); }
  .qa-note { font-size: 6pt; color: var(--ink-muted); margin-top: 1.6pt; }
  .qa-ans { margin-top: 2pt; font-size: 6.5pt; }
  .qa-blank { display: block; color: var(--ink-muted); border-bottom: 0.5pt dashed #BFB3A3; padding-bottom: 9pt; }
  .qa-block { background: var(--red-tint); border: 0.6pt solid rgba(169,35,27,0.32); border-left: 2.4pt solid var(--red); border-radius: 3.5pt; padding: 3.5pt 7pt; font-size: 6.9pt; color: #7B1510; margin-bottom: 5pt; }
  .qa-rules { display: grid; grid-template-columns: 1fr 1fr; gap: 5pt; margin-bottom: 5pt; }
  .qa-rule { background: var(--paper); border: 0.6pt solid var(--line); border-left: 2.2pt solid var(--teal); border-radius: 4pt; padding: 4.5pt 7pt; font-size: 6.8pt; line-height: 1.45; break-inside: avoid; }
  .qa-rule h4 { margin: 0 0 2pt; font-size: 7.6pt; color: var(--teal-deep); }
  .qa-rule.pending { border-left-color: var(--red); }
  .qa-rule.pending h4 { color: var(--red-deep); }
  .qa-rule-wide { grid-column: 1 / -1; }
  .qa-sign { display: grid; grid-template-columns: 1.3fr 1fr 0.8fr; gap: 8pt; margin-top: 6pt; padding: 6pt 8pt; border: 0.6pt solid rgba(182,132,43,0.48); border-radius: 4pt; background: #FFFFFF; font-size: 7pt; color: var(--ink-soft); }
"""
