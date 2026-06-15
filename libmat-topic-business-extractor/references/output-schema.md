# Output Schema

This schema is topic-generic and subagent-oriented. The main agent validates and merges; workers perform the actual extraction or synthesis.

## Fragment Contract

Every worker writes:

```text
<out-dir>/fragments/<worker-id>/
  business-fragment.json
  summary.md
  validation.json
```

`business-fragment.json`:

```json
{
  "schema_version": "3.0",
  "worker_id": "actor_workflow_synthesizer",
  "worker_type": "evidence-index-worker | page-fact-worker | component-contract-worker | resource-semantics-worker | variant-difference-worker | actor-workflow-synthesizer | quality-auditor-worker",
  "status": "ok | partial | blocked",
  "scope": {
    "topic": "topic label",
    "actor_profile": {
      "role": "material scientist",
      "goal": "role-specific goal",
      "decision_objects": ["candidate material", "formula", "CIF", "target property"]
    },
    "read_paths": ["relative/or/absolute/path"],
    "page_domains": [],
    "component_domains": [],
    "resource_domains": [],
    "variant_domains": []
  },
  "interpretation_layers": {
    "completed": ["I0", "I1"],
    "capped": [{"layer": "I4", "reason": "missing accepted page facts"}]
  },
  "page_facts": [],
  "business_steps": [],
  "ui_components": [],
  "resource_semantics": [],
  "differences": [],
  "operation_workflow": [],
  "workflow_edges": [],
  "optional_branches": [],
  "stop_conditions": [],
  "unsupported_edges": [],
  "gaps": [],
  "unsupported_claims": [],
  "quality_audit": [],
  "evidence_paths": []
}
```

Every factual item inside any array must include `evidence_paths`, except `quality_audit` findings may refer to fragment IDs when the finding is about missing evidence.

## Worker Outputs

### Page Facts

For `page-fact-worker`:

```json
{
  "id": "ai_model_catalog_default",
  "page_domain": "ai_models",
  "state": "default",
  "summary": "Observed model catalog cards and navigation states.",
  "visible_capabilities": ["model cards", "task table", "dataset table"],
  "readonly_or_skipped_actions": ["train", "predict", "upload", "submit"],
  "unsupported_boundaries": ["not a verified prediction flow"],
  "evidence_paths": ["subagents/pages/.../text.txt"]
}
```

### Business Steps

For workers that extract local business actions:

```json
{
  "id": "inspect_distribution_analysis",
  "name": "查看数据分析判断属性分布",
  "actor": "材料科学家",
  "user_goal": "判断当前候选集的性质分布是否支持研究目标。",
  "preconditions": ["用户已有候选材料集合"],
  "trigger": "用户需要理解目标性质分布。",
  "ordered_flow": ["切换数据分析 tab", "查看图表", "判断是否返回筛选或进入模型资源匹配"],
  "system_feedback": ["显示属性分布图", "显示 tooltip/drilldown/no-data state"],
  "decision_or_next_step": "返回筛选、核对详情、记录候选，或进入可选模型资源匹配。",
  "outputs": ["属性分布判断", "候选材料上下文", "是否需要模型资源的判断"],
  "exceptions_or_gaps": ["部分图表只支持 tooltip 或空态"],
  "page_domains": [],
  "ui_components": [],
  "evidence_paths": []
}
```

### UI Components

For `component-contract-worker`:

```json
{
  "id": "ai_model_card",
  "name": "AI 模型卡片",
  "category": "card | table | filter | chart | viewer | form | dialog | navigation | unsupported-state",
  "responsibility": "Display model identity, category, purpose, owner, and date.",
  "component_hierarchy": [],
  "visual_structure": [],
  "layout_rules": [],
  "control_inventory": [],
  "state_model": [],
  "visual_states": [],
  "props": [],
  "events": [],
  "output_contract": {},
  "interaction_behavior": [],
  "data_dependencies": [],
  "integration_notes": [],
  "implementation_boundaries": [],
  "test_scenarios": [],
  "evidence_paths": []
}
```

### Resource Semantics

For `resource-semantics-worker`:

```json
{
  "id": "ecw_model",
  "resource_type": "model | dataset | task | tool | report | simulation | assistant",
  "name": "ECW",
  "category": "regression",
  "domain_purpose": "Predict electrochemical window.",
  "input_requirements": ["chemical formula"],
  "output_or_prediction": ["electrochemical window"],
  "scientist_use_case": "Use when a candidate material has a formula and the scientist needs electrochemical stability screening.",
  "matches_workflow_outputs": ["formula", "candidate material"],
  "does_not_support": ["verified prediction submission"],
  "evidence_boundary": "Model card is visible; prediction execution was not verified.",
  "evidence_paths": []
}
```

### Differences

For `variant-difference-worker`:

```json
{
  "id": "ai_catalog_vs_material_database",
  "title": "AI 模型库不是材料搜索数据库骨架",
  "dimension": "workflow | controls | data | resource | unsupported-state | integration",
  "summary": "AI model catalog exposes model/data resources rather than material search filters.",
  "common_behavior": "Both are usable topic surfaces.",
  "variant_behavior": "Material database produces candidate/material evidence; AI catalog exposes model and data resources.",
  "compared_domains": [],
  "implementation_impact": "Workflow handoff must be manual/contextual unless verified integration exists.",
  "evidence_paths": []
}
```

## Actor Workflow

Only `actor-workflow-synthesizer` should write global workflow synthesis.

`operation_workflow[]`:

```json
{
  "id": "match_ai_resources",
  "order": 7,
  "title": "判断是否需要 AI 模型或数据集补充性质评估",
  "actor_intent": "材料科学家根据候选材料和目标性质判断是否需要模型/数据资源。",
  "inputs": ["candidate materials", "formula", "CIF", "target property", "distribution analysis"],
  "user_action": "Match the target property to visible models and datasets.",
  "system_observation": "ECW predicts electrochemical window from formula; Conductivity predicts ionic conductivity from CIF; datasets include Li-P-S conductivity and experimental conductivity resources.",
  "decision_rule": "Use AI catalog as a read-only resource match only when target property and available inputs align.",
  "outputs": ["matched model candidate", "matched dataset candidate", "unsupported prediction/training boundary"],
  "next_decisions": ["return to filtering", "record model/data candidate", "open future verified prediction flow if collected later"],
  "evidence_boundary": "Cards/tables observed; train/predict/upload/submit were skipped.",
  "related_fragment_ids": [],
  "evidence_paths": []
}
```

`workflow_edges[]`:

```json
{
  "from": "inspect_distribution_analysis",
  "to": "match_ai_resources",
  "type": "verified_system_transition | manual_context_transfer | optional_research_branch | blocked_or_unsupported",
  "condition": "Need model/data support for target property.",
  "transferred_context": ["formula", "CIF", "target property", "candidate material"],
  "not_supported_as": ["automatic jump", "verified prediction", "verified training"],
  "evidence_paths": []
}
```

Use these edge types exactly:

- `verified_system_transition`: browser evidence proves the UI or route transition.
- `manual_context_transfer`: user manually carries context from one surface to another.
- `optional_research_branch`: only taken when the role's research decision requires it.
- `blocked_or_unsupported`: evidence proves the edge is unavailable or unverified.

## Quality Audit

For `quality-auditor-worker`:

```json
{
  "id": "workflow_edge_audit_001",
  "severity": "P0 | P1 | P2 | P3",
  "target": "workflow_edges[0]",
  "finding": "Unverified handoff is presented as required linear flow.",
  "recommendation": "Change edge type to optional_research_branch and state manual context transfer.",
  "blocking": true,
  "evidence_paths": []
}
```

Blocking audit findings must be resolved by a worker retry or reported as accepted residual risk before merge.

## Merged Model

`business-model.json`:

```json
{
  "schema_version": "3.0",
  "actor_profile": {},
  "operation_workflow": [],
  "workflow_edges": [],
  "page_facts": [],
  "business_steps": [],
  "ui_components": [],
  "resource_semantics": [],
  "differences": [],
  "gaps": [],
  "unsupported_claims": [],
  "quality_audit": [],
  "source_fragments": [],
  "validation": {"ok": true, "errors": [], "warnings": []}
}
```

## Validation Gates

Main agent validation must fail on:

- missing `worker_type`
- missing assigned worker output files
- worker writes outside its assigned directory
- factual item without `evidence_paths`
- `operation_workflow` without actor intent, inputs, outputs, decision rule, or evidence boundary
- workflow edge without `type`, `condition`, and `evidence_paths`
- unverified train/predict/upload/submit/chat/create/delete actions written as confirmed
- UI component without responsibility, visual structure or implementation boundary
- blocking `quality_audit` finding

Warnings are allowed for:

- legacy `business_steps` without full workflow fields
- lower-layer evidence that caps an interpretation layer
- partial components where the worker records explicit gaps

Final user-facing outputs are HTML. Worker `summary.md` files are internal.
