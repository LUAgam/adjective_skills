---
name: codex-flow-orchestration
description: Codex main-agent and worker/subagent orchestration rules for complex LibMat flow collection, with Codex-session workers as the default delegation backend.
---

# Codex Flow Orchestration

Use this reference when the user describes a multi-page flow, asks for deep collection across pages/components, or wants demo/runtime alignment from a real user journey.

## Role Split

The main agent is the scheduler, merge owner, and risk adjudicator. It should keep global attention on:

- understanding the user flow;
- building the flow skeleton and page graph;
- identifying every stable subpage/page domain that must become a page-domain task;
- identifying complex regions inside each subpage that must become component-domain tasks;
- writing task packets;
- validating worker fragments;
- retrying failed local tasks with fresh worker sessions;
- merging global coverage, layer status, flow status, and alignment findings;
- making final confirmed/skipped/gap decisions.

Workers are local collection units. By default, a worker is a fresh Codex CLI session launched through `.codex/skills/codex-session-worker-delegation`. When a built-in subagent backend is explicitly selected, the same task-packet and fragment contract still applies. Workers should handle bounded page-domain or component-domain evidence collection such as:

- page-domain deep collection;
- dropdown/filter/control inventory;
- icon, hover, and drill-down probing;
- chart, viewer, iframe, dialog, drawer, and tab collection;
- result/detail content sampling;
- runtime/demo target collection;
- one category of alignment review.

Scripts are primitives, not global orchestrators. Use `scripts/libmat_deep_collect.py` for L1 baseline capture, `scripts/validate_artifact.py` for artifact quality gates, and `.codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py` for default worker-session launch and worker-fragment validation.

## Delegation Backend

Record `delegation_backend` beside `orchestration_mode` in `run-contract.json` and `flow-status.json`.

Supported values:

- `codex_session`: default for `subagent_backed`; launch each task packet with `codex-session-worker-delegation`.
- `builtin_subagent`: use only when platform subagents are explicitly available and intentionally selected.
- `none`: use with `main_agent_only` or `sequential_fallback`.

For `codex_session`, the main agent should:

1. Write a complete `subagent-task.json` packet.
2. Set `delegation.timeout_seconds=3600` by default.
3. Run `.codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py --task <task> --workdir <worker-workspace>`. For non-strict runs this may be the repo root; for strict runs it must be the worker's isolated workspace.
4. Monitor long-running workers only through read-only checks: `monitor_codex_worker.py`, `tail worker.err`, output-directory timestamps, and `worker-launch.json`.
5. Do not write to worker stdin, call explicit resume, kill the worker, or launch a duplicate worker for the same task just to check progress.
6. Read `worker-session.json`, `worker-validation.json`, stdout/stderr, and required fragment files from the worker output directory.
7. Merge only fragments that pass acceptance checks.
8. Retry with a new task packet and a fresh Codex session. Use explicit resume only for same-task continuation before adjudication, not progress checks or normal retry.

Codex-session workers are isolated sessions. They do not inherit any reference text, browser observations, or reasoning loaded by the main agent. Before launching a worker, the main agent must put the task-local rules into the packet:

- `inputs.required_references`: exact reference files the worker must read before collecting.
- `worker_context.rule_summary`: short acceptance-critical rules in plain language.
- `worker_context.component_gates`: component evidence gates for every component type in scope.
- `worker_context.downstream_targets`: observable UI/network/content states that prove business effect.
- `worker_context.claim_caps`: conditions that force a claim to stop at L2, L3, or L4 instead of L5.
- `acceptance.criteria`: component-specific criteria, not only generic JSON/file existence checks.

If these fields are missing for L3-L6 or component-domain work, refine the task packet before launching. Do not assume that a worker will rediscover the correct skill rules by itself.

## Strict Worker Isolation

Use `isolation.mode=strict` when the user requests full isolation or when concurrent workers may pollute each other's workspace, browser state, temp files, caches, or output artifacts.

Strict isolation means each worker attempt gets its own root:

```text
/tmp/libmat-isolated-runs/<flow-id>/<task-id>/
  workspace/
  output/
  tmp/
  browser-profile/
  downloads/
  auth/storage-state.json
```

The main agent creates the root, prepares `workspace/` as a git worktree or repo copy, copies any shared storage state into `auth/storage-state.json`, and launches `codex exec` with `-C <root>/workspace`. The worker may write only to `<root>/output`. The worker must not write to the main repo, main artifact directory, global coverage/layer/flow/alignment files, or another worker's directory.

`strict` still shares the Codex CLI installation, normal Codex configuration, installed skills/plugins, and authentication profile. Use `strict_plus` only when `CODEX_HOME` itself must be isolated; that mode requires a per-worker `codex-home/` and may need copied skill/plugin/auth configuration before launch.

For strict runs, task packets should set:

```json
{
  "isolation": {
    "mode": "strict",
    "root_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>",
    "workspace_policy": "per_worker_worktree_or_copy",
    "workspace_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/workspace",
    "output_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/output",
    "tmp_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/tmp",
    "browser_profile_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/browser-profile",
    "downloads_dir": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/downloads",
    "storage_state_policy": "copy",
    "storage_state_copy": "/tmp/libmat-isolated-runs/<flow-id>/<task-id>/auth/storage-state.json",
    "codex_home_policy": "shared_default",
    "write_scope": "output_dir_only"
  },
  "archive": {
    "mode": "main_agent_verified_archive",
    "main_artifact_subdir": "subagents/<task-id>",
    "archive_after_validation": true
  }
}
```

Accepted strict workers must satisfy: `session_id` exists, worker workspace is not the main repo, output directory is disjoint, storage state is a private copy when provided, evidence paths are inside worker output or explicit read-only baseline paths, no global files were written by the worker, and retries use a new attempt, new isolation root, and fresh Codex session.

## Collection Unit Model

The orchestration model is two-level:

1. Page-domain layer: every stable subpage/page domain is assigned to a page-domain worker when worker delegation is available and authorized.
2. Component-domain layer: complex regions inside a subpage are assigned to component-domain workers when they affect requested claims or require independent evidence.

A stable subpage/page domain has:

- a known URL, route, seed state, baseline artifact, or verified transition;
- a distinct business purpose or independently reportable coverage row;
- safe action bounds;
- no dependency on an unresolved immediate transition;
- a disjoint output directory.

A complex region has one or more of:

- `L3-L6` claim impact;
- independent screenshots, DOM/control/network evidence, or before/after state needs;
- option/dependency behavior that can change data or downstream UI;
- chart, canvas, WebGL, SVG, iframe, viewer, dialog, drawer, complex form, state-differentiated filter control, dense table, result panel, task status, or detail-region behavior;
- enough internal states that collecting it inside the page-domain task would blur ownership or make evidence review hard.

The main agent may inspect a page baseline just enough to identify complex regions. It should not deep-collect those regions locally when component-domain worker task packets can be created.

## Flow Skeleton First

For complex flows, the main agent first performs serial discovery before delegating:

1. Convert the user's natural-language journey into `user-flow.json`.
2. Establish stable start URL, account/storage assumptions, safety policy, and requested depth.
3. Traverse the flow lightly enough to discover page domains, stable URLs, transitions, high-risk actions, and candidate complex regions.
4. Record `flow-status.json` with discovered/blocked transitions.
5. Run or verify L1 baseline artifacts for stable page entries.
6. Create one page-domain task packet for each stable subpage/page domain.
7. Create component-domain task packets for complex regions under each stable subpage.
8. Create an initial coverage matrix and mark queued page/component tasks.

Do not deep-collect every page during skeleton discovery. The goal is to learn dependencies and safe task boundaries.

## Orchestration Mode

Record one mode in `run-contract.json` and `flow-status.json` when flow artifacts are used:

- `main_agent_only`: use for quick `L0-L2` checks, unresolved transitions, credential handling, high-risk decisions, or trivial static regions where worker overhead is larger than the evidence value.
- `subagent_backed`: use by default for deep collection once stable subpages/page domains or complex component regions exist, with disjoint output directories, safe action bounds, and explicit worker authorization. Default `delegation_backend` is `codex_session`; when full isolation is requested, also set `isolation.mode=strict`.
- `sequential_fallback`: use when the work qualifies for `subagent_backed` but no worker backend is available or authorized. Still create task packets when practical, execute them sequentially under the main agent, and record the fallback reason.

Do not report a run as strictly subagent-backed unless task packets and accepted `subagent-fragment.json` outputs exist for the delegated work. When `delegation_backend=codex_session`, also require `worker-session.json` and `worker-validation.json` for each accepted worker task.

## Delegation Policy

Prefer subagent-backed local work after the flow skeleton exists, using `delegation_backend=codex_session` by default. Delegate every stable page-domain task that has:

- stable input URL, route, seed state, or baseline artifact;
- clear page-domain ownership;
- independent output directory;
- safe action bounds;
- acceptance criteria;
- no dependency on another unfinished task's immediate result.

Also delegate every complex component-domain task that has:

- a parent page-domain, baseline artifact, or seed state;
- a specific component/region ownership boundary;
- independent output directory under the parent page or subagent namespace;
- safe action bounds;
- acceptance criteria tied to the component's evidence needs.

Do not delegate:

- unresolved transition discovery;
- user credential handling;
- high-risk action authorization;
- global coverage/layer/alignment merging;
- final risk adjudication;
- tasks that would write global files directly.

If platform rules require explicit user authorization before spawning workers, still create task packets and note that execution is pending authorization. When Codex-session workers are available and authorized, use them for the task packets. If a built-in subagent backend is intentionally selected, record `delegation_backend=builtin_subagent`.

## Task Packet

Every delegated task should have `subagent-task.json` shape:

```json
{
  "task_id": "search_controls_attempt_1",
  "flow_id": "material_search_detail",
  "attempt": 1,
  "max_attempts": 2,
  "assignment": {
    "page_domain": "energetic_search",
    "component_domain": "search controls",
    "task_type": "dropdown_inventory",
    "requested_layers": ["L2", "L3"],
    "component_type": "standard_filter_control"
  },
  "inputs": {
    "url_or_route": "https://dev.lib-mat.ac.cn/energetic",
    "storage_state_path": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/auth/storage-state.json",
    "baseline_artifact_dir": "steps/01-search",
    "artifact_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/output",
    "required_references": [
      ".codex/skills/libmat-deep-page-collector/references/codex-flow-orchestration.md",
      ".codex/skills/libmat-deep-page-collector/references/evidence-interaction-and-reporting.md",
      ".codex/skills/libmat-deep-page-collector/references/worker-component-gates.md"
    ]
  },
  "worker_context": {
    "rule_summary": [
      "Read inputs.required_references before browser collection.",
      "Do not claim a higher layer than the captured evidence supports.",
      "For any complex or visually stateful control, record explicit gaps instead of relying on page-level screenshots."
    ],
    "component_gates": [],
    "interaction_gates": [
      "latent_interaction_capability_map when component may support hover/click/drill/selection",
      "representative_hover_probe_or_classified_gap for L5 visual/chart/viewer tasks",
      "representative_click_or_drill_probe_or_classified_noop for L5 visual/chart/viewer tasks",
      "downstream_delta_or_noop_verified with screenshot/DOM/network/URL/result evidence"
    ],
    "downstream_targets": [
      "selected chips or form/query state",
      "request payload or URL/query when filtering is involved",
      "result count, table rows, chart data, detail route, or no-data state"
    ],
    "claim_caps": [
      "Style-only or DOM-only evidence caps filter behavior at L3.",
      "Click-selected evidence without downstream request/content evidence caps filter claims at L4.",
      "Display-mode toggle evidence does not prove hover/click/drill capability.",
      "Unsafe or unprobed states must be recorded as unverified_gap."
    ]
  },
  "bounds": {
    "allowed_action_classes": ["read_only_safe", "query_safe"],
    "forbidden_action_classes": ["submit", "save", "delete", "download", "upload", "logout"],
    "safety_policy_path": "policies/interaction-safety.json",
    "must_not_write": [
      "coverage-matrix.json",
      "layer-status.json",
      "flow-status.json",
      "alignment/findings.json",
      "final-report.md"
    ]
  },
  "outputs": {
    "output_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/output",
    "required_files": [
      "subagent-fragment.json",
      "coverage-fragment.json",
      "layer-status-fragment.json",
      "summary.md"
    ]
  },
  "delegation": {
    "backend": "codex_session",
    "worker_skill": "codex-session-worker-delegation",
    "worker_type": "codex_cli_session",
    "timeout_seconds": 3600
  },
  "isolation": {
    "mode": "strict",
    "root_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1",
    "workspace_policy": "per_worker_worktree_or_copy",
    "workspace_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/workspace",
    "output_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/output",
    "tmp_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/tmp",
    "browser_profile_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/browser-profile",
    "downloads_dir": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/downloads",
    "storage_state_policy": "copy",
    "storage_state_copy": "/tmp/libmat-isolated-runs/material_search_detail/search_controls_attempt_1/auth/storage-state.json",
    "codex_home_policy": "shared_default",
    "write_scope": "output_dir_only"
  },
  "archive": {
    "mode": "main_agent_verified_archive",
    "main_artifact_subdir": "subagents/search_controls_attempt_1",
    "archive_after_validation": true
  },
  "acceptance": {
    "criteria": [
      "subagent_fragment_exists",
      "json_parseable",
      "coverage_fragment_has_evidence",
      "claims_have_evidence_paths",
      "worker_workspace_isolated",
      "output_dir_disjoint",
      "storage_state_private_copy",
      "evidence_paths_within_output_or_baseline",
      "dropdowns_expanded_or_gap_recorded",
      "skipped_actions_have_reason",
      "no_global_file_writes",
      "summary_present"
    ]
  },
  "worker_instructions": [
    "Read every file listed in inputs.required_references before collecting.",
    "Write only inside outputs.output_dir.",
    "Do not write to the main repo, main artifact directory, or any other worker directory.",
    "Do not update global coverage, layer, flow, alignment, or final report files.",
    "Record explicit gaps instead of relying on chat-only conclusions."
  ]
}
```

Each worker must write only within its assigned output directory and must not rewrite global coverage, layer status, flow status, findings, or final report files.

Task-packet naming should make the layer explicit:

- non-strict page-domain tasks: `subagents/pages/<page-domain>/<task-id>/`
- non-strict component-domain tasks: `subagents/pages/<page-domain>/components/<component-domain>/<task-id>/`
- strict worker roots: `/tmp/libmat-isolated-runs/<flow-id>/<task-id>/`
- main-agent verified archives: `<main-artifact-dir>/subagents/<task-id>/`

Page-domain task packets should request the page inventory, safe controls, content samples, and any local gaps that only require the page owner. Component-domain task packets should request only the bounded complex region and must name the parent page-domain, seed state, exact region boundary, component type, and L4/L5 downstream evidence when relevant.

Page-domain workers must also report discovered complex regions. If a page-domain worker sees a chart, iframe/viewer/editor, dialog/drawer/popover, dense table/result list, dependent filter, form/workbench, task/result panel, or visually stateful repeated control that was not assigned as its own component-domain task, it must add `needs_component_task` coverage/gap rows and must not claim L5 for that region.

For Codex-session workers, add `references/worker-component-gates.md` to `inputs.required_references` by default. The main agent does not need to load all worker gate details for every run, but the worker must receive the gate pack or an equivalent task-local excerpt.

Use this generic component gate mapping when creating component-domain task packets:

| `component_type` | Required gate for L5 |
|---|---|
| `state_differentiated_filter_control` | Per-item or grouped inventory, visual groups, one safe behavior probe per meaningful group, effective filter state/request evidence, downstream result/content evidence or no-data state. |
| `dependent_filter_control` | Upstream option/value inventory, downstream option/value changes, reset/clearing behavior when safe, request/query evidence, downstream result/content evidence. |
| `latent_interaction_component` | Capability map, representative hover/click/focus probe or explicit no-op/gap, downstream state/network/route/content delta or no-delta evidence, classification of tooltip/selection/drill/filter/no-op. |
| `chart_or_visual_analysis` | Chart container screenshot, controls/legend inventory, interaction capability map, representative hover and click/drill classification for rendered data targets, canvas/SVG evidence, data/payload or no-data correspondence. |
| `dense_table_or_result_list` | Columns/fields, representative row samples, pagination/sort/filter probes, row/detail transitions, count/payload evidence, empty/loading/error states. |
| `dialog_drawer_popover` | Trigger, open state screenshot/DOM, contained controls/content, close behavior, skipped unsafe action records. |
| `iframe_viewer_editor` | Frame URL/title, frame DOM/control inventory, screenshot/canvas/SVG evidence, safe viewer controls, cross-origin limitations, read-only API/export evidence when available. |
| `form_or_workbench` | Field inventory, defaults, selector options, validation-only probes, submit state, explicit skipped create/save/submit records unless authorized. |
| `task_status_or_result_panel` | Status filters/labels, operations, read-only detail/result transitions, progress/error/empty states, skipped rerun/delete/download records. |

For `component_type=state_differentiated_filter_control`, include acceptance criteria for `state_control_inventory_complete`, `visual_groups_captured`, `behavior_probe_by_visual_group`, `effective_filter_payload_verified`, and `downstream_result_verified_or_gap_recorded` when L5 is requested. The worker instructions must name the downstream targets to observe, such as request payload fields, selected chips, URL query, result count, table rows, chart data, or no-data state. If the worker cannot capture payload or downstream result evidence, it must cap the component at L4 and record the L5 gap.

For `component_type=chart_or_visual_analysis`, include acceptance criteria for `chart_container_inventory`, `chart_controls_inventory`, `data_payload_or_no_data_correspondence`, `interaction_capability_map`, `representative_hover_probe_or_classified_gap`, `representative_click_or_drill_probe_or_classified_noop`, `coordinate_target_derivation_recorded`, `hit_confidence_recorded`, `affordance_escalation_or_claim_cap_recorded`, `container_probe_not_used_for_no_drilldown`, and `downstream_delta_or_noop_verified`. Display-mode toggles such as bar/line switches are not a substitute for hover/click/drill classification. Container-center, axis, blank-area, tooltip-overlay, or unknown-target clicks are not sufficient for `no_drilldown_observed`; if an action affordance is visible but precise target probing is not completed, classify it as `drilldown_affordance_present_but_unverified`, `component_runtime_supported`, or `unverified_gap` with concrete evidence. If the worker cannot safely perform coordinate probes, it must still classify the capability with concrete evidence and a clear claim cap.

## Fragment Contract

Every worker should return an independent fragment:

```text
/tmp/libmat-isolated-runs/<flow-id>/<task-id>/output/
  subagent-task.json
  worker-launch.json
  worker-session.json
  worker-validation.json
  subagent-fragment.json
  coverage-fragment.json
  layer-status-fragment.json
  screenshots/
  inventory/
  behavior/
  skipped-actions.json
  summary.md
```

All claims in the fragment must include evidence paths. Skipped actions must include label or selector, surrounding context when available, and reason. `worker-launch.json`, `worker-session.json`, and `worker-validation.json` are mandatory for `delegation_backend=codex_session`.

In archive mode, this output directory is not itself the global result. After validation, the main agent copies accepted output into `<main-artifact-dir>/subagents/<task-id>/` and rewrites or records evidence paths consistently in the global coverage/layer/alignment files.

## Retry Rule

The main agent must not take over failed local collection work.

If a worker exits abnormally, times out, writes no artifact, returns unparsable JSON, or fails acceptance checks:

1. Record the failure in `flow-status.json`.
2. Preserve the failed artifact directory.
3. Refine the task packet with the failure reason and narrower acceptance guidance.
4. Spawn a fresh worker for the retry when a worker backend is available and authorized. For `codex_session`, run a new `codex exec` session through `codex-session-worker-delegation`.
5. Do not reuse the same worker context for retry. Explicit session resume is only for same-task continuation before adjudication, not normal retry.
6. After `max_attempts` is reached, mark the task as `blocked` or `unverified_gap`.

Normal completion is not enough. A task still requires retry if it only captured default state, missed required dropdown expansion, missed icon/hover/drill-down probing, lacks a latent interaction capability map for chart/viewer/visual tasks, substitutes display-mode toggles for drill/tooltip classification, lacks evidence paths, omits skipped-action reasons, or makes unsupported claims.

The main agent may perform lightweight validation of artifacts but should not open the browser to locally complete the failed page/component task.

## Parallelism

Parallelism is useful but secondary to correct delegation. Use waves:

1. Serial skeleton discovery by the main agent.
2. Page-domain worker wave for every stable subpage/page domain.
3. Main-agent fragment review to identify accepted pages, blocked pages, and complex component tasks that need independent collection.
4. Component-domain worker wave for complex regions under accepted or sufficiently stable page domains.
5. Source/target evidence worker wave for demo/runtime alignment.
6. Main-agent merge and review.

Run tasks in parallel when inputs are stable, outputs are disjoint, and actions are safe. Queue tasks instead when dependencies are unresolved.

## Merge Rules

The main agent is the only owner of global files:

- `coverage-matrix.json`;
- `layer-status.json`;
- `flow-status.json`;
- `alignment/findings.json`;
- final `summary.md`.

When merging fragments, check:

- every accepted claim has evidence paths;
- strict workers used isolated workspace/output/temp/browser/storage paths;
- evidence labels separate browser/network/bundle/inferred/gap;
- completed layer does not exceed evidence depth;
- skipped actions have reasons;
- no stale artifact is mixed without labels;
- subagent outputs do not contradict each other without a recorded resolution.

If a fragment is incomplete, retry with a fresh worker session rather than merging it as complete.

For `archive.mode=main_agent_verified_archive`, merge in two phases:

1. Validate worker output in its isolated `output/` directory.
2. Copy accepted output into `<main-artifact-dir>/subagents/<task-id>/`, then update global artifacts from the archived copy. Workers must never copy directly into the main artifact directory.

## Final Report

For flow work, report:

- requested and completed depth;
- delegation backend and worker skill;
- accepted worker tasks;
- retried and blocked worker tasks;
- confirmed browser evidence;
- skipped actions;
- unverified gaps;
- alignment findings when requested;
- validator result and important warnings.
