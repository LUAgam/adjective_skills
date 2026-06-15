---
name: libmat-deep-page-collector
description: Deep real-browser collection workflow for LibMat / Suzhou Materials Gallery pages. Use when Codex must inspect dev.lib-mat.ac.cn or related LibMat pages through Playwright, log in through Casdoor with user-provided credentials, reuse storage state, collect browser-accessible page/UI/network/frame evidence, perform safe read-only interactions, compare collected evidence with prior artifacts or runtime UI outputs, and apply LibMat-specific material database, energetic database, energetic-compute form, task, result-page, and component-alignment rules. For deep collection, keep the main agent as scheduler/merge owner, assign every stable subpage/page domain to a page-domain worker, assign complex regions inside a subpage to component-domain workers, use codex-session-worker-delegation as the default subagent-backed worker backend, and record fallback when worker delegation is unavailable or blocked.
---

# LibMat Deep Page Collector

## Quick Start

Use this skill when a LibMat / Suzhou Materials Gallery page must be inspected through a real browser and the result needs evidence-backed UI, interaction, content, or alignment claims.

Default execution skeleton:

1. Declare scope, permissions, requested depth, output directory, unsafe actions, orchestration mode, and delegation backend (`L0`).
2. Capture the rendered default page with Firefox and baseline artifacts (`L1`).
3. Discover the flow skeleton, stable subpages/page domains, transitions, high-risk actions, and complex component regions before deep capture (`L2`).
4. Write task packets and delegate every stable subpage/page domain to a page-domain worker when worker delegation is available and authorized.
5. For each subpage, delegate complex regions such as charts, iframes, viewers, dialogs, drawers, complex forms, dependent filters, state-differentiated filter controls, result panels, or dense tables to component-domain workers.
6. Use `codex-session-worker-delegation` as the default worker backend for `subagent_backed` deep collection. Let workers collect control inventory, safe behavior, content samples, and comparison evidence at the requested layers (`L3-L6`) inside their assigned fragment directories.
7. The main agent validates fragments, retries or records blocked tasks, merges coverage/layer/flow/alignment files, and runs structural validation when artifacts are present.
8. Report confirmed evidence, inferred findings, gaps, skipped unsafe actions, worker coverage, fallback reasons, and artifact paths separately.

Default collection posture:

- Browser evidence is primary; network, bundle, source-map, and prior notes are supporting evidence only.
- Low-cost and medium-cost safe interactions should be exercised.
- High-cost or repeated interactions should be classified at runtime and handled with representative or lower-cost evidence rather than silent omission.
- Every stable subpage/page domain is a page-domain worker task when worker delegation is available and authorized.
- Complex regions inside a subpage are component-domain worker tasks when they affect `L3-L6` claims or need independent screenshots, DOM/network evidence, before/after interaction state, or data correspondence.
- Codex-session workers are isolated sessions. They do not inherit references or reasoning loaded by the main agent. Every delegated task packet must carry the task-local rule context needed for that worker: required reference paths, component type, evidence gates, downstream targets, claim caps, and explicit gap rules.
- Default deep-collection delegation is `orchestration_mode=subagent_backed`, `delegation_backend=codex_session`, `worker_skill=codex-session-worker-delegation`, and `worker_type=codex_cli_session`.
- When the user requests full isolation, use `isolation.mode=strict`: every worker gets a fresh Codex session, independent workspace, independent output directory, independent temp/cache/download/browser-profile directories, and a private copy of any storage state. Use `strict_plus` only when `CODEX_HOME` must also be isolated.
- In strict isolation, worker output is never written directly into the main artifact package. The main agent validates worker fragments first, then archives accepted output into the main artifact directory and performs all global merges.
- Default Codex-session worker timeout is one hour (`worker_timeout_seconds=3600`) unless the user explicitly requests a different bound.
- Check long-running worker progress only through read-only monitoring such as `monitor_codex_worker.py`, `tail worker.err`, output-directory file timestamps, and `worker-launch.json`. Do not send stdin, resume, kill, or restart a worker just to check progress.
- The main agent owns skeleton discovery, credentials, high-risk authorization, global merges, retry decisions, and final adjudication.
- When Codex-session worker delegation is unavailable or blocked, prefer an explicitly available built-in subagent backend. If no worker backend is available or authorized, keep the same task-packet structure and record `sequential_fallback`.
- Do not collect exhaustive business data unless the user explicitly asks for data verification.

## Navigation

| Need | Start Here |
|---|---|
| Scope, evidence depth, and claim boundaries | `1. Core Contract`, `2. Layered Operating Model` |
| Which references, schemas, scripts, and policies exist | `3. Reference Loading`, `4. Machine-Readable Assets` |
| What counts as browser evidence and how to package artifacts | `5. Evidence Model` |
| Browser choice, login, and baseline script use | `6. Browser Strategy` |
| End-to-end collection sequence | `7. Collection Workflow` |
| When to use workers, task packets, Codex-session delegation, or sequential fallback | `7.1A Orchestration Gate`, `9. Codex Flow Orchestration` |
| Main-agent vs worker reference split | `3. Reference Loading`, `references/codex-flow-orchestration.md`, `references/worker-component-gates.md` |
| Safe interactions, sampling, option inventory, and runtime cost rules | `8. Interaction And Sampling`, `references/evidence-interaction-and-reporting.md` |
| Multi-page or delegated collection | `9. Codex Flow Orchestration` |
| Runtime/demo/generated artifact comparison | `10. Comparison And Runtime Review`, `references/evidence-interaction-and-reporting.md` |
| LibMat-specific page cautions | `11. LibMat-Specific Notes`, `references/evidence-interaction-and-reporting.md` |
| Final review before responding | `12. Completion Checklist`, `13. Final Response` |

## 1. Core Contract

Use a real Playwright browser session as the evidence source. Do not mark a UI observation as verified from API calls, static frontend code, route guesses, or prior notes alone.

The valid scope is current account permissions, current browser session, current page/domain, visible frames, browser-accessible storage/network evidence, and safe read-only interaction states. Do not claim to collect the whole website, backend database, or inaccessible data.

Keep every report separated into:

- confirmed browser evidence;
- inference from code/API/prior notes;
- missing evidence or business questions;
- comparison against prior collection or generated artifacts when relevant.

Every run must declare its requested and completed evidence depth. Use the layered model below to avoid mixing route/layout observations with control, behavior, data, or comparison claims.

## 2. Layered Operating Model

Use layers to control depth and to make evidence chains explicit. Do not treat lower-layer evidence as proof of higher-layer behavior.

| Layer | Name | Purpose | Claim level |
|---|---|---|---|
| `L0` | Scope | Define target, account/session, permissions, comparison target, allowed and forbidden actions. | No UI claim yet. |
| `L1` | Baseline Capture | Capture default rendered page evidence: URL/title, screenshots, text, HTML, frames, controls, network, storage, errors. | Route/layout verified. |
| `L2` | Page Inventory | Map page domains and regions: nav, filters, tables/cards, tabs, dialogs, charts, frames, empty/loading/error states. | Page structure verified. |
| `L3` | Control Inventory | Expand and record controls, options, values, disabled state, ranges, units, validation, and dependencies. | Control configuration verified. |
| `L4` | Behavior Semantics | Probe safe interactions and classify effective selectability, visual-only states, no-ops, and disabled states. | Interaction behavior verified. |
| `L5` | Data / Effective Content | Confirm real content samples, API-to-UI correspondence, detail pages, charts, result states, and mock or empty boundaries. | Data/content capability verified. |
| `L6` | Comparison Audit | Compare real evidence against prior capture, original system, generated artifact, demo, runtime, or implementation. | Alignment verified. |

Common depth presets:

- Quick page check: `L0-L1`.
- Page understanding: `L0-L2`.
- Option/control verification: `L0-L3`.
- Interaction semantics verification: `L0-L4`.
- Real business capability verification: `L0-L5`.
- Demo/runtime alignment audit: `L0-L6`.

For demo/runtime alignment, default to `requested_depth: L0-L6`. Each reported mismatch must identify the deepest evidence layer that supports it, for example `L3 control mismatch`, `L4 behavior mismatch`, `L5 data/mock mismatch`, or `L6 protocol mismatch`. If a lower layer is incomplete, mark the corresponding higher-layer conclusion as `unverified_gap`, not as an implementation defect.

Use `references/layered-collection-and-alignment.md` for the detailed layer checklist, coverage matrix, and L6 issue schema.

## 3. Reference Loading

Load reference files only when needed:

Reference selection rule:

- Start with this `SKILL.md`.
- Load exactly the referenced file that matches the current task.
- Prefer direct references listed below; avoid deep reference chasing unless blocked.

Available references:

- `references/playwright-deep-page-capture-full.md`: full capture method inventory. Read this when implementing, auditing, or debugging the deep capture script/layers.
- `references/libmat-browser-collector-original.md`: LibMat-specific historical workflow, Topic 1 energetic targets, field names, and page examples. Read this when a task asks for LibMat business inventory beyond the generic loop below.
- `references/layered-collection-and-alignment.md`: L0-L6 layer gates, evidence checklists, report fields, and demo/runtime alignment issue schema. Read this when selecting collection depth, reporting incomplete layers, or doing generated artifact/demo/runtime comparison.
- `references/page-domain-registry.md`: starter registry for known LibMat page domains, expected layers, critical regions, safe interactions, and sample needs. Read this during L2-L5 planning for known routes.
- `references/codex-flow-orchestration.md`: main-agent/subagent orchestration rules for complex multi-page flows, task packets, strict worker isolation, fragment contracts, retry rules, parallel waves, archive mode, and merge ownership. Read this when the orchestration gate selects `subagent_backed` or `sequential_fallback`, when the user describes a flow, requests deep multi-page collection, asks for subagent-backed collection, asks for full isolation, or needs demo/runtime alignment over a journey.
- `references/evidence-interaction-and-reporting.md`: detailed evidence labels, minimum evidence packets, artifact package shape, interaction semantics, repeated-control handling, sampling, runtime cost rules, comparison reporting, LibMat cautions, and full completion checklist. Read this before doing `L3-L6` collection, complex-region collection, or final reporting.
- `references/worker-component-gates.md`: worker-facing component gate pack. Do not load it by default in the main agent unless designing, auditing, or retrying component-domain tasks. Include it in `inputs.required_references` for page-domain workers that must discover complex regions and for every component-domain worker.

The main skill is the execution guide. The references preserve exhaustive detail and should not be duplicated here.

Role-scoped loading rule:

- Main agent default pack: this `SKILL.md`, `references/codex-flow-orchestration.md`, and only the page/domain references needed for skeleton discovery, task packets, merge, and final adjudication.
- Worker default pack: `references/worker-component-gates.md` plus the minimal domain references needed for the assigned page/component. The worker packet must summarize task-local gates in `worker_context` so the worker does not need main-agent reasoning.
- Main agent should not load every worker detail preemptively. It should load worker gate details only when creating new component task templates, reviewing incomplete fragments, or refining a retry packet.

Delegated worker reference rule:

- The main agent may load references selectively, but a Codex-session worker cannot rely on main-agent context. For every delegated task, include `inputs.required_references` listing the exact reference files the worker must read before collecting.
- Include a short `worker_context.rule_summary` in the task packet for the fragile rules that determine acceptance. Do not rely on "use the skill" as an implicit instruction.
- If a task packet has `component_type`, the packet must include the matching component evidence gate and downstream targets. A worker that does not read or receive those rules cannot claim the corresponding L4/L5 completion.
- If a page-domain worker discovers a complex region that was not in its task packet, it must record the region as `needs_component_task` and cap related claims at the deepest layer it actually collected. The main agent must then create a component-domain task or keep the gap explicit.

## 4. Machine-Readable Assets

Use bundled assets to make the L0-L6 contract repeatable:

Asset groups:

- Schemas define required artifact shapes.
- Policies define action safety boundaries.
- Scripts provide reusable baseline collection and validation primitives.

Available assets:

- `schemas/run-contract.schema.json`: shape for `run-contract.json` (`L0` scope, requested depth, action boundaries, orchestration backend, output policy).
- `schemas/layer-status.schema.json`: shape for `layer-status.json` (global and per-domain completed depth, blocked layers, unsupported claims).
- `schemas/coverage-matrix.schema.json`: shape for `coverage-matrix.json` (page-domain/state coverage with evidence paths).
- `schemas/alignment-finding.schema.json`: shape for each `L6` visual/interaction/data/protocol finding.
- `schemas/user-flow.schema.json`: shape for `user-flow.json`, the main agent's structured plan derived from a natural-language user journey.
- `schemas/flow-status.schema.json`: shape for `flow-status.json`, including step status, transitions, subagent attempts, retries, and blockers.
- `schemas/subagent-task.schema.json`: shape for each delegated page-domain or component-domain task packet.
- `schemas/subagent-fragment.schema.json`: shape for subagent evidence fragments that the main agent validates and merges.
- `policies/interaction-safety.json`: shared safety policy for read-only, query-safe, validation-only, and forbidden actions.
- `scripts/libmat_deep_collect.py`: baseline browser collector. It completes `L1` evidence capture and writes baseline `run-contract.json`, `layer-status.json`, `coverage-matrix.json`, and `page-snapshot.json`; it does not complete `L2-L6` by itself.
- `scripts/validate_artifact.py`: mechanical artifact checker for JSON parseability, required files, layer declarations, and alignment finding evidence paths.

Default worker backend:

- `.codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py`: launch one bounded task packet in a fresh Codex CLI session and validate worker fragment outputs.
- `.codex/skills/codex-session-worker-delegation/scripts/resume_codex_worker.py`: explicitly resume a worker session by session id when the same task needs a continuation.
- `.codex/skills/codex-session-worker-delegation/scripts/validate_worker_output.py`: validate worker fragment files before the main agent merges them.

When doing `demo_runtime_alignment`, prefer writing or asking collectors to write:

```text
run-contract.json
layer-status.json
coverage-matrix.json
alignment/findings.json
```

Then run:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/validate_artifact.py \
  /tmp/libmat-deep-collect \
  --mode demo_runtime_alignment \
  --write-report /tmp/libmat-deep-collect/validation-report.json
```

The validator is a quality gate, not a replacement for evidence review. Passing validation means the artifact package is structurally reviewable; it does not prove every browser or business claim is correct.

## 5. Evidence Model

Browser evidence remains primary. Keep reports separated into `confirmed_browser`, `confirmed_network`, `confirmed_bundle`, `inferred`, and `unverified_gap`, and never promote API/code-only evidence into browser-confirmed UI behavior.

For every page domain, subpage, complex region, and meaningful state, collect concrete evidence paths for screenshots, DOM/control/frame/network/storage data, limitations, skipped actions, and supported claims. Put limitations in both machine-readable artifacts and summaries.

For detailed evidence labels, minimum evidence packets, artifact package shape, effective interaction semantics, repeated visual-control handling, and completion evidence checks, use `references/evidence-interaction-and-reporting.md`.

## 6. Browser Strategy

Use Playwright Firefox first for LibMat tasks.

```bash
python3 -m playwright install firefox
```

Use Casdoor login only with credentials supplied by the user in the current conversation. Save and reuse browser storage state after login.

Try Chromium only after Firefox is blocked for the current evidence target. For blank structure viewers or canvas/WebGL regions, retry with headed Chromium under Xvfb:

```bash
xvfb-run -a python3 .codex/skills/libmat-deep-page-collector/scripts/libmat_deep_collect.py \
  --browser chromium \
  --headed \
  --chromium-single-process \
  --state /tmp/libmat-auth-firefox.json \
  --url https://dev.lib-mat.ac.cn/energetic/detail/34487 \
  --out /tmp/libmat-deep-collect-headed-chromium
```

Do not mark a structure graph as visually verified until screenshot evidence shows the rendered atoms/bonds/model. If only metadata, file content, DOM, or API data is available, record that limitation explicitly.

Use the reusable script as the default capture base:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/libmat_deep_collect.py \
  --url https://dev.lib-mat.ac.cn/energetic \
  --smoke-url https://sqlshift.cn/ \
  --out /tmp/libmat-deep-collect
```

The script is a baseline collector, not a full alignment auditor. It produces `L1` browser evidence plus baseline machine-readable files:

- `run-contract.json`
- `layer-status.json`
- `coverage-matrix.json`
- `page-snapshot.json`

If `--requested-depth` is higher than `L0-L1`, the script records `L2-L6` as blocked follow-up layers. Use Codex-directed targeted collection, subagent-backed local collection tasks, or additional helper scripts when a needed page inventory, control inventory, behavior, content, or comparison state is not safely auto-discovered.

## 7. Collection Workflow

Use this section as the execution order. Use section `8` to decide how deeply to exercise each control once a page region is known.

### 7.1 Operating Loop

1. Declare `requested_depth`, comparison target, allowed/forbidden actions, `orchestration_mode`, and `delegation_backend` (`L0`). Prefer writing `run-contract.json` for any multi-page or `L6` run.
2. Discover page domains before deep capture. Use navigation, known URLs, docs, route hints, old reports, screenshots, user-provided links, and `references/page-domain-registry.md`. Classify targets as list/search, detail, chart/analysis, form/workbench, task/status, result/report, assistant/knowledge, settings/admin, or direct-only route (`L2` planning).
3. Start from a clean evidence baseline for re-collection. Use a new output directory or intentionally recreate the old temporary output. Do not mix stale screenshots, old JSON, and new observations without labels.
4. Open the target with Firefox, authenticate if redirected, wait for `domcontentloaded`, best-effort `networkidle`, and a short hydration delay (`L1`).
5. Auto-scroll the page and internal scroll containers. Capture the default state before judging relevance (`L1`).
6. Inventory the whole state: navigation, account area, filters, selectors, forms, tables/cards, pagination, dialogs, footer, visible operations, empty/error/loading states (`L2`).
7. Classify collection cost at runtime before exercising controls. Use render type, operation type, repeat count, observability, side-effect risk, data dependency, and component reuse to decide whether to fully exercise the control or use representative / lower-cost evidence. See `8.4 Runtime Cost-Aware Collection`.
8. Exercise safe states: tabs, dropdowns, menus, expand/collapse controls, read-only dialogs, pagination preview, row/detail navigation, chart hover/filter/drill-down when it does not mutate server state (`L3-L4`).
9. For each meaningful state, collect a minimum evidence packet and label the layer that state supports.
10. Sample effective content across regions, databases, tabs, option combinations, and status variants when full enumeration is too large (`L5`).
11. Compare the collected evidence against the stated target only after the lower layers needed for that claim are satisfied. Record exact matches, missing behavior, wrong values/options, partial implementation, and unverified gaps (`L6`).
12. Run a mechanical artifact check before reporting: JSON parseability, screenshot existence, non-empty key text/control captures, limitations present, layer completion declared, and no orphan browser/process sessions. Use `scripts/validate_artifact.py` when artifacts are available.

### 7.1A Orchestration Gate

At `L0`, before deep browser collection, decide one `orchestration_mode` and one `delegation_backend`, then record them in `run-contract.json` and `flow-status.json` when those artifacts are used:

- `main_agent_only`
- `subagent_backed`
- `sequential_fallback`

Delegation backend values:

- `codex_session`: default for `subagent_backed`. Use `.codex/skills/codex-session-worker-delegation` to launch bounded worker sessions from task packets.
- `builtin_subagent`: use only when platform subagents are explicitly available and preferred for the run.
- `none`: use with `main_agent_only` or `sequential_fallback`.

For `codex_session`, set `worker_timeout_seconds=3600` by default. While the worker runs, check progress with:

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/monitor_codex_worker.py \
  --out <worker-output-dir> \
  --tail-lines 120
```

This monitor is read-only. Progress checks must not write to worker stdin, call `resume_codex_worker.py`, kill the process, or start a duplicate worker for the same task.

Use `subagent_backed` by default when all conditions hold:

- a worker backend is available and authorized; default to `codex_session` through `codex-session-worker-delegation`;
- the main agent has completed enough skeleton discovery to identify stable subpages/page domains or complex regions;
- each target can write to a disjoint output directory;
- interactions are read-only, query-safe, or validation-only;
- credentials, high-risk authorization, global merges, retry decisions, and final adjudication remain with the main agent.

In `subagent_backed` mode, every stable subpage/page domain becomes a page-domain worker task. A subpage/page domain is stable when it has a known URL/route or seed state, a distinct business purpose, and can produce its own coverage rows without depending on an unresolved transition.

Within each subpage, assign complex regions to component-domain workers when the region affects `L3-L6` claims or needs independent screenshots, DOM/control/network evidence, before/after interaction state, or API-to-UI/data correspondence. Examples include charts, canvas/WebGL/SVG drill-downs, iframe editors, viewers, dialogs, drawers, complex forms, dependent filters, state-differentiated filter controls, dense tables, result panels, and task/detail status regions.

Before launching any Codex-session worker, run a worker context handoff check:

- `inputs.required_references` names the directly relevant reference files, at minimum `references/codex-flow-orchestration.md` for delegated work and `references/evidence-interaction-and-reporting.md` for L3-L6 or component work.
- `worker_context.component_gates` names the evidence gate for every component type in scope.
- `worker_context.downstream_targets` names the observable state that proves business effect, such as selected chips, URL/query, request payload fields, result count, table rows, chart data, detail route, task status, or no-data state.
- `worker_context.claim_caps` states when the worker must cap a claim at L2, L3, or L4 instead of claiming L5.
- `acceptance.criteria` includes the component-specific criteria, not only generic JSON/files-present checks.
- `worker_instructions` explicitly says to read `inputs.required_references` before browser collection and to write explicit gaps for any uncollected gate.

If any item in this handoff check is missing, do not launch the task as a deep L5 worker. Refine the task packet first, or downgrade the task to a lower-layer inventory with an explicit gap.

Use `main_agent_only` when the task is a quick `L0-L2` page check, the target has no stable subpage yet, transitions are still unknown, the next step is blocked on credential or high-risk decisions, or worker overhead would exceed the evidence value for a trivial static region.

Use `sequential_fallback` only when no worker backend is available or authorized. In fallback mode, still write the same task packets when practical, write or update `flow-status.json`, mark `orchestration_mode=sequential_fallback`, `delegation_backend=none`, and state the deviation in the final report.

If the runtime policy only allows worker delegation after explicit user authorization, treat wording such as "use subagents", "delegate", "parallel collection", "Codex session workers", or "subagent-backed collection" as authorization. If authorization is absent, do not silently omit the orchestration decision; use `sequential_fallback` and record the reason.

### 7.2 Deep Collection Closure Rules

Do not stop at "the page opened" or "the control exists". A collection is complete only when the page domain, its meaningful states, and its data/control dependencies have evidence.

For each page domain build a small coverage matrix:

- page route and purpose;
- requested and completed layer;
- primary user flows and safe stopping points;
- regions/components that determine behavior;
- control dimensions that can change content, such as database, tab, mode, upstream selector, status, chart legend, viewport, or permission state;
- evidence source for each claim: browser screenshot/DOM, network response, bundle/static code, prior notes, or inference.

For every important control family, capture the closed state, expanded state, selected state, reset state, and at least one dependent-change state when dependencies exist. This applies to select, cascader, autocomplete, radio group, checkbox group, segmented control, slider, table pagination, tabs, drawers, popovers, dialogs, chart controls, embedded frame tools, and state-differentiated repeated controls.

For any `state_differentiated_filter_control` such as option grids, tag groups, element grids, color swatches, selectable cards, legends, or repeated filter chips, do not mark L4/L5 complete from style, color, hover state, cursor, DOM clickability, or source payload alone. The task packet must require per-item inventory, visual-state grouping, at least one safe behavior probe per meaningful state group, downstream request or state evidence when the control affects filtering, and result/content evidence for L5. If the downstream request payload or result/content change is missing, the control can reach L4 at most and the L5 claim must remain `unverified_gap`.

Apply the same component-gate pattern generically:

- `state_differentiated_filter_control`: visual groups plus behavior probes by group, effective filter state/request, and downstream result/content closure.
- `dependent_filter_control`: upstream option inventory, downstream option/value reset, before/after request or query evidence, and downstream content closure.
- `chart_or_visual_analysis`: chart container, controls/legends, data availability, interaction capability map, representative hover/click/drill probes or classified no-op/gap, canvas/SVG screenshot plus source or payload correspondence when available.
- `dense_table_or_result_list`: columns/fields, row samples, pagination/sort/filter controls, row/detail transitions, empty/loading/error states, and result-count or payload evidence.
- `dialog_drawer_popover`: trigger, open state, controls/options/content, close behavior, and skipped submit/save/delete actions.
- `iframe_viewer_editor`: frame URL/title, frame DOM/control inventory, screenshot/canvas/SVG evidence, safe viewer controls, cross-origin limitations, and read-only data export/API evidence when available.
- `form_or_workbench`: fields, defaults, validation-only probes, selector options, submit disabled/enabled state, and explicit skip for create/save/submit unless authorized.
- `task_status_or_result_panel`: statuses, filters, operations, read-only detail/result transitions, progress/error/empty states, and skipped rerun/delete/download actions.

For each of these component types, missing component-specific evidence caps the affected claim at the deepest captured layer and must be reflected in coverage rows, layer status, and the worker summary.

When a UI claim depends on options or value ranges, record the actual options and machine values, not only the placeholder. If full enumeration is too large, capture the visible list, representative samples, source of the full list if available, and mark the uncollected remainder explicitly.

When a page changes by upstream choice, verify the dependency instead of assuming shared behavior. Examples of upstream dimensions include database type, material category, task type, algorithm/model, search mode, formula/ID/element selector mode, crystal/point/space group hierarchy, data source, permission, and result status.

### 7.3 Page Domain Deep-Dive Template

Use this template for each discovered page or major component. Keep it generic and fill only what the page actually exposes.

- `identity`: route, title, domain type, account/permission assumptions, viewport.
- `layer_status`: requested depth, completed depth, blocked layers, and unsupported claim types.
- `default_state`: screenshots, main text, key regions, empty/loading/error state if present.
- `data_sources`: observed APIs, local/session storage, frames, source maps or bundles when needed.
- `controls`: control type, label, placeholder, current value, all captured options, disabled/read-only state, validation text, units, min/max, and reset behavior.
- `dependencies`: upstream choice, affected downstream controls/content, before/after evidence.
- `content`: table/card columns, rows, detail links, charts, files, viewers, assistant panels, and result summaries.
- `interactions`: safe clicks/hovers/expansions/drill-downs, with screenshots and JSON per state.
- `unsafe_skipped`: labels/selectors/context and reason.
- `comparison`: prior capture, original system, generated artifact/demo, or implementation difference.
- `gaps`: what could not be confirmed, why, and what targeted re-collection would close it.

## 8. Interaction And Sampling

Default to read-only. Classify every action as `read_only_safe`, `query_safe`, `validation_only`, or `high_risk` before probing, and skip high-risk actions unless explicitly authorized.

Apply sampling in this order:

1. Identify the page-domain or component-domain owner for the state.
2. Classify action safety and runtime cost.
3. Exercise low-cost and medium-cost safe controls.
4. Use representative or lower-cost evidence for high-cost repeated/canvas/WebGL/SVG/virtualized interactions.
5. Record unprobed or unsafe states as explicit gaps, not absence.

For the detailed option inventory, repeated visual-control, dependency, chart, form, content-sampling, runtime-cost, and evidence-grade rules, use `references/evidence-interaction-and-reporting.md`.

For delegated component workers, include `references/worker-component-gates.md` in `inputs.required_references`. In particular, chart/canvas/SVG/WebGL and other coordinate-based or hotspot components at L5 require a latent interaction capability map and representative hover/click/drill classification. A worker must not silently skip chart point, bar, bin, row, card, marker, or viewer hot-spot behavior just because exhaustive probing is high cost; it must either perform the smallest safe representative probe or record a specific `unverified_gap` / `no_drilldown_observed` / `tooltip_only` / `drilldown_affordance_present_but_unverified` classification with evidence. A no-drilldown claim requires a valid data-target, row/card target, control, or hotspot probe; container-center, axis, blank-area, tooltip-overlay, or unknown-target clicks only prove that the specific coordinate did not trigger a downstream state.

## 9. Codex Flow Orchestration

Use this section when collecting a whole product area or when the user asks for deep collection with comparison.

For complex user journeys, the main agent is the scheduler, skeleton discoverer, merge owner, retry owner, and risk adjudicator. Workers are mandatory local collection units for stable page domains and complex component domains when available and authorized. The default worker backend is `codex-session-worker-delegation` (`delegation_backend=codex_session`). Scripts are stable primitives, not global orchestrators.

Workflow:

1. Convert the user's natural-language journey into `user-flow.json` when the task spans multiple pages or deep page states.
2. Serially discover the flow skeleton: page graph, stable URLs, transitions, account/storage assumptions, high-risk actions, and page domains.
3. Run or verify L1 baseline capture for stable page entries with `scripts/libmat_deep_collect.py`.
4. Create one page-domain task packet for every stable subpage/page domain.
5. Inspect each subpage baseline enough to identify complex regions, then create component-domain task packets for complex regions that affect requested claims. Do not let a page-domain worker's broad page capture stand in for a component-domain gate.
6. Launch each delegated task through `.codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py` by default, with `delegation.timeout_seconds=3600` unless the task explicitly overrides it.
7. Require each worker to write only its assigned fragment directory and never global files.
8. Validate every fragment against acceptance criteria before merging.
9. Merge accepted fragments into global coverage, layer status, flow status, and findings.
10. Run `scripts/validate_artifact.py` and report important warnings or errors.

Use `references/codex-flow-orchestration.md` for the task packet template, fragment contract, retry rules, and merge rules.

Delegation rules:

- Delegate every stable subpage/page-domain collection whenever stable inputs, independent output directories, and safe action bounds exist.
- Delegate complex component-domain collection under a subpage whenever the region affects `L3-L6` claims or needs independent evidence, behavior probes, or data correspondence.
- Do not delegate unresolved transition discovery, credentials, high-risk authorization, global merges, or final adjudication.
- If `codex-session-worker-delegation` is unavailable but a built-in subagent backend is explicitly available, record `delegation_backend=builtin_subagent` and use the same task/fragment contract.
- If no worker backend is available or authorized, still write task packets and execute the same plan sequentially under Codex direction with `orchestration_mode=sequential_fallback` and `delegation_backend=none`.
- While a Codex-session worker is running, inspect progress only with read-only monitoring (`monitor_codex_worker.py`, `tail worker.err`, output file timestamps, and `worker-launch.json`). Do not use stdin writes, explicit resume, process termination, or duplicate worker launch as a progress check.
- If a delegated task exits abnormally or returns incomplete artifacts, the main agent must not take over the local collection work. Record the failure, refine the task packet, and retry with a fresh Codex worker session when `delegation_backend=codex_session`. After `max_attempts` is reached, mark the task as `blocked` or `unverified_gap`.
- Accepted worker outputs must be fragments: `subagent-fragment.json`, coverage fragment, layer-status fragment, evidence paths, skipped-action reasons, and summary.
- If the orchestration gate selected `subagent_backed`, missing `user-flow.json`, `flow-status.json`, task packets, or accepted `subagent-fragment.json` files is an orchestration gap. Do not call the run strictly subagent-backed or fully orchestration-compliant until the gap is closed.

In the merge review, audit each fragment against the coverage matrix. Look specifically for default-only captures, dropdowns not expanded, options without values, upstream dimensions not switched, screenshots without JSON, JSON without screenshots, bundle-only claims reported as UI facts, stale artifacts mixed with fresh evidence, missing `run-contract.json` / `layer-status.json` on multi-page or `L6` work, and claims without evidence paths.

## 10. Comparison And Runtime Review

For demo/runtime/generated-artifact comparison, default to `requested_depth: L0-L6` unless the user scopes narrower. Compare only at evidence layers that were actually collected; lower-layer gaps must remain `unverified_gap`, not confirmed defects.

Compare at visual, interaction, data, and protocol levels, and store machine-readable findings in `alignment/findings.json` following `schemas/alignment-finding.schema.json`. Use `references/evidence-interaction-and-reporting.md` for full comparison fields, mock disclosure rules, and repair-priority guidance.

## 11. LibMat-Specific Notes

Target origin is usually `https://dev.lib-mat.ac.cn/`. Use `references/page-domain-registry.md` for known page domains, `references/libmat-browser-collector-original.md` for Topic 1 historical field targets, and `references/evidence-interaction-and-reporting.md` for LibMat-specific cautions around Topic 2 database differences and iframe editors.

## 12. Completion Checklist

Before final response, confirm depth, artifacts, orchestration mode, delegation backend, task packets, accepted/blocked worker fragments, evidence paths, skipped unsafe actions, validation output, and remaining gaps. Use `references/evidence-interaction-and-reporting.md` for the full checklist.

## 13. Final Response

Summarize what was collected, requested/completed depth, what was compared, where artifacts live, which issues were found, what remains unverified, and what should be fixed next. Keep evidence paths concrete so another agent can continue from the run without repeating discovery.
