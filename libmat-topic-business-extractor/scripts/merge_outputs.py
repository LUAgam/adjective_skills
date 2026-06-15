#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "3.0"

ARRAY_GROUPS = [
    "page_facts",
    "business_steps",
    "ui_components",
    "resource_semantics",
    "differences",
    "operation_workflow",
    "workflow_edges",
    "optional_branches",
    "stop_conditions",
    "unsupported_edges",
    "gaps",
    "unsupported_claims",
    "quality_audit",
]

FACT_GROUPS_REQUIRING_EVIDENCE = [
    "page_facts",
    "business_steps",
    "ui_components",
    "resource_semantics",
    "differences",
    "operation_workflow",
    "workflow_edges",
    "optional_branches",
    "stop_conditions",
    "unsupported_edges",
    "unsupported_claims",
]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def present(value: Any) -> bool:
    return value not in (None, "", [], {})


def item_key(item: dict[str, Any], fallback: str, index: int) -> str:
    return str(item.get("id") or item.get("name") or item.get("title") or item.get("claim") or f"{fallback}_{index}")


def stable(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def merge_values(left: Any, right: Any) -> Any:
    if isinstance(left, list) or isinstance(right, list):
        values: list[Any] = []
        seen: set[str] = set()
        for value in as_list(left) + as_list(right):
            key = stable(value)
            if key not in seen:
                seen.add(key)
                values.append(value)
        return values
    if isinstance(left, dict) and isinstance(right, dict):
        merged = dict(left)
        for key, value in right.items():
            merged[key] = merge_values(merged.get(key), value) if key in merged else value
        return merged
    return left if present(left) else right


def merge_unique(items: list[dict[str, Any]], fallback: str) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        key = item_key(item, fallback, index)
        if key not in merged:
            merged[key] = dict(item)
            continue
        for field, value in item.items():
            merged[key][field] = merge_values(merged[key].get(field), value)
    return list(merged.values())


def compact(value: Any, fallback: str = "无", max_chars: int = 220) -> str:
    if not present(value):
        return fallback
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value)
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def render_value(value: Any, *, limit: int | None = None) -> str:
    if not present(value):
        return '<span class="muted">无</span>'
    if isinstance(value, dict):
        return f"<pre><code>{escape(json.dumps(value, ensure_ascii=False, indent=2))}</code></pre>"
    if isinstance(value, list):
        values = value[:limit] if limit is not None else value
        if all(not isinstance(item, (dict, list)) for item in values):
            return '<div class="tags">' + "".join(f"<code>{escape(str(item))}</code>" for item in values) + "</div>"
        return "<ul>" + "".join(f"<li>{render_value(item)}</li>" for item in values) + "</ul>"
    return f"<p>{escape(str(value))}</p>"


def detail(label: str, value: Any, *, limit: int | None = None) -> str:
    if not present(value):
        return ""
    return f"<h3>{escape(label)}</h3>{render_value(value, limit=limit)}"


def details(title: str, body: str) -> str:
    if not body.strip():
        return ""
    return f"<details><summary>{escape(title)}</summary><div class=\"details-body\">{body}</div></details>"


def evidence(item: dict[str, Any], *, limit: int = 10) -> str:
    return detail("证据", item.get("evidence_paths"), limit=limit)


def card_fact(label: str, value: Any) -> str:
    return f"""
      <div class="fact">
        <span>{escape(label)}</span>
        <strong>{escape(compact(value, max_chars=140))}</strong>
      </div>
"""


def render_layout(title: str, active: str, body: str) -> str:
    nav_items = [
        ("index.html", "index", "总览"),
        ("business-flow.html", "flow", "用户流程"),
        ("ui-components.html", "components", "组件规格"),
        ("domain-differences.html", "differences", "领域差异"),
    ]
    nav = "".join(
        f'<a class="{"active" if key == active else ""}" href="{href}">{label}</a>'
        for href, key, label in nav_items
    )
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f8fa;
      --panel: #fff;
      --text: #17202a;
      --muted: #647182;
      --line: #d9dee7;
      --accent: #1f6feb;
      --accent-soft: #e8f1ff;
      --warn: #8a4b00;
      --warn-soft: #fff4da;
      --bad: #a32222;
      --bad-soft: #ffecec;
      --radius: 8px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif;
      font-size: 15px;
      line-height: 1.65;
    }}
    header {{ background: var(--panel); border-bottom: 1px solid var(--line); }}
    .wrap {{ width: min(1180px, calc(100vw - 40px)); margin: 0 auto; }}
    .topbar {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 18px 0 14px; }}
    h1 {{ margin: 0; font-size: 24px; line-height: 1.25; letter-spacing: 0; }}
    .meta {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
    nav {{ display: flex; gap: 6px; overflow-x: auto; padding-bottom: 12px; }}
    nav a {{ text-decoration: none; color: var(--text); border: 1px solid var(--line); border-radius: var(--radius); padding: 7px 11px; background: #fff; white-space: nowrap; }}
    nav a.active {{ color: #0b4fb3; border-color: #94bdf6; background: var(--accent-soft); }}
    main {{ padding: 22px 0 46px; }}
    section, .card {{ background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 18px; margin: 0 0 14px; }}
    h2 {{ margin: 0 0 10px; font-size: 18px; line-height: 1.35; letter-spacing: 0; }}
    h3 {{ margin: 16px 0 8px; font-size: 15px; letter-spacing: 0; }}
    p {{ margin: 0 0 12px; }}
    ul, ol {{ margin: 8px 0 0 22px; padding: 0; }}
    li {{ margin: 4px 0; }}
    .muted {{ color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }}
    .metric, .fact {{ border: 1px solid var(--line); border-radius: var(--radius); background: #fff; padding: 12px; min-width: 0; }}
    .metric strong {{ display: block; font-size: 24px; line-height: 1.2; }}
    .fact span {{ display: block; color: var(--muted); font-size: 12px; margin-bottom: 4px; }}
    .fact strong {{ display: block; font-size: 13px; line-height: 1.5; overflow-wrap: anywhere; }}
    .outline {{ list-style: none; margin-left: 0; display: grid; gap: 10px; }}
    .outline li {{ display: grid; grid-template-columns: 40px minmax(0, 1fr); gap: 12px; border: 1px solid var(--line); border-radius: var(--radius); padding: 12px; background: #fff; }}
    .num {{ width: 30px; height: 30px; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: var(--accent-soft); color: #0b4fb3; font-weight: 700; font-size: 13px; }}
    .step {{ display: grid; grid-template-columns: 46px minmax(0, 1fr); gap: 14px; padding: 0; overflow: hidden; }}
    .step-marker {{ background: #eef4ff; border-right: 1px solid var(--line); display: flex; align-items: flex-start; justify-content: center; padding-top: 18px; color: #0b4fb3; font-weight: 700; font-size: 14px; }}
    .step-body {{ padding: 16px 18px 16px 0; min-width: 0; }}
    .facts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin: 12px 0; }}
    .badge {{ display: inline-block; border: 1px solid #c9d8f2; background: #f4f8ff; color: #315f9c; border-radius: 999px; padding: 3px 9px; font-size: 12px; margin-bottom: 8px; }}
    .warning {{ background: var(--warn-soft); border-color: #f0c36a; color: var(--warn); }}
    .bad {{ background: var(--bad-soft); border-color: #f0a0a0; color: var(--bad); }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    code {{ display: inline-block; max-width: 100%; overflow-wrap: anywhere; border: 1px solid #d5dbe5; border-radius: 6px; background: #f3f5f8; padding: 2px 6px; font-size: 12px; line-height: 1.5; }}
    pre {{ margin: 8px 0 0; max-width: 100%; overflow-x: auto; }}
    pre code {{ display: block; white-space: pre; padding: 10px; }}
    details {{ border-top: 1px solid var(--line); margin-top: 12px; padding-top: 10px; }}
    summary {{ cursor: pointer; color: #1e4f86; font-weight: 650; user-select: none; }}
    .details-body {{ padding: 8px 0 0; }}
    @media (max-width: 720px) {{
      .wrap {{ width: min(100vw - 24px, 1180px); }}
      .topbar {{ align-items: flex-start; flex-direction: column; gap: 8px; }}
      .meta {{ white-space: normal; }}
      section, .card {{ padding: 14px; }}
      .step {{ grid-template-columns: 36px minmax(0, 1fr); }}
      .step-body {{ padding: 14px 14px 14px 0; }}
      .outline li {{ grid-template-columns: 34px minmax(0, 1fr); }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <div class="topbar"><h1>{escape(title)}</h1><div class="meta">生成时间：{generated}</div></div>
      <nav>{nav}</nav>
    </div>
  </header>
  <main class="wrap">
{body}
  </main>
</body>
</html>
"""


def collect_fragments(fragments_dir: Path) -> tuple[list[str], list[dict[str, Any]]]:
    paths: list[str] = []
    fragments: list[dict[str, Any]] = []
    for path in sorted(fragments_dir.glob("**/business-fragment.json")):
        data = load_json(path)
        if isinstance(data, dict):
            paths.append(str(path))
            data["_source_path"] = str(path)
            fragments.append(data)
    return paths, fragments


def collect_actor_profile(fragments: list[dict[str, Any]]) -> dict[str, Any]:
    for fragment in fragments:
        scope = fragment.get("scope")
        if isinstance(scope, dict) and isinstance(scope.get("actor_profile"), dict):
            return scope["actor_profile"]
    for fragment in fragments:
        profile = fragment.get("actor_profile")
        if isinstance(profile, dict):
            return profile
    return {}


def collect_groups(fragments: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups = {name: [] for name in ARRAY_GROUPS}
    for fragment in fragments:
        for name in ARRAY_GROUPS:
            groups[name].extend(item for item in as_list(fragment.get(name)) if isinstance(item, dict))
        groups["business_steps"].extend(item for item in as_list(fragment.get("business_flows")) if isinstance(item, dict))
        groups["differences"].extend(item for item in as_list(fragment.get("domain_differences")) if isinstance(item, dict))
    return {name: merge_unique(items, name.rstrip("s") or "item") for name, items in groups.items()}


def validation(model: dict[str, Any], fragments: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    for index, fragment in enumerate(fragments):
        source = fragment.get("_source_path") or f"fragment[{index}]"
        if not present(fragment.get("worker_type")):
            errors.append(f"{source} missing worker_type")
        if not present(fragment.get("worker_id")):
            errors.append(f"{source} missing worker_id")

    for group in FACT_GROUPS_REQUIRING_EVIDENCE:
        for index, item in enumerate(model.get(group, [])):
            if not present(item.get("evidence_paths")):
                errors.append(f"{group}[{index}] missing evidence_paths")

    for index, item in enumerate(model.get("operation_workflow", [])):
        for field in ["actor_intent", "inputs", "outputs", "decision_rule", "evidence_boundary"]:
            if not present(item.get(field)):
                errors.append(f"operation_workflow[{index}] missing {field}")

    for index, item in enumerate(model.get("workflow_edges", [])):
        if item.get("type") not in {"verified_system_transition", "manual_context_transfer", "optional_research_branch", "blocked_or_unsupported"}:
            errors.append(f"workflow_edges[{index}] missing/invalid type")
        if not present(item.get("condition")):
            errors.append(f"workflow_edges[{index}] missing condition")

    for index, item in enumerate(model.get("ui_components", [])):
        if not present(item.get("responsibility")):
            warnings.append(f"ui_components[{index}] missing responsibility")
        if not present(item.get("visual_structure")):
            warnings.append(f"ui_components[{index}] missing visual_structure")
        if not present(item.get("implementation_boundaries")):
            warnings.append(f"ui_components[{index}] missing implementation_boundaries")

    for index, item in enumerate(model.get("business_steps", [])):
        if not present(item.get("user_goal") or item.get("description") or item.get("summary")):
            warnings.append(f"business_steps[{index}] missing user_goal/description")

    for index, item in enumerate(model.get("quality_audit", [])):
        if item.get("blocking") is True:
            errors.append(f"quality_audit[{index}] blocking finding: {compact(item.get('finding'))}")

    if not model.get("operation_workflow"):
        warnings.append("operation_workflow missing; business-flow.html will use legacy business_steps fallback")

    return {"ok": not errors, "errors": errors, "warnings": warnings}


def render_index(model: dict[str, Any]) -> str:
    counts = [
        ("流程步骤", len(model.get("operation_workflow", []))),
        ("流程边", len(model.get("workflow_edges", []))),
        ("页面事实", len(model.get("page_facts", []))),
        ("UI 组件", len(model.get("ui_components", []))),
        ("资源语义", len(model.get("resource_semantics", []))),
        ("领域差异", len(model.get("differences", []))),
        ("证据缺口", len(model.get("gaps", []))),
    ]
    metrics = "".join(f'<div class="metric"><strong>{count}</strong><span>{escape(label)}</span></div>' for label, count in counts)
    validation_class = "card" if model["validation"]["ok"] else "card bad"
    body = f"""
    <section>
      <h2>抽取结果总览</h2>
      <p>本结果由子 agent fragment 合并生成。主 agent 只负责编排、验证和合并；具体页面事实、资源语义、组件规格、流程合成和审计结论应来自对应 worker。</p>
      <div class="grid">{metrics}</div>
    </section>
    <section>
      <h2>目标用户</h2>
      {render_value(model.get("actor_profile"))}
    </section>
    <section class="{validation_class}">
      <h2>质量门禁</h2>
      <p>结果：{escape("通过" if model["validation"]["ok"] else "存在阻塞")}</p>
      {detail("错误", model["validation"].get("errors"))}
      {detail("警告", model["validation"].get("warnings"))}
    </section>
"""
    return render_layout("LibMat 业务与 UI 可复刻规格", "index", body)


def render_workflow_step(item: dict[str, Any], index: int) -> str:
    order = item.get("order") or index
    title = item.get("title") or item.get("name") or item.get("id") or f"步骤 {order}"
    body = f"""
      <section class="step" id="workflow-{escape(str(item.get('id') or order))}">
        <div class="step-marker">{int(order):02d}</div>
        <div class="step-body">
          <span class="badge">用户操作步骤</span>
          <h2>{escape(str(title))}</h2>
          <p>{escape(compact(item.get("actor_intent") or item.get("purpose") or item.get("user_goal") or item.get("description"), "暂无意图说明", 360))}</p>
          <div class="facts">
            {card_fact("输入", item.get("inputs") or item.get("preconditions"))}
            {card_fact("用户动作", item.get("user_action") or item.get("ordered_flow") or item.get("user_actions"))}
            {card_fact("系统观察", item.get("system_observation") or item.get("system_feedback"))}
            {card_fact("决策规则", item.get("decision_rule") or item.get("decision_or_next_step"))}
            {card_fact("输出", item.get("outputs") or item.get("postconditions"))}
            {card_fact("证据边界", item.get("evidence_boundary") or item.get("exceptions_or_gaps"))}
          </div>
          {details("展开下一步判断", render_value(item.get("next_decisions") or item.get("alternative_paths")))}
          {details("展开关联 fragment", render_value(item.get("related_fragment_ids")))}
          {details("展开证据路径", render_value(item.get("evidence_paths"), limit=12))}
        </div>
      </section>
"""
    return body


def render_business_flow(model: dict[str, Any]) -> str:
    workflow = model.get("operation_workflow", [])
    actor = model.get("actor_profile", {})
    if workflow:
        ordered = sorted(workflow, key=lambda item: item.get("order") if isinstance(item.get("order"), int) else 9999)
        outline = "".join(
            f"""
            <li>
              <div class="num">{(item.get("order") or index):02d}</div>
              <div><strong>{escape(str(item.get("title") or item.get("id") or f"步骤 {index}"))}</strong><p>{escape(compact(item.get("actor_intent") or item.get("decision_rule"), max_chars=220))}</p></div>
            </li>
"""
            for index, item in enumerate(ordered, 1)
        )
        steps = "\n".join(render_workflow_step(item, index) for index, item in enumerate(ordered, 1))
        edges = render_edges(model.get("workflow_edges", []), "流程衔接")
        resources = render_resources(model.get("resource_semantics", []))
        body = f"""
        <section>
          <h2>目标用户与研究目标</h2>
          {render_value(actor)}
        </section>
        <section>
          <h2>用户操作流程大纲</h2>
          <p>大纲由 <code>actor-workflow-synthesizer</code> 输出，按目标用户的决策流程组织，而不是按页面清单组织。</p>
          <ol class="outline">{outline}</ol>
        </section>
        <section>
          <h2>步骤具体内容</h2>
          <p>每一步说明用户意图、输入、动作、系统观察、决策规则、输出和证据边界。</p>
        </section>
        {steps}
        {edges}
        {resources}
"""
        return render_layout("用户视角业务流程", "flow", body)

    legacy = model.get("business_steps", [])
    if not legacy:
        return render_layout("用户视角业务流程", "flow", '<section><h2>用户视角业务流程</h2><p class="muted">暂无 workflow 或 business_steps fragment。</p></section>')
    cards = []
    for index, item in enumerate(legacy, 1):
        converted = {
            "order": index,
            "title": item.get("name") or item.get("id"),
            "actor_intent": item.get("user_goal") or item.get("description") or item.get("summary"),
            "inputs": item.get("preconditions"),
            "user_action": item.get("ordered_flow") or item.get("user_actions"),
            "system_observation": item.get("system_feedback"),
            "decision_rule": item.get("decision_or_next_step"),
            "outputs": item.get("postconditions") or item.get("business_value"),
            "evidence_boundary": item.get("exceptions_or_gaps"),
            "evidence_paths": item.get("evidence_paths"),
        }
        cards.append(render_workflow_step(converted, index))
    body = """
    <section class="warning">
      <h2>Legacy 流程降级展示</h2>
      <p>未找到 <code>operation_workflow</code>。当前页面根据 legacy <code>business_steps</code> 渲染，不代表已完成 actor-workflow-synthesizer 的跨入口流程合成。</p>
    </section>
""" + "\n".join(cards)
    return render_layout("用户视角业务流程", "flow", body)


def render_edges(edges: list[dict[str, Any]], title: str) -> str:
    if not edges:
        return ""
    cards = []
    for item in edges:
        edge_type = item.get("type") or "unknown"
        css = "card warning" if edge_type in {"manual_context_transfer", "optional_research_branch"} else "card"
        if edge_type == "blocked_or_unsupported":
            css = "card bad"
        cards.append(
            f"""
            <div class="{css}">
              <h3>{escape(str(item.get("from", "未知来源")))} -> {escape(str(item.get("to", "未知目标")))}</h3>
              <div class="facts">
                {card_fact("衔接类型", edge_type)}
                {card_fact("条件", item.get("condition"))}
                {card_fact("转移上下文", item.get("transferred_context"))}
                {card_fact("不支持写法", item.get("not_supported_as"))}
              </div>
              {details("展开证据路径", render_value(item.get("evidence_paths"), limit=10))}
            </div>
"""
        )
    return f"<section><h2>{escape(title)}</h2>{''.join(cards)}</section>"


def render_resources(resources: list[dict[str, Any]]) -> str:
    if not resources:
        return ""
    cards = []
    for item in resources:
        cards.append(
            f"""
            <div class="card">
              <h3>{escape(str(item.get("name") or item.get("id") or "未命名资源"))}</h3>
              <div class="facts">
                {card_fact("资源类型", item.get("resource_type"))}
                {card_fact("领域用途", item.get("domain_purpose"))}
                {card_fact("输入要求", item.get("input_requirements"))}
                {card_fact("输出/预测", item.get("output_or_prediction"))}
                {card_fact("用户使用场景", item.get("scientist_use_case") or item.get("user_use_case"))}
                {card_fact("证据边界", item.get("evidence_boundary"))}
              </div>
              {details("展开匹配 workflow 输出", render_value(item.get("matches_workflow_outputs")))}
              {details("展开不支持项", render_value(item.get("does_not_support")))}
              {details("展开证据路径", render_value(item.get("evidence_paths"), limit=10))}
            </div>
"""
        )
    return f"<section><h2>资源语义</h2>{''.join(cards)}</section>"


def render_components(model: dict[str, Any]) -> str:
    components = model.get("ui_components", [])
    if not components:
        return render_layout("程序员视角 UI 组件规格", "components", '<section><h2>程序员视角 UI 组件规格</h2><p class="muted">暂无 UI component fragment。</p></section>')
    cards = []
    for item in components:
        cards.append(
            f"""
            <section>
              <h2>{escape(str(item.get("name") or item.get("id") or "未命名组件"))}</h2>
              <p>{escape(compact(item.get("responsibility") or item.get("description") or item.get("summary"), "暂无职责说明", 320))}</p>
              {detail("组件分类", item.get("category"))}
              {detail("组件层级", item.get("component_hierarchy"))}
              {detail("视觉结构", item.get("visual_structure"))}
              {detail("布局规则", item.get("layout_rules"))}
              {detail("控件清单", item.get("control_inventory"))}
              {detail("状态模型", item.get("state_model"))}
              {detail("Props / Config", item.get("props"))}
              {detail("事件", item.get("events"))}
              {detail("输出契约", item.get("output_contract"))}
              {detail("交互行为", item.get("interaction_behavior"))}
              {detail("数据依赖", item.get("data_dependencies"))}
              {detail("集成说明", item.get("integration_notes"))}
              {detail("实现边界", item.get("implementation_boundaries"))}
              {detail("测试场景", item.get("test_scenarios"))}
              {evidence(item)}
            </section>
"""
        )
    return render_layout("程序员视角 UI 组件规格", "components", "".join(cards))


def render_differences(model: dict[str, Any]) -> str:
    blocks = ["<section><h2>领域/页面/变体差异</h2><p>差异用于指导业务分支、组件配置和实现边界。</p></section>"]
    if model.get("differences"):
        cards = []
        for item in model["differences"]:
            cards.append(
                f"""
                <div class="card">
                  <h3>{escape(str(item.get("title") or item.get("id") or "未命名差异"))}</h3>
                  {detail("维度", item.get("dimension"))}
                  {detail("摘要", item.get("summary"))}
                  {detail("共同行为", item.get("common_behavior"))}
                  {detail("变体行为", item.get("variant_behavior"))}
                  {detail("比较域", item.get("compared_domains"))}
                  {detail("实现影响", item.get("implementation_impact"))}
                  {evidence(item)}
                </div>
"""
            )
        blocks.append("<section><h2>差异</h2>" + "".join(cards) + "</section>")
    if model.get("unsupported_edges"):
        blocks.append(render_edges(model["unsupported_edges"], "不支持的流程边"))
    if model.get("gaps"):
        cards = []
        for item in model["gaps"]:
            cards.append(
                f"""
                <div class="card warning">
                  <h3>{escape(str(item.get("summary") or item.get("id") or "未命名缺口"))}</h3>
                  {detail("影响", item.get("impact"))}
                  {detail("最深支持层", item.get("deepest_supported_layer"))}
                  {evidence(item)}
                </div>
"""
            )
        blocks.append("<section><h2>证据缺口</h2>" + "".join(cards) + "</section>")
    if model.get("unsupported_claims"):
        cards = []
        for item in model["unsupported_claims"]:
            cards.append(
                f"""
                <div class="card bad">
                  <h3>{escape(str(item.get("claim") or item.get("id") or "未命名不支持结论"))}</h3>
                  {detail("原因", item.get("reason"))}
                  {evidence(item)}
                </div>
"""
            )
        blocks.append("<section><h2>不支持结论</h2>" + "".join(cards) + "</section>")
    if model.get("quality_audit"):
        cards = []
        for item in model["quality_audit"]:
            css = "card bad" if item.get("blocking") else "card warning"
            cards.append(
                f"""
                <div class="{css}">
                  <h3>{escape(str(item.get("id") or "审计发现"))}</h3>
                  {detail("严重级别", item.get("severity"))}
                  {detail("目标", item.get("target"))}
                  {detail("发现", item.get("finding"))}
                  {detail("建议", item.get("recommendation"))}
                </div>
"""
            )
        blocks.append("<section><h2>质量审计</h2>" + "".join(cards) + "</section>")
    return render_layout("领域/页面/变体差异", "differences", "".join(blocks))


def remove_legacy_markdown(out_dir: Path) -> None:
    for name in ["business-flow.md", "ui-components.md", "database-differences.md", "domain-differences.md"]:
        path = out_dir / name
        if path.exists():
            path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge subagent business extraction fragments into HTML and JSON.")
    parser.add_argument("--fragments-dir", required=True, help="Directory containing **/business-fragment.json files.")
    parser.add_argument("--out-dir", required=True, help="Output directory for merged docs.")
    args = parser.parse_args()

    fragments_dir = Path(args.fragments_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    source_fragments, fragments = collect_fragments(fragments_dir)
    groups = collect_groups(fragments)

    model: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "actor_profile": collect_actor_profile(fragments),
        **groups,
        "source_fragments": source_fragments,
    }
    model["validation"] = validation(model, fragments)
    validation_report = {
        "schema_version": SCHEMA_VERSION,
        "ok": model["validation"]["ok"],
        "counts": {name: len(model.get(name, [])) for name in ARRAY_GROUPS},
        "source_fragments": len(source_fragments),
        "errors": model["validation"]["errors"],
        "warnings": model["validation"]["warnings"],
    }

    write_json(out_dir / "business-model.json", model)
    write_json(out_dir / "validation-report.json", validation_report)
    remove_legacy_markdown(out_dir)
    write_text(out_dir / "index.html", render_index(model))
    write_text(out_dir / "business-flow.html", render_business_flow(model))
    write_text(out_dir / "ui-components.html", render_components(model))
    differences = render_differences(model)
    write_text(out_dir / "domain-differences.html", differences)
    write_text(out_dir / "database-differences.html", differences)
    print(json.dumps({"ok": model["validation"]["ok"], "out_dir": str(out_dir), "errors": model["validation"]["errors"], "warnings": model["validation"]["warnings"]}, ensure_ascii=False))
    return 0 if model["validation"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
