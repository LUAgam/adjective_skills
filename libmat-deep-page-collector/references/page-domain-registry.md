---
name: page-domain-registry
description: Starter registry for LibMat page domains, expected layers, critical regions, and safe stopping points.
---

# Page Domain Registry

Use this registry when planning L2-L5 collection for known LibMat routes. Treat entries as starting points, not proof. Verify current browser evidence before reporting claims.

## Registry Fields

- `domain_id`: stable page-domain identifier for coverage matrix rows.
- `routes`: route patterns or known URLs.
- `domain_type`: list/search, detail, chart/analysis, form/workbench, task/status, result/report, assistant/knowledge, settings/admin, or direct-only.
- `expected_layers`: layers normally needed for full demo/runtime alignment.
- `critical_regions`: regions that must be checked before marking the domain complete.
- `safe_interactions`: read-only or query-safe interactions usually worth sampling.
- `unsafe_by_default`: actions to skip unless explicitly authorized.
- `sample_needs`: representative samples needed for L5 data/effective-content claims.

## Energetic Search

- `domain_id`: `energetic_search`
- `routes`: `/energetic`
- `domain_type`: `list_search`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: search type selector, element/SMILES/ID modes, property filters, result cards/table, pagination, detail links, empty/loading/error states.
- `safe_interactions`: expand search type selector, switch selector modes, expand filters, toggle property filters when query-safe, inspect pagination, navigate to read-only detail pages.
- `unsafe_by_default`: destructive operations, export/download if present, any submit-like operation that creates server state.
- `sample_needs`: default results, at least one non-empty search mode sample, representative first/middle/special-looking rows or cards, at least one real detail route.

## Energetic Detail

- `domain_id`: `energetic_detail`
- `routes`: `/energetic/detail/...`
- `domain_type`: `detail`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: title/identifier, structure viewer, SMILES/components, property panels, charts or spectra when present, related metadata, empty modules.
- `safe_interactions`: tabs, accordions, read-only viewer controls, hover labels, non-mutating chart interactions.
- `unsafe_by_default`: download/export, manual storage/入库, edit/save/delete.
- `sample_needs`: at least one page with populated structure evidence; if a viewer is blank, preserve empty-state evidence and sample another real detail page when allowed.

## Energetic Compute Task List

- `domain_id`: `energetic_compute_tasks`
- `routes`: `/energetic-compute`
- `domain_type`: `task_status`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: task filters, status labels, task table/cards, operations, pagination, detail/result links, empty/loading/error states.
- `safe_interactions`: filter/status switch when query-safe, pagination preview, read-only detail/result navigation.
- `unsafe_by_default`: pause, rerun, delete, create, download, submit.
- `sample_needs`: in-progress task if visible, completed task if visible, failed/empty state if visible.

## Energetic Compute Form

- `domain_id`: `energetic_compute_form`
- `routes`: `/energetic-compute/form`
- `domain_type`: `form_workbench`
- `expected_layers`: `L0-L4` by default; `L5` only when explicit authorization allows safe task creation or historical result evidence covers the content capability.
- `critical_regions`: task name/description, SMILES fields, calculation sections, method selectors, ratio/config fields, thresholds, density and tolerance parameters, submit state, validation messages.
- `safe_interactions`: expand sections, dropdowns, editable config dialogs before save, validation-only field probes, reset only when it does not discard valuable state and is explicitly safe.
- `unsafe_by_default`: submit/create task, save config, upload, delete, download.
- `sample_needs`: field inventory across modes; do not create a real task unless explicitly authorized.

## Energetic Compute Result

- `domain_id`: `energetic_compute_result`
- `routes`: `/energetic-compute/result/...`
- `domain_type`: `result_report`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: status/progress, task configuration, group/component list, ratio, energy/density/performance fields, result tables/cards, MORE/性质选择 panels, 已入库 markers, error/log panels.
- `safe_interactions`: open read-only panels, tabs, chart hover, row details when non-mutating.
- `unsafe_by_default`: pause, rerun, delete, download, manual storage/入库.
- `sample_needs`: at least one completed result with effective content when reachable; failed or empty results should be labeled as failure/empty evidence, not proof of successful-result capability.

## Material Database Search

- `domain_id`: `material_database_search`
- `routes`: user-provided material database routes under `https://dev.lib-mat.ac.cn/`
- `domain_type`: `list_search`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: database selector, structured option/free-text/ID selector modes, state-differentiated filter controls such as option grids or tag/card filters, database-specific filters, result table/cards, pagination, detail links.
- `safe_interactions`: switch database groups, expand dropdowns, inventory state-differentiated filter controls, probe one item per meaningful visual state group, query-safe filtering, pagination, detail navigation.
- `unsafe_by_default`: export/download, save, delete, create.
- `sample_needs`: representative database groups; do not infer one database's filters, ranges, domain-picker ranges, visual states, click semantics, or selector options apply to another. For L5 filter claims, capture effective request/query-state evidence and downstream result evidence per relevant database state.

## State-Differentiated Filter Component

- `domain_id`: `state_differentiated_filter_control`
- `routes`: component under any LibMat list/search, chart/analysis, or result page.
- `domain_type`: `component_filter`
- `expected_layers`: `L0-L5`, plus `L6` when comparing generated artifacts.
- `critical_regions`: repeated item set, visual-state groups, selected state display, reset/apply/search controls, downstream result/content region.
- `safe_interactions`: item inventory, hover/focus where safe, one click probe per meaningful visual group, apply/search/refresh when query-safe, reset or upstream switch when safe.
- `unsafe_by_default`: submit/save/create/delete/download/upload/logout or any action that mutates server state.
- `sample_needs`: per-item inventory when the set is small; otherwise grouped inventory plus representative probes. L5 requires effective filter payload/query-state evidence and downstream result/content evidence, not only style or selected-state evidence.

## Generated Demo / Runtime

- `domain_id`: `generated_demo_runtime`
- `routes`: local dev server, demo HTML, runtime artifact path, or component implementation path.
- `domain_type`: `comparison_target`
- `expected_layers`: `L0-L6`
- `critical_regions`: visual page match, component state match, interaction semantics, data/mock disclosure, protocol/runtime contract.
- `safe_interactions`: mirror the same safe states collected from the real system.
- `unsafe_by_default`: any operation that mutates real backend data; local-only mock actions are allowed only when they do not mask missing disclosure.
- `sample_needs`: one comparison capture for each real-system state used as alignment evidence.
