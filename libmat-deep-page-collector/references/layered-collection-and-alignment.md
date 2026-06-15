---
name: layered-collection-and-alignment
description: L0-L6 evidence-depth model for LibMat collection and demo/runtime alignment audits.
---

# Layered Collection And Alignment

Use this reference when a task needs explicit collection depth, incomplete-layer reporting, or generated artifact / demo / runtime comparison. It adds structure to the core skill without replacing the browser-first evidence rules.

## Depth Contract

Every run should declare a depth contract. For multi-page or demo/runtime alignment work, prefer storing it as `run-contract.json` using `schemas/run-contract.schema.json`.

```json
{
  "mode": "baseline_capture | targeted_deep_dive | demo_runtime_alignment",
  "requested_depth": "L0-L6",
  "completed_depth": "L0-L4",
  "blocked_layers": [
    {
      "layer": "L5",
      "reason": "No completed result sample was reachable without submitting a task.",
      "impact": "Data/content capability claims are unsupported."
    }
  ],
  "unsupported_claims": [
    "data_verified",
    "comparison_verified_for_result_values"
  ]
}
```

Layer labels are cumulative. `completed_depth: L3` means L0, L1, L2, and L3 passed for the stated scope. If one page domain passes L5 and another passes only L2, report layer status per domain instead of using a single global label.

Store actual completion as `layer-status.json` using `schemas/layer-status.schema.json`. Store page-domain/state coverage as `coverage-matrix.json` using `schemas/coverage-matrix.schema.json`.

## Artifact Partitioning

For L6 work, keep real-system evidence, comparison-target evidence, and alignment findings separable:

```text
source-evidence/
  manifest.json
  screenshots/
  frames/
  network/
target-evidence/
  manifest.json
  screenshots/
  frames/
  network/
alignment/
  findings.json
  summary.md
run-contract.json
layer-status.json
coverage-matrix.json
validation-report.json
```

The existing collector may write a flatter baseline package. That is acceptable for L1. For L6 reports, preserve paths clearly enough that a reviewer can tell whether an evidence path belongs to the real system, target runtime/demo, or comparison output.

## Mode Presets

### Baseline Capture

- `mode`: `baseline_capture`
- `requested_depth`: `L0-L1`
- Use when the user asks to open, inspect, or collect a page quickly.
- Do not make claims about full options, dependencies, effective behavior, real data capability, or demo alignment.

### Targeted Deep Dive

- `mode`: `targeted_deep_dive`
- `requested_depth`: usually `L0-L4` or `L0-L5`
- Use when the user asks about controls, filters, forms, iframe editors, charts, result pages, greyed states, or effective data.
- Claims must be scoped to the targeted page domain and sampled states.

### Demo / Runtime Alignment

- `mode`: `demo_runtime_alignment`
- `requested_depth`: `L0-L6`
- Use when comparing a generated artifact, demo HTML, runtime UI, component implementation, or runtime pack against the real LibMat system.
- L6 issues must identify the lower-layer evidence that supports them.

## Layer Gates

### L0 Scope

Goal: make the run boundaries explicit before collecting.

Required fields:

- target origin and exact URLs or route-discovery rule;
- account/session assumption and storage-state path if reused;
- viewport/browser assumption;
- allowed read-only, query-safe, and validation-only actions;
- forbidden high-risk actions;
- safety policy path, normally `policies/interaction-safety.json`;
- comparison target when any L6 claim is expected;
- output directory and stale-artifact policy.

Pass condition:

- The report states what is in scope, what is out of scope, and what action classes were skipped.

### L1 Baseline Capture

Goal: prove that the target rendered under the current session and capture the default state.

Required evidence:

- final URL, title, timestamp, browser, viewport;
- viewport and full-page screenshots;
- main HTML and visible text;
- frame inventory with text/HTML/control summaries;
- controls, links, images, tables, SVG/canvas summaries;
- network response summary, failed requests, console logs, page errors;
- current-origin storage summary and storage state when safe;
- limitations for blocked login, permissions, inaccessible frames, unavailable storage, unavailable accessibility, and canvas/WebGL semantics.

Pass condition:

- A reviewer can verify route/layout/page access from artifacts without relying on source code or API guesses.

Allowed claims:

- page opened or was blocked;
- default route/layout and visible page regions;
- existence of visible controls or frame containers.

Unsupported at L1:

- full option lists;
- control dependencies;
- clickability or business availability;
- real data completeness;
- demo/runtime alignment beyond obvious visual/page access differences.

### L2 Page Inventory

Goal: map page domains and meaningful regions before deciding relevance.

Required evidence:

- page purpose and route type;
- navigation and account area;
- search/filter/form/task/result/chart/detail regions;
- list/table/card regions and pagination;
- tabs, dialogs, drawers, popovers, menus;
- iframe/editor/viewer regions;
- empty, loading, error, permission-denied, and success state evidence where reachable;
- safe read-only entry points for deeper states.

Pass condition:

- The report includes a coverage matrix for the page domain, including regions not yet expanded or verified.

Allowed claims:

- page structure and major functional areas;
- which areas need L3-L5 collection;
- which areas are blocked or unsafe.

Unsupported at L2:

- exact option/value inventory;
- effective behavior semantics;
- data capability;
- detailed alignment findings that depend on options, behavior, or data.

### L3 Control Inventory

Goal: verify actual controls, values, and dependencies.

Required evidence:

- collapsed and expanded state for important dropdowns, cascaders, autocomplete, menus, tabs, segmented controls, checkboxes, radios, sliders, tables, and form fields;
- option label, machine value, disabled/read-only/group state where accessible;
- per-item inventory and visual-state grouping for state-differentiated repeated controls;
- min/max/step/unit/default value for ranges and numeric fields;
- validation messages and placeholder/example text;
- upstream/downstream dependency before/after evidence;
- reset behavior where safe;
- virtualized option evidence, including visible sample and source or total-count clue when full DOM enumeration is impossible.

Pass condition:

- The report can distinguish placeholder text, visible label, machine value, disabled state, and dependency behavior.

Allowed claims:

- control configuration is present/missing/wrong;
- option values or ranges differ from the comparison target;
- dependency clearing or downstream option changes are verified.

Unsupported at L3:

- business-effective selectability unless safe before/after behavior was tested;
- result/table/chart changes unless L4 or L5 evidence exists.

### L4 Behavior Semantics

Goal: verify whether UI affordances are business-effective.

Required evidence for each important visual-state group:

- screenshot and computed/DOM/accessibility state before interaction;
- safe click/hover/keyboard probe where allowed;
- before/after selected value, chips/tags, active class, query/form value, URL/query params, local state when accessible;
- before/after result count, table rows, chart data, validation text, downstream control state, or network request delta when relevant;
- no-op evidence when an item looks clickable but does not alter state.

Classifications:

- `effective_selectable`: action changes selected/query/form state and can affect results.
- `visual_only_available`: looks clickable but no selected/query/form state changes.
- `visual_unavailable`: visually unavailable and no-ops at business level.
- `dom_disabled`: disabled by DOM/accessibility/style and cannot be interacted with.
- `unverified_semantics`: visual or DOM evidence exists, but safe before/after behavior was not captured.

Pass condition:

- The report does not confuse visual affordance, DOM clickability, and business availability.

Allowed claims:

- interaction behavior is aligned/missing/wrong;
- greyed, highlighted, inactive, recommended, disabled, or no-op states are semantically verified.

Unsupported at L4:

- real data capability across samples unless L5 evidence exists.
- filter/data capability for state-differentiated controls unless effective filter payload/query-state and downstream content evidence exist.

### L5 Data / Effective Content

Goal: prove that key content regions are populated, meaningful, or intentionally empty under real session evidence.

Required evidence:

- representative rows/cards from first, middle, last, and special-looking entries when reachable;
- detail pages sampled from real list/card/navigation targets;
- chart payload and hover/drill-down samples where safe;
- iframe/canvas/viewer screenshot evidence that rendered content exists, or explicit limitation if only metadata is available;
- result page samples across completed, failed, empty, loading, permission-denied, or in-progress states when reachable;
- API-to-UI correspondence when network data is used to support content claims;
- for state-differentiated filter controls, effective filter payload/query-state evidence plus downstream result/content evidence after a safe apply/search/refresh action;
- mock, placeholder, and empty-state disclosure.

Pass condition:

- Critical content regions are classified as `effective`, `empty`, `hidden`, `blocked`, or `unverified`, with evidence paths.

Allowed claims:

- data/content capability exists or is blocked;
- empty state is real for the sample;
- mock or placeholder data boundaries are known;
- multiple samples collectively prove a page capability.

Unsupported at L5:

- generated artifact/demo/runtime alignment unless L6 comparison is performed.
- style-only, API-only, DOM-clickability-only, or selected-state-only claims for state-differentiated filter controls.

### L6 Comparison Audit

Goal: compare real evidence against another artifact or runtime.

Comparison targets:

- prior browser capture;
- original system;
- generated runtime pack;
- demo HTML;
- component implementation;
- generated artifact or report.

Required evidence:

- real-system evidence through the lower layer needed by each claim;
- current artifact/runtime evidence at the corresponding visual, interaction, data, or protocol level;
- exact state being compared, not only page-level impressions.

Issue schema:

```json
{
  "id": "ALIGN-001",
  "priority": "P0 | P1 | P2 | P3",
  "layer": "L4",
  "category": "visual | interaction | data | protocol",
  "page_domain": "energetic search",
  "component_state": "stateful repeated option inactive state",
  "real_system_evidence": [
    "screenshots/repeated-option-inactive.png",
    "interactions/repeated-option-inactive-click.json"
  ],
  "comparison_evidence": [
    "runtime/screenshots/repeated-option-selector.png"
  ],
  "finding": "Runtime treats every repeated option as selectable; real system has an inactive visual-state group that is business-level unavailable.",
  "expected_behavior": "Inactive options remain visibly unavailable and no-op at business level.",
  "actual_behavior": "Click changes selected chips and can affect query.",
  "status": "missing | wrong | partially_aligned | over_implemented_without_evidence | intentionally_mocked | unverified_gap",
  "mock_status": "not_mocked | mocked_disclosed | mocked_undisclosed | unknown | not_applicable",
  "evidence_boundary": "Real system was verified through L4; result values are not verified.",
  "acceptable_for_demo": false,
  "must_fix_before_runtime": true,
  "recommended_fix": "Add unavailable state and no-op behavior for inactive visual-state options."
}
```

Store findings in `alignment/findings.json` as either an array of finding objects or `{ "findings": [...] }`. Each finding should follow `schemas/alignment-finding.schema.json`.

Comparison categories:

- `visual`: layout, density, labels, colors, disabled/grey states, empty/error/loading states, screenshots.
- `interaction`: selector behavior, dependency clearing, validation, chart hover/drill-down, dialogs, pagination, reset, navigation.
- `data`: option labels/values, numeric ranges, units, examples, database-specific differences, real sample values, mock boundaries.
- `protocol`: runtime step outputs, assistant contracts, task lifecycle, evidence disclosure, unsupported action rules.

Pass condition:

- Each finding states whether it is aligned, partially aligned, missing, wrong, over-implemented without evidence, intentionally mocked, or unverified.
- Findings do not exceed the completed lower-layer evidence.

## Coverage Matrix Template

Use this per page domain or major component:

```markdown
| Domain | Route/State | Requested Layer | Completed Layer | Evidence | Blocked/Gaps | Supported Claims |
|---|---|---:|---:|---|---|---|
| energetic search | default | L6 | L2 | manifest.json, screenshots/full-page.png | dropdown options not expanded | route/layout/page structure |
| energetic search | search type selector | L6 | L4 | interactions/search-type-smiles.json | result count not sampled | control + behavior |
| energetic detail | structure viewer | L6 | L5 | screenshots/detail-viewer.png, frames/frame-1.json | canvas semantics limited | visual/content rendered |
```

For cost-aware collection, add these optional fields or equivalent columns when the strategy affects claim strength:

- `cost_level`: `low_cost`, `medium_cost`, `high_cost`, or `blocked_or_unsafe`.
- `collection_strategy`: `actual_exercise`, `representative_probe`, `runtime_component_inspection`, `dom_style_inspection`, `bundle_or_sourcemap_support`, `skipped_unsafe`, or `deferred_gap`.
- `evidence_grade`: `runtime_confirmed`, `representative_confirmed`, `component_runtime_supported`, `dom_style_supported`, `bundle_supported`, `inferred`, or `unverified_gap`.
- `representative_scope`: what was actually probed, such as one dropdown instance, one filter type, one chart bar, one line point, one back action, or one detail row.
- `unverified_remainder`: what was intentionally not exhaustively exercised, such as all chart points, all bins, all repeated component instances, all rows, all pages, or all backend statuses.

Do not use cost-aware collection to lower the evidence standard silently. If a high-cost interaction was not fully exercised, report both the low-cost evidence that supports the claim and the remainder that is not verified.

## Report Fields

For final summaries, include:

- `mode`;
- `requested_depth`;
- `completed_depth` globally and per page domain when they differ;
- artifacts path;
- page-domain coverage matrix;
- confirmed browser evidence;
- confirmed network evidence;
- inferred findings;
- unverified gaps;
- unsafe skipped actions;
- runtime cost strategy for high-repeat, canvas/WebGL/SVG, virtualized, drag/brush, data-dependent, or unstable interactions;
- evidence grades for non-exhaustive claims, especially `representative_confirmed`, `component_runtime_supported`, `dom_style_supported`, `bundle_supported`, and `unverified_gap`;
- representative scope and unverified remainder when a repeated component or high-cost interaction was sampled instead of fully enumerated;
- L6 findings grouped by visual / interaction / data / protocol when comparison is requested;
- recommended repair priority;
- whether a follow-up collection is needed before implementation;
- validation output from `scripts/validate_artifact.py` when artifacts exist.

## Mechanical Validation

Run the validator after a collection or L6 audit:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/validate_artifact.py \
  /tmp/libmat-deep-collect \
  --mode demo_runtime_alignment \
  --write-report /tmp/libmat-deep-collect/validation-report.json
```

Validation checks:

- required baseline files exist;
- JSON files are parseable;
- `manifest.json` includes limitations;
- depth files are present when needed;
- `alignment/findings.json` has required finding fields;
- evidence paths referenced by findings exist under the artifact directory unless they are URLs.

Validation does not prove the business conclusion. Treat it as a package-quality gate before review.

## Depth Discipline

- If only L1 passed, report route/layout facts only.
- If L2 passed, report page structure but not option correctness.
- If L3 passed, report control values/options/dependencies but not effective clickability unless L4 passed.
- If L4 passed, report interaction semantics but not real content capability unless L5 passed.
- If L5 passed, report data/content capability but not artifact alignment unless L6 passed.
- If L6 is requested and a lower layer is blocked, classify affected issues as `unverified_gap`.
