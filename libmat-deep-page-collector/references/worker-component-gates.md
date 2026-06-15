---
name: worker-component-gates
description: Worker-facing component gates for LibMat deep page collection, including L5 latent interaction, drill-down, hover, and downstream evidence rules.
---

# Worker Component Gates

Use this file inside delegated page-domain and component-domain workers. The main agent should pass it through `inputs.required_references` and summarize the relevant subset in `worker_context`.

Codex-session workers are isolated. Do not assume the main agent's loaded references, decisions, or prior reasoning are available. Read the task packet, this file, and only the required page/domain references before collecting.

## 1. Worker Contract

Write only inside `outputs.output_dir`. Do not edit global files such as `coverage-matrix.json`, `layer-status.json`, `flow-status.json`, `alignment/findings.json`, or final summaries outside your assigned fragment directory.

Every accepted worker fragment must include:

- `subagent-fragment.json`
- `coverage-fragment.json`
- `layer-status-fragment.json`
- `summary.md`
- `skipped-actions.json`
- evidence paths for every claim
- explicit gaps for every required gate that was not completed

If the task packet requests L5 and a required component gate is missing, cap the affected claim at L4 or mark the task incomplete. Do not claim L5 from default screenshots, source code, DOM presence, style, or API responses alone.

## 2. Latent Interaction Capability Gate

Apply this gate to complex components that may hide behavior behind hover, click, coordinate target, row/card selection, marker selection, legend toggle, brush/zoom, breadcrumb, modal, drawer, detail panel, route transition, or downstream result refresh.

Examples:

- charts, maps, timelines, canvases, SVG/WebGL visualizations
- dense tables and card grids with row/card click areas
- viewers, molecule/structure panels, images with hot spots
- legends, filters, chips, swatches, stateful option grids
- result panels where clicking a visual element may filter or navigate

For L5 capability claims, produce `interaction-capability-map.json` or an equivalent section in the evidence file with:

- `component_boundary`: selector/region/screenshot path
- `render_type`: DOM, SVG, canvas, WebGL, iframe, mixed, unknown
- `candidate_targets`: visible points, bars, bins, rows, cards, markers, series, legends, hot spots, or controls
- `operation_candidates`: hover, click, double-click, keyboard focus, drag/brush/zoom, back/reset
- `downstream_targets`: tooltip, selected state, detail panel, modal/drawer, breadcrumb, URL, network request, result count, table/card rows, chart payload, local state
- `safe_probe_plan`: smallest representative safe probes selected and why
- `not_probed`: unsafe, unstable, absent, high-cost-exhaustive, or out-of-scope items with reasons

For coordinate-based or hidden-hotspot components such as canvas, SVG, WebGL, maps, images, timelines, viewers, or virtualized visualizations, the capability map must also state:

- `target_type`: bar, point, bin, marker, node, row, card, hotspot, control, container, axis, blank_area, or unknown
- `target_derivation`: how the coordinate or target was selected, such as DOM node, runtime component state, visible marker center, bar/bin center, tooltip-corresponding target, pixel/visual estimate, or container center
- `hit_confidence`: confirmed_data_target, likely_data_target, container_only, or unknown
- `affordance_evidence`: action text, icon, cursor, tooltip, focus hint, runtime state, or none
- `claim_cap`: what the probe can and cannot support when target hit confidence is weak

The gate outcome must use one of these classifications:

- `drilldown_runtime_confirmed`: real browser probe opened deeper content or changed route/result/payload, with before/after evidence.
- `drilldown_representative_confirmed`: representative probe confirms a repeated drill pattern; unprobed repetitions are scoped as not exhaustive.
- `drilldown_affordance_present_but_unverified`: browser evidence shows a click/drill/open-details affordance, but a valid data-target or hotspot click was not completed or did not yield conclusive downstream evidence.
- `tooltip_only`: hover/focus shows read-only tooltip or preview; no deeper state was observed.
- `selection_only`: click/focus selects or highlights without deeper content, route, result, or payload changes.
- `filter_or_result_linked`: click/selection changes query/result/chart/table but does not open a deeper panel.
- `no_drilldown_observed`: a valid representative data target, hotspot, row/card target, or control was safely probed and produced no tooltip, selection, downstream state, route, or network delta after adequate wait.
- `component_runtime_supported`: runtime config/event bindings indicate a capability, but no full browser probe was completed.
- `unverified_gap`: required safe evidence was not captured, was unstable, or was blocked.

Do not use `tooltip_only` or `no_drilldown_observed` for a coordinate-based visual component when the only click was a container center, axis, blank plot area, tooltip overlay, or unknown target. That evidence supports only "this coordinate did not trigger a downstream state" and must be capped as `drilldown_affordance_present_but_unverified`, `component_runtime_supported`, or `unverified_gap` according to the evidence.

If hover, focus, visible text, iconography, cursor state, accessibility text, or runtime state exposes an action affordance such as click to drill down, view details, expand, open, inspect, or filter, a failed first click must be escalated to at least one precise data-target or hotspot click when safe. If precise target confirmation is not possible, report the affordance as present but unverified rather than reporting absence of the capability.

Do not use "not needed" as the only reason for skipping this gate when L5 capability verification is requested.

## 3. Generic Probe Evidence

For each representative hover/click/drill probe, capture:

- before screenshot of component and target region
- before DOM/control state or runtime state when accessible
- the action and safety class
- after screenshot
- after DOM/control state
- URL/query/local-state delta when applicable
- network delta or explicit no-delta observation when applicable
- downstream content/result/count/tooltip/modal/detail evidence or explicit no-op evidence
- wait strategy and timeout used for hydrated/debounced UI

When coordinate probing is needed for canvas/WebGL/SVG, maps, images, viewers, timelines, or other coordinate-based visual components:

- first collect lower-cost evidence: chart/container bounds, canvas data URL or pixels, chart/runtime config if exposed, visible controls, and candidate target coordinates
- perform at most the smallest representative safe probe unless exhaustive verification is requested
- derive the click target from a rendered data item, visible node/marker/hotspot, documented runtime target, or the tooltip-corresponding target whenever possible
- treat container-center, axis, blank-area, and tooltip-overlay clicks as container probes, not data-target probes
- avoid brittle enumeration of all points/bars/bins/hotspots
- record coordinate origin, target coordinate, viewport, scroll position, and screenshots before/after
- record `target_type`, `target_derivation`, `hit_confidence`, and the resulting claim cap

## 4. Component Gates

### `state_differentiated_filter_control`

Applies to any filter-like repeated control whose items expose visually differentiated states, including grids, maps, pickers, chips, swatches, menus, trees, legends, cards, and domain-specific selection panels.

Required L5 gates:

- state/control inventory
- visual groups with screenshot + DOM/style/accessibility signals
- one safe behavior probe per meaningful visual-state group
- selected value, chip, URL/query, local state, or request payload evidence
- downstream result/table/chart/content/no-data evidence

If payload or downstream result evidence is missing, cap effective filtering claims at L4.

Do not infer business availability from color, CSS class, cursor style, DOM clickability, source payloads, or absence of a disabled attribute alone. If an inactive-looking item is technically clickable, run a safe click/hover probe before claiming it is selectable. If the probe does not alter selected state, query/form text, URL/local state, request payload, result count, or downstream content, classify it as business-level no-op/unavailable even if DOM events can be dispatched.

### `dependent_filter_control`

Required L5 gates:

- upstream option/value inventory
- downstream option/value before/after evidence
- safe query/search/apply behavior or explicit skipped reason
- request/query payload evidence
- downstream result/content/no-data evidence
- reset/clearing behavior when safe, or explicit skip

### `chart_or_visual_analysis`

Required L5 gates:

- chart/container inventory for every visible card/plot region
- dimensions, legends, filters, controls, segment/bin controls, mode toggles, and disabled/no-data controls
- data availability by card: rendered chart, no-data text, empty/loading/error state
- canvas/SVG/WebGL/DOM evidence and screenshot for rendered charts
- data source or payload correspondence when browser-accessible
- `interaction-capability-map.json`
- representative hover probe for at least one rendered data target, or classified `unverified_gap`
- representative click/drill probe for at least one rendered data target with target derivation and hit confidence, or classified `drilldown_affordance_present_but_unverified` / `no_drilldown_observed` / `unverified_gap`
- downstream delta or explicit no-op evidence for tooltip, selected state, modal/detail, breadcrumb, URL, result list, chart payload, or network
- return/back/reset path when a probe enters a deeper read-only state, or explicit gap

Display-mode, chart-type, segmentation, and layout switches are useful presentation-control evidence, but they do not replace hover/click/drill classification on rendered data targets. Container-only or unknown-target clicks also do not replace rendered data-target probes. A task that only captures default charts, no-data states, data payloads, display toggles, and container clicks must not claim chart drill-down behavior or no-drilldown behavior. If the task asks for chart L5 capability and omits both representative hover and valid representative click/drill classification, the worker output is incomplete and should be retried or capped with an explicit affordance/unverified gap.

### `dense_table_or_result_list`

Required L5 gates:

- columns/fields and row/card schema
- first/middle/last or representative row/card samples
- pagination/page-size/sort/filter controls when visible and safe
- row/card hover/click/detail behavior or classified no-op
- count/payload evidence
- empty/loading/error states

### `dialog_drawer_popover`

Required L5 gates:

- trigger evidence
- open screenshot and DOM/control inventory
- contained content and data source when available
- close behavior
- skipped unsafe action records

### `iframe_viewer_editor`

Required L5 gates:

- frame URL/title/origin and access limits
- frame DOM/control inventory when accessible
- viewer screenshot/canvas/SVG evidence
- read-only viewer controls such as rotate/zoom/pan/layer/selection when safe
- cross-origin limitations
- read-only data/API evidence when available

### `form_or_workbench`

Required L5 gates:

- field/default/placeholder/unit inventory
- dropdown/autocomplete/options inventory
- validation-only probes when safe
- submit/create/save state
- explicit skipped records for submit/create/save unless authorized

### `task_status_or_result_panel`

Required L5 gates:

- status labels and filters
- read-only task/detail/result transitions
- progress/error/empty/success states
- operations inventory
- skipped rerun/delete/download records

## 5. Retry Triggers

The main agent should retry a worker task when any of these are true:

- required references were not read or not listed in the task-local evidence
- L5 chart/visual task lacks `interaction-capability-map` or equivalent
- L5 chart/visual task lacks both representative hover and representative click/drill classification
- hover/click/drill was skipped only because it was "high cost" without a lower-cost capability map and representative/no-op classification
- state-differentiated control lacks effective payload/state and downstream result evidence
- page-domain worker saw a complex region but neither assigned it nor recorded `needs_component_task`
- claims lack evidence paths
- skipped actions lack label/selector, context, and reason
- worker wrote outside `outputs.output_dir`

Retries should use a fresh Codex worker session with a narrower task packet and explicit failure reason.
