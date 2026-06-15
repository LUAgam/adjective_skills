---
name: evidence-interaction-and-reporting
description: Detailed evidence model, interaction sampling, comparison review, LibMat-specific cautions, and final checklist for LibMat Deep Page Collector.
---

# Evidence, Interaction, And Reporting Detail

Use this reference for the detailed rules that sit below the main `SKILL.md` architecture. The main skill stays as the compact entry point; this file preserves the detailed evidence, interaction, comparison, and completion rules.

## 1. Evidence Model

### 1.1 Evidence Triangulation

Browser evidence is primary. Network responses, local storage, static bundles, source maps, and prior notes are supporting evidence.

Use this labeling:

- `confirmed_browser`: visible or browser-accessible state captured by screenshot/DOM/control JSON/frame/network.
- `confirmed_network`: response payload captured during the browser session, but not necessarily visible.
- `confirmed_bundle`: frontend code or sourcemap evidence, but not verified in the rendered UI.
- `inferred`: reasonable conclusion from multiple indirect sources.
- `unverified_gap`: needed evidence was not captured or could not be safely captured.

Do not promote `confirmed_bundle`, `confirmed_network`, or `inferred` findings to browser-confirmed UI behavior. If a dropdown option, disabled state, chart drill-down, submit side effect, or iframe content is only found in code/API, say that directly.

For ambiguous visual states such as greyed items, hidden options, unavailable buttons, loading skeletons, inactive chart points, dimmed cards, muted chips, or highlighted choices, collect at least two of: screenshot, DOM class/attribute, computed style, accessibility disabled state, safe click/hover result, network side effect. If safe interaction cannot be completed, mark the clickability or disabled semantics as unverified.

### 1.2 Minimum Evidence Packet

For every target page and meaningful state, collect:

- URL, title, viewport, timestamp, and state label;
- viewport and full-page screenshots;
- screenshots for key regions such as nav, main content, forms, tables, dialogs, tabs, charts, iframe editors, canvas, and SVG;
- visible `innerText`, `textContent`, and page HTML where safe;
- all frames with URL, title, text, HTML, controls, links, tables, images, SVG/canvas summaries, and shadow DOM where accessible;
- controls with tag/type/name/id/class/text/value/placeholder/checked/selected/disabled/readonly/title/aria/bounding box;
- links, images, tables, SVG, canvas metadata and `toDataURL` where available;
- console logs, page errors, failed requests, and response summaries for JSON/text/XML/HTML where safe;
- current-origin localStorage/sessionStorage and storage state;
- accessibility snapshot when supported;
- explicit limitations for skipped states, unsafe actions, inaccessible frames, binary data, cross-origin restrictions, or unavailable canvas semantics.

### 1.3 Artifact Package

Prefer this output shape for each run:

- `run-contract.json`: mode, requested depth, target scope, comparison target, safe/forbidden actions, output policy.
- `layer-status.json`: requested/completed depth, blocked layers, unsupported claims, per-page-domain claim support.
- `coverage-matrix.json`: page-domain/state rows with requested/completed layer, evidence paths, gaps, and supported claims.
- `manifest.json`: target URLs, browser, auth/storage state path, files, interaction states, limitations, and errors.
- `summary.md`: concise evidence summary, confirmed findings, comparison findings, gaps, and unsafe skipped actions.
- `page-snapshot.json`: default-state text, DOM/control/frame/network/storage summaries.
- `state-groups/*.json`: repeated visual-control inventories, visual-state groups, representative probes, behavior classifications, and unprobed gaps when such controls affect claims.
- `interactions/*.json`: state-specific captures.
- `screenshots/*`: viewport, full-page, region, iframe, chart, and viewer screenshots.
- `network/*`: response summaries, failed requests, HAR or WebSocket notes when available.
- `frames/*`: frame-level HTML/text/control captures when large.
- `storage/*`: storage state and current-origin storage summaries.
- `alignment/findings.json`: `L6` findings grouped or listed with visual/interaction/data/protocol categories and evidence paths.
- `validation-report.json`: optional output from `scripts/validate_artifact.py`.

Do not bury limitations only in logs. Put them in both `manifest.json` and `summary.md`.

### 1.4 Effective Interaction Semantics

Do not equate visual affordance, DOM clickability, or cursor style with business availability.

When UI elements have different visual states such as highlighted, greyed, dimmed, outlined, inactive, recommended, unavailable, or category-colored, verify what each state means at the effective-behavior level:

- visual state: screenshot, computed style, class, inline style, hover style, and selected style;
- structural state: `disabled`, `aria-disabled`, readonly, tabindex, role, class names, event target, pointer events, cursor, and accessibility state;
- selection state: before/after selected value, selected chips/tags, active class, form value, search bar text, URL/query params, and local state when accessible;
- result state: apply/search/refresh effect, row count, chart data, downstream control changes, validation text, no-op behavior, and network request differences;
- reset state: whether the element or downstream state clears after reset, route reload, or upstream change.

Classify each state with abstract behavior semantics:

- `effective_selectable`: user action changes selected state or query/form value and the action can affect results.
- `info_only_interactive`: user action opens read-only information, hover content, preview, focus, or tooltip state without becoming a business input value.
- `visual_only_noop`: looks interactive but no selected/query/form/content/network state changes after safe interaction.
- `style_disabled_but_dom_interactive`: appears disabled or muted, but the DOM still accepts interaction; business effect must be verified separately.
- `dom_or_accessibility_disabled`: disabled by DOM/accessibility/style and cannot be interacted with normally.
- `unverified_visual_state`: visual or DOM evidence exists, but safe before/after interaction was not captured.

If an inactive-looking item, such as a greyed or muted option, has `cursor:pointer` and no disabled attribute, still test a safe click/hover before saying it is selectable. If clicking does not alter selected state, query/form text, URL/local state, request payload, result count, or downstream content, report it as no-op / unavailable at the business level even if DOM click events can be dispatched.

Avoid these common false conclusions:

- **Unexpanded custom controls**: if a control has a label plus caret/arrow, hover style, popover-like CSS, or the user/browser screenshot suggests it opens, treat it as an unverified selector until a safe click captures either its expanded options or a browser-confirmed no-op. A generic selector miss such as `.el-select` not found is not evidence that no dropdown exists; custom components may render options outside the control root or only after click.
- **Style-only repeated controls**: color, background, highlight, `cursor:pointer`, or DOM clickability do not prove an item is business-effective. For any repeated visual control family, verify before/after selected tags, form state, local/query state, or downstream content, then inspect the relevant request payload or result change when applicable. If a backend/source/runtime payload provides a small effective option set, probe every item in that set instead of only one representative visual group; visual groups can hide mixed behavior.
- **Premature no-op probes**: if a probe says an active-looking item is a no-op but screenshot evidence, user observation, or a source payload suggests it should be selectable, do not finalize from the first attempt. Rerun with a longer hydration/after-click wait, click the screenshot-visible target or bounding box, capture after-click screenshot/control HTML, and compare selected state plus request payload before classifying it.

### 1.5 State-Differentiated Visual Controls

When a repeated control set exposes visible state differences, treat the state differences as collection targets. This applies generically to option grids, cards, chips, legends, swatches, tags, list items, thumbnails, chart marks, status blocks, and other repeated interactive-looking elements.

Do not write page-specific rules unless the user asks for that page only. Prefer the abstract protocol:

- identify the repeated control family and its candidate item set;
- group items by observable state signals such as class, attribute, computed style, opacity, disabled/accessibility state, selected marker, cursor, pointer events, position, and visible label;
- capture one inventory record per item and one summary per state group;
- for every meaningful state group, perform the smallest safe behavior probe that can distinguish visual state from business semantics;
- compare before/after selected values, form/query state, URL/local state, result count, visible content, validation text, downstream control state, and network payload when relevant;
- classify the state group with an evidence grade instead of inferring behavior from style.

Use these abstract classifications when reporting repeated visual controls:

- `effective_selectable`: the item changes selected/query/form state and can affect downstream content or requests.
- `info_only_interactive`: the item opens read-only information, hover content, preview, focus, or tooltip state without becoming a filter/input value.
- `visual_only_noop`: the item looks interactive but produces no meaningful selected/query/form/content/network change after a safe probe.
- `style_disabled_but_dom_interactive`: the item appears disabled or muted, but the DOM still accepts interaction; business effect must be stated separately.
- `dom_or_accessibility_disabled`: DOM, accessibility, or pointer-event evidence blocks normal interaction.
- `unverified_visual_state`: state grouping was observed, but a safe behavior probe was not captured.

If a source payload, runtime component state, or page data declares a small effective option set, use it to drive coverage of that set; still keep browser behavior as the primary evidence. If the declared set or repeated item count is large, sample by state group and mark the unprobed items as representative rather than exhaustive.

When a state-differentiated repeated control affects any L4 or L5 claim, include coverage rows for the control-family inventory, visual-state grouping, representative behavior probes, and downstream effect check. If grouping is observed but a safe behavior probe is skipped or inconclusive, the corresponding behavior/data claim must remain `unverified_visual_state` or `unverified_gap`.

### 1.6 State-Differentiated Filter Control Gate

Use `component_type: state_differentiated_filter_control` for any repeated visual control whose item states may affect filtering, search, result refresh, chart data, table rows, or downstream content. Examples include option grids, element grids, tag groups, selectable cards, legends, swatches, filter chips, and category tiles.

When this component type is in scope:

- `L2` requires the component region, downstream target region, and safe action boundary to be identified.
- `L3` requires per-item inventory and visual-state grouping, including label/value, class/attribute, computed style, cursor/pointer-events, disabled or accessibility state, selected marker, and screenshot evidence.
- `L4` requires at least one safe behavior probe per meaningful visual-state group, with before/after selected state, form/query state, URL/local state, no-op evidence, and retry evidence for surprising no-op results.
- `L5` requires downstream closure when the component is a filter: the selected value must appear in a request payload, query state, or equivalent effective filter state, and the downstream table/chart/count/content must show a captured change or an explicitly captured no-data state caused by that filter.

Do not accept `L5` for this component type from style-only, API-only, DOM-clickability-only, or click-selected-only evidence. If request payload or downstream content evidence is missing, mark the component `completed_layer: L4` or record `L5 unverified_gap`.

Task packets for this component type should include acceptance criteria such as:

- `state_control_inventory_complete`
- `visual_groups_captured`
- `behavior_probe_by_visual_group`
- `effective_filter_payload_verified`
- `downstream_result_verified_or_gap_recorded`

The same handoff rule applies to all component-domain workers, not only visually stateful filters: a Codex-session worker must receive or read the component-specific gate before it can claim L4/L5 for that component. Page-level screenshots, generic control counts, or a file-existence validator are not sufficient evidence for charts, viewers, dialogs, dense tables, dependent filters, forms, task/result panels, or repeated visual controls.

For page-domain workers, discovery of one of these complex regions creates an obligation: either the region is assigned to a component-domain worker, or the page-domain fragment must record `needs_component_task` / `unverified_gap` and cap the affected claim at the deepest captured layer. Do not let broad page-level L5 wording hide uncollected component gates.

## 2. Interaction And Sampling

Use this section to choose action safety, sampling depth, option inventory coverage, and cost-aware substitutes. Apply safety classification first, then runtime cost classification, then sampling.

### 2.1 Interaction Safety

Default to read-only. Classify interactions before clicking:

- `read_only_safe`: tabs, filters, dropdown display, expand/collapse, hover, scroll, read-only details.
- `query_safe`: search/filter/apply actions that only refresh local/list results.
- `validation_only`: form filling that is captured before submit and then reset or abandoned.
- `high_risk`: submit/save/create/delete/logout/pay/upload/download/confirm/destructive operations.

Skip high-risk actions unless the user explicitly instructs and the environment is safe. When skipped, record the visible label, selector, surrounding context, and reason.

Use `policies/interaction-safety.json` as the shared baseline. If Codex-directed Playwright steps, subagent tasks, or custom scripts deviate from the policy, record the explicit user authorization or the reason the action remained safe.

For compute/task workflows, capture form fields, dropdown options, validation behavior, task list/detail/result pages, and read-only status transitions. Do not create real tasks unless explicitly authorized.

### 2.2 Effective Content Sampling

Do not rely on the first row, first tab, or default database only.

Sample across:

- all visible database options or representative database groups;
- selector modes such as visual selector grids, text/formula search, ID/identifier search, and autocomplete when present;
- filter panels and value ranges per database;
- table/card rows from first, middle, last, and special-looking entries;
- charts before and after safe drill-down/hover/filter;
- empty, loading, error, permission-denied, and success states;
- mobile/desktop or narrow/wide viewports when layout matters.

When full enumeration is impossible, collect representative samples and mark the rest as unverified, not absent.

### 2.3 Option And Dependency Inventory

Use option inventory whenever a page has selection-driven behavior.

For dropdowns, cascaders, autocomplete, multiselects, and menus, capture:

- collapsed control label, placeholder, current value, selected display text, and machine value when accessible;
- expanded option list screenshot and structured options with label/value/disabled/group state;
- custom selector evidence when standard locators miss the popup: click the label/caret, capture a screenshot, inspect visible nodes near the control bounding box, and record the expanded control HTML plus option rectangles;
- keyboard/search behavior for autocomplete where relevant;
- virtualized list behavior, including total count evidence or source payload when the DOM only renders visible rows;
- dependency behavior after changing upstream options;
- reset behavior and whether downstream values are cleared.

For state-differentiated repeated visual controls, capture:

- the complete visible option set or a clearly marked sample;
- visual-state groups and their evidence signals, such as class, attribute, computed style, opacity, active/selected marker, disabled/accessibility state, cursor, pointer events, position, and visible label;
- one safe click/hover probe per meaningful visual-state group, plus all source-declared or runtime-declared effective items when that set is small enough to enumerate;
- whether the probed item appears in selected chips, search text, form value, URL/query params, local/session state, or component state;
- whether apply/search/refresh changes count, chart, table rows, validation text, downstream controls, and the relevant selected-value or filter fields in the query payload;
- retry evidence for surprising no-op results, including after-click screenshot/control HTML and enough wait time for hydrated controls or debounced search requests;
- whether no-op visual states still show pointer cursor or clickable DOM, to avoid confusing DOM clickability with business availability.

For `state_differentiated_filter_control` specifically, the worker task packet must name the expected downstream targets, such as search payload, result count, table rows, chart data, selected chips, URL query, or local component state. A worker fragment that omits both effective filter payload/state and downstream result/content evidence must not claim L5 completion.

For sliders and range fields, capture min, max, step, unit, current lower/upper values, displayed formatting, text inputs tied to the slider, invalid boundary behavior if safe, and per-upstream differences.

For tables/cards, capture columns/fields, sorting/filtering controls, row actions, pagination page size/current/total, first/middle/last or special rows, empty state, and detail navigation.

For charts and visual analytics, capture default screenshot, legend/filter controls, tooltip hover, selectable points/bars/lines, zoom/brush controls, drill-down result, no-data state, and the data source or payload when available. For L5 chart or visual capability claims, this is a required capability-classification gate, not optional decoration: produce a capability map and classify representative hover/click/drill behavior as confirmed, tooltip-only, selection-only, no-op, supported-by-runtime, or unverified gap.

For forms and task flows, capture field inventory, dropdown options, validation messages, default values, examples/placeholders, submit button state, and post-submit route/status only when explicit authorization makes submission safe. Otherwise stop before submit and record the skipped action.

### 2.4 Runtime Cost-Aware Collection

Do not decide sampling depth only from a page name, route, or prior expectation. Classify each meaningful component at runtime before exercising interactions.

Record these cost signals when they affect the collection strategy:

- `render_type`: normal DOM, SVG, canvas, WebGL, iframe, shadow DOM, virtualized list, or mixed component.
- `operation_type`: simple click, hover, dropdown expansion, tab switch, keyboard input, drag/resize, coordinate click, row/detail navigation, query refresh, validation-only fill, or submit-like action.
- `repeat_count`: number of similar controls, options, points, bars, rows, tabs, filters, or repeated component instances.
- `state_observable`: whether the after-state is directly visible through DOM, screenshot, accessibility state, URL, local state, or safe network delta.
- `side_effect_risk`: read-only, query-safe, validation-only, high-risk, or unknown.
- `data_dependency`: whether behavior depends on a concrete row, chart bin, point, material, task status, permission, or backend result value.
- `component_reuse`: whether repeated controls are instances of the same visible component or shared runtime component.

Classify cost as:

- `low_cost`: DOM-visible controls with low repeat count and direct visible after-state, such as tabs, dropdowns, menus, display-mode switches, simple pagination, expand/collapse, and read-only dialogs.
- `medium_cost`: controls that need before/after comparison or a small query-safe refresh, such as representative filters, sliders, state-differentiated repeated controls, detail navigation samples, page-size changes, and reset behavior.
- `high_cost`: interactions that require canvas/WebGL/SVG coordinate targeting, drag/brush, virtualized enumeration, many repeated points/options, unstable animation/timing, data-dependent state, or non-obvious after-state detection.
- `blocked_or_unsafe`: interactions with submit/save/create/delete/logout/pay/upload/download/confirm/destructive effects, credential requirements, or unclear side effects.

Collection rule:

- Low-cost and medium-cost interactions should be actually exercised when safe.
- High-cost interactions should not be exhaustively exercised by default. First collect lower-cost runtime evidence such as DOM, computed style, accessibility state, runtime component state, chart instance/configuration, visible containers, event-binding clues, source-map/bundle evidence, and safe network summaries.
- If a high-cost capability is important and cannot be browser-confirmed by inspection alone, perform the smallest representative safe probe that demonstrates the display and operability pattern. Do not enumerate every repeated option, row, chart point, chart bin, or component instance unless the user explicitly requests exhaustive verification.
- For blocked or unsafe interactions, do not probe. Record visible labels/selectors/context, reason skipped, and the unsupported claim types.

Use these evidence grades:

- `runtime_confirmed`: real browser interaction captured with before/after screenshot, DOM/control state, and any relevant safe URL/network/local-state delta.
- `representative_confirmed`: one or more representative browser interactions confirm a reusable component or repeated interaction pattern; unprobed repetitions are explicitly scoped as not exhaustively verified.
- `component_runtime_supported`: browser-accessible component/config/state indicates the capability, but the full user interaction was not exercised.
- `dom_style_supported`: visible DOM, class, computed style, accessibility, or container evidence supports the possible state, but behavior is not proven.
- `bundle_supported`: static bundle or source-map evidence indicates the capability; it is supporting evidence only and must not be reported as browser-confirmed behavior.
- `inferred`: a reasonable conclusion from multiple indirect sources.
- `unverified_gap`: needed evidence was not captured, was unsafe, or was too unstable to classify.

For chart and visual analytics drill-down:

- If chart elements are normal DOM or SVG with stable nodes, click representative visible elements when safe.
- If chart elements are rendered in canvas or WebGL, do not enumerate all points, bars, bins, or curves. First inspect runtime chart/component state, chart option/config, visible controls, and drill containers such as breadcrumb, current range, reset/back button, detail panel, or result-refresh region.
- If coordinate clicking is stable and the capability is important or the requested depth is L5 for the chart/component, perform minimal representative probes such as one bar, one line point, one hotspot, and one back/reset action. Capture only the display/operability outcome unless the user asks for data verification.
- A click/drill probe is only valid for no-drilldown conclusions when the coordinate or target is derived from a rendered data item, visible marker/node/hotspot, stable DOM/SVG node, documented runtime target, or tooltip-corresponding target. Container-center, axis, blank-area, and tooltip-overlay clicks are container probes and can only prove that the specific coordinate did not trigger a downstream state.
- If hover/focus/visible text/icon/cursor/accessibility/runtime state exposes a click, drill, open-details, expand, inspect, or filter affordance, a failed first click must be escalated to a precise data-target or hotspot click when safe. If that cannot be completed, report `drilldown_affordance_present_but_unverified` rather than `tooltip_only` or `no_drilldown_observed`.
- If coordinate clicking is unstable, record `component_runtime_supported`, `dom_style_supported`, `bundle_supported`, or `unverified_gap` as appropriate instead of forcing brittle probes.
- Reports must state whether chart drill-down is `drilldown_runtime_confirmed`, `drilldown_representative_confirmed`, `drilldown_affordance_present_but_unverified`, `tooltip_only`, `selection_only`, `filter_or_result_linked`, `no_drilldown_observed`, `component_runtime_supported`, `inferred`, or `unverified_gap`, and must not imply every point/bar/property was exhaustively tested unless it was.
- Display-mode switches, legends, and data payload capture do not by themselves answer whether chart points/bars support drill-down. They must be reported separately from hover/click/drill capability.
- A worker that skips chart hover/click/drill because it is high cost must still provide lower-cost runtime evidence plus a representative/no-op/gap classification. Silent skip or "not required" is not acceptable when the task asks for L5 chart capability.

For capability-map or usage-manual goals, prefer "what can be seen and operated" over exhaustive business data collection. Keep business records, result payloads, chart bin values, and row lists to minimal sentinel evidence unless the user explicitly requests full data verification.

## 3. Comparison And Runtime Review

When comparing original collection, current product, and generated artifacts, record each issue with:

- requested/completed layer and evidence layer supporting the issue;
- page/domain and component/state;
- original system evidence;
- prior collection evidence if different;
- current artifact/runtime effect;
- exact missing behavior, wrong option/value, visual mismatch, or unverified gap;
- evidence path or screenshot reference;
- recommended repair priority.

Include non-UI gaps too: routes, data source assumptions, database-specific value sets, submission behavior, network calls, permissions, task/result lifecycle, and charts/downstream states.

For generated runtime packs or demos, compare at four levels:

- `visual`: layout, density, labels, colors, disabled/grey states, empty/error/loading states, and screenshots.
- `interaction`: selectors, dependency clearing, validation, chart hover/drill-down, dialogs, pagination, reset, and navigation.
- `data`: option labels/values, numeric ranges, units, examples, database-specific differences, source type differences, and mock boundaries.
- `protocol`: platform rules, required step outputs, assistant/runtime contracts, task lifecycle, evidence disclosure, and unsupported actions.

Record whether the artifact is aligned, partially aligned, missing, over-implemented without evidence, or intentionally mocked with clear disclosure.

For demo/runtime alignment audit, use `requested_depth: L0-L6` unless the user explicitly scopes the comparison more narrowly. If the real system is only collected through `L1` or `L2`, report visual/page-structure gaps only and mark interaction/data/protocol conclusions as unsupported.

For machine-readable output, store findings in `alignment/findings.json` following `schemas/alignment-finding.schema.json`. Include mock disclosure fields such as `mock_status`, `evidence_boundary`, `acceptable_for_demo`, and `must_fix_before_runtime` when the comparison target intentionally uses mock data.

## 4. LibMat-Specific Notes

Target origin is usually `https://dev.lib-mat.ac.cn/`. For Topic 1 energetic work, common pages include `/energetic`, `/energetic/detail/...`, `/energetic-compute`, compute forms, task lists, and result/detail pages. Use `references/libmat-browser-collector-original.md` for exhaustive Topic 1 field targets and historical notes.

For material database or Topic 2 work, verify database-specific UI differences in the real browser. Do not infer that every database shares the same domain-picker ranges, filter panel, option labels, numeric ranges, units, or selector modes. Confirm modes such as structured option selection, free-text search, and ID/identifier search when visible.

Treat any domain-specific repeated visual selector that can affect filtering, search, result refresh, chart data, table rows, or downstream content as `state_differentiated_filter_control`, not as a page-specific exception. For each relevant data/domain state, capture item inventory, visual groups, representative behavior probes for highlighted/inactive/selected or otherwise meaningful states, effective filter payload or query state, and downstream result evidence before claiming L5. If only source/API declarations and style groups are captured, report the option-range evidence at L3 and the click/filter semantics as an L4/L5 gap.

For iframe editors such as Ketcher-like structure editors, collect the iframe as an independent page: frame URL/title/text/HTML/controls, editor screenshots, SVG/canvas evidence, console errors, and safe export or read-only APIs when available.

## 5. Completion Checklist

Before final response:

- Confirm `run-contract.json`, `layer-status.json`, and `coverage-matrix.json` exist for multi-page or `L6` work, or explain why the run stayed prose-only.
- Confirm `orchestration_mode` is recorded as `main_agent_only`, `subagent_backed`, or `sequential_fallback`, `delegation_backend` is recorded as `codex_session`, `builtin_subagent`, or `none`, and explain the selection.
- Confirm Codex-session worker tasks use `timeout_seconds=3600` by default, unless the user explicitly requested a different timeout.
- For flow work or `sequential_fallback`, confirm `user-flow.json` and `flow-status.json` exist, or explain why the flow stayed ad hoc and mark the orchestration gap.
- For subagent-backed work, confirm task packets exist and every accepted task has a parseable `subagent-fragment.json`; when `delegation_backend=codex_session`, confirm every accepted task also has `worker-session.json` and `worker-validation.json`; every failed or incomplete task was retried with a fresh worker session or marked blocked after `max_attempts`.
- For in-progress Codex-session workers, confirm progress was checked only with read-only monitoring such as `monitor_codex_worker.py`, `tail worker.err`, file timestamps, and `worker-launch.json`; do not use stdin writes, resume, kill, or duplicate launch as a progress check.
- Confirm `requested_depth`, `completed_depth`, blocked layers, and unsupported claim types are stated.
- Confirm the requested page domains were discovered and either collected or explicitly marked blocked/unverified.
- Confirm screenshots and machine-readable artifacts exist for every claimed state.
- Confirm database-specific options, selector modes, filter values, and chart interactions were captured or marked as gaps when relevant.
- Confirm runtime cost classification was applied for high-repeat, canvas/WebGL/SVG, virtualized, drag/brush, data-dependent, or unstable interactions; confirm high-cost interactions used representative or lower-cost evidence rather than silent omission.
- Confirm reports distinguish `runtime_confirmed`, `representative_confirmed`, `component_runtime_supported`, `dom_style_supported`, `bundle_supported`, `inferred`, and `unverified_gap` evidence grades when full exercise was not performed.
- Confirm dropdowns/cascaders/menus were expanded and recorded with label/value/disabled state when option behavior is relevant.
- Confirm any label+caret custom selector was safe-clicked and captured; if standard locators missed it, confirm screenshot-guided/rect-nearby DOM inspection was attempted before claiming it has no options.
- Confirm visually distinct repeated controls such as highlighted/greyed/inactive/recommended/muted states were state-grouped and behavior-tested, not only style-inspected.
- Confirm every `state_differentiated_filter_control` that claims L5 has effective filter payload/query-state evidence and downstream result/content evidence; otherwise cap it at L4 and record the L5 gap.
- Confirm state-differentiated repeated-control claims distinguish visual grouping, DOM interactability, information-only behavior, no-op behavior, and effective business selectability.
- Confirm coverage includes separate rows or state artifacts for repeated-control inventory, visual-state grouping, behavior probes, and downstream effect checks when those controls support L4 or L5 claims.
- Confirm small source-declared or runtime-declared effective item sets were individually probed when feasible; otherwise representative coverage and unprobed gaps are explicitly labeled.
- Confirm page-domain worker fragments list discovered complex regions and either point to accepted component-domain fragments or record `needs_component_task` / `unverified_gap`.
- Confirm each Codex-session worker packet includes `inputs.required_references` and task-local `worker_context` for L3-L6 or component-domain work. If absent, treat higher-layer claims as suspect even when JSON validation passes.
- Confirm component-domain packets include component-specific acceptance criteria and downstream targets. Generic criteria such as `json_parseable`, `claims_have_evidence_paths`, and `summary_present` are necessary but not sufficient for L4/L5 component claims.
- Confirm surprising no-op classifications were retried with hydration/after-click wait and after-click evidence before being finalized.
- Confirm DOM-clickable but business-no-op states are reported separately from disabled and selectable states.
- Confirm upstream-dependent controls were switched at least once per important dimension, or the missing dependency test is listed as a gap.
- Confirm bundle/API-derived claims are labeled separately from browser-confirmed UI behavior.
- Confirm generated artifacts/demos were compared at visual, interaction, data, and protocol levels when comparison is requested.
- Confirm unsafe interactions were skipped with reasons.
- Confirm old and new evidence are not mixed without labels.
- Run `scripts/validate_artifact.py` on the output package when artifacts are present; include validation errors or warnings that matter to the report.
- Confirm no needed Playwright/browser/worker process is still running.
- Report facts, inferences, gaps, and repair recommendations separately.

## 6. Final Response

Summarize what was collected, requested/completed depth, what was compared, where artifacts live, which issues were found, what remains unverified, and what should be fixed next. Keep evidence paths concrete so another agent can continue from the run without repeating discovery.
