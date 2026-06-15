# LibMat Browser Collector Historical Notes

This reference preserves older LibMat browser-collection cautions, page examples, and Topic 1 field targets. Use the current `libmat-deep-page-collector` skill and its `scripts/libmat_deep_collect.py` collector for actual runs.

## Core Rule

Use a real browser as the evidence source. Do not mark a UI observation as verified from API calls or bundled frontend code alone. API/static-code inspection may help locate routes or fields, but browser screenshots and visible DOM text are the primary evidence.

Do page inventory before relevance analysis. First inspect the whole target page, including default visible content, expandable controls, dropdown options, pagination, tabs, dialogs, row/card click targets, and obvious drill-down routes. Only after this page-level inventory should you decide which content is relevant to the user’s topic and which is generic navigation or low-value page chrome.

Do not treat the default visible state as the whole page. If a page has a selector, dropdown, checkbox, “MORE”, “性质选择”, pagination, row/card click area, or edit/view dialog, open or switch it in a read-only way and capture evidence before summarizing the page.

## Browser Choice

Use Playwright Firefox first.

Known environment result:
- Chromium crashes or aborts on HTTPS navigation in this workspace.
- snap Chromium is not usable because of snap/cgroup/portal errors.
- WebKit may fail when host dependencies are missing.
- Firefox successfully opened `https://sqlshift.cn/`, `https://dev.lib-mat.ac.cn/energetic`, `https://dev.lib-mat.ac.cn/energetic-compute`, logged in via Casdoor, and opened task list/form/result pages.

Install engines if missing:

```bash
python3 -m playwright install firefox
```

Only try Chromium after Firefox fails for a task; do not spend time tuning Chromium unless Firefox is also blocked.

## Workflow

1. Run a Firefox smoke test against a simple public HTTPS page.
2. Open the target LibMat page with Firefox.
3. If redirected to Casdoor, log in only with credentials supplied by the user in the current conversation.
4. Save browser storage state and reuse it for subsequent pages.
5. Capture a screenshot, visible page text, and HTML for the default state of each visited page.
6. Build a page inventory:
   - list visible navigation, user/account area, primary work area, filters, search controls, lists/tables/cards, pagination, footer, and visible operations;
   - expand dropdowns/selectors and record every option;
   - switch each non-mutating mode/tab and capture the changed input shape or visible fields;
   - for each switched state, collect three evidence views together: screenshot, visible text, and DOM/HTML structure;
   - inspect non-text UI containers such as `iframe`, `canvas`, `svg`, `contenteditable`, embedded editors, shadow roots, and custom grid components; visible text alone is not enough to identify these controls;
   - enable filter controls one by one when this only changes UI state, and record whether sliders/inputs become active;
   - click row/card/detail links when they navigate to read-only detail pages;
   - inspect pagination by moving to the next page when this is read-only and useful for understanding list behavior;
   - open read-only “MORE”, “view”, “details”, and “性质选择” style panels when present.
7. Only after inventory, classify content as topic-relevant, generic platform chrome, or out-of-scope.
8. Keep collection read-only unless the user explicitly requests an action. For `energetic-compute/form`, inspect fields but do not submit by default. For task lists/results, do not delete, pause, rerun, download, or mutate tasks unless explicitly requested.
9. Report confirmed observations separately from inferences and items requiring business interview.

## Mutation and Long-Running Task Rules

Most collection should be read-only. If the user explicitly authorizes an operation, keep it minimal and topic-scoped.

For Topic 1, the only normally useful write operation is creating one controlled test compute task to verify the real creation flow. Before doing so, record the exact form values. Do not edit/delete/pause/rerun existing tasks, do not trigger batch downloads, do not enter management pages, and do not manually mark results as stored unless explicitly requested.

If a compute task may take more than 30 minutes and its final result is not required to understand the main flow, do not block the collection waiting for completion. Record the task ID, current status, evidence paths, and why waiting was skipped. Use historical completed result pages to understand result field structure when available.

## Multi-View UI Collection Method

Use this method for any page that has modes, tabs, selectors, editors, embedded panels, or custom controls.

For every meaningful page state:

1. Capture the screenshot.
   - Use it to understand visual layout, relative position, hidden/empty-looking panels, icons, cards, and embedded tools.
   - Do not rely on screenshot OCR alone for field names or component type.
2. Capture visible text.
   - Use `document.body.innerText` or the script text artifact to extract labels, options, table values, status text, and button names.
   - Remember that embedded tools, canvases, iframes, and icon-only controls may not appear in visible text.
3. Inspect DOM/HTML structure.
   - List important `input`, `textarea`, `select`, `button`, `a`, `iframe`, `canvas`, `svg`, `[contenteditable]`, `[role]`, and custom component containers.
   - Record IDs, classes, placeholders, roles, `src`, disabled/read-only state, and visible dimensions when useful.
   - Treat a component as unverified if it is only inferred from text and not checked against DOM or screenshot.
4. Compare the three views.
   - If screenshot/text/DOM disagree, record the discrepancy instead of forcing one interpretation.
   - Example discrepancies: visible text shows only fill buttons while DOM reveals an iframe editor; DOM contains a hidden popover not visible in screenshot; screenshot shows a grid while text exposes its cell values.
5. Summarize the component by behavior, not implementation name alone.
   - Prefer "structure drawing iframe that can fill SMILES fields" over only "Ketcher".
   - Prefer "multi-select periodic-table grid" over only "element input".

This method is mandatory before concluding that a page lacks an editor, drawing tool, embedded viewer, visual selector, or custom input component.

## Effective Content Sampling

Entering a page is not the same as completing collection for that page type. A page can prove route, layout, and field structure while still failing to prove the actual content capability because key regions are empty.

For every page type or module:

1. Define the key content regions before marking the page as complete.
   - Examples: structure viewer, chart, spectrum, table rows, result cards, downloadable file list, status history, provenance block, recommendation section, error/log panel.
2. Classify each key region by content state.
   - `effective`: region has real, non-placeholder data.
   - `empty`: region is visible but says no data / empty / placeholder / `--`.
   - `hidden`: region may exist behind a read-only tab, selector, MORE panel, or accordion.
   - `blocked`: region requires login, permission, download/export, mutation, or unsafe action.
3. Do not mark a page type as fully collected when critical regions are empty.
   - Mark it as "structure collected, content incomplete".
   - Keep the evidence because it still proves route, layout, labels, and empty-state behavior.
4. Search for additional real samples when key content is empty.
   - Use only real page entries, list rows, cards, pagination, filters, or user-provided URLs.
   - Do not hand-write unknown IDs unless the user explicitly provides the URL or ID.
   - Prefer read-only navigation between samples.
5. Allow composite evidence.
   - A single sample does not need to cover every field.
   - Combine multiple real samples to cover the full page capability, and record which sample proves which field or module.
6. Preserve empty-state evidence separately from effective-content evidence.
   - Empty states are useful for product behavior and error handling.
   - They must not be used as proof that the data-bearing module has been fully collected.
7. Stop only when one of these is true:
   - all key content regions have effective evidence;
   - available real samples are exhausted;
   - continuing requires a blocked or mutating action;
   - the user-defined scope says empty-state evidence is enough.

## Script

Use the current deep collector script for repeatable browser collection.

Smoke test and collect a public page:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/libmat_deep_collect.py \
  --smoke-url https://sqlshift.cn/ \
  --url https://dev.lib-mat.ac.cn/energetic \
  --out /tmp/libmat-collect
```

Log in and save state:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/libmat_deep_collect.py \
  --url https://dev.lib-mat.ac.cn/energetic-compute \
  --username 'USER@example.com' \
  --password 'PASSWORD' \
  --state /tmp/libmat-auth-firefox.json \
  --out /tmp/libmat-collect
```

Reuse state for multiple pages:

```bash
python3 .codex/skills/libmat-deep-page-collector/scripts/libmat_deep_collect.py \
  --state /tmp/libmat-auth-firefox.json \
  --url https://dev.lib-mat.ac.cn/energetic-compute \
  --url https://dev.lib-mat.ac.cn/energetic-compute/form \
  --url https://dev.lib-mat.ac.cn/energetic-compute/result/11 \
  --out /tmp/libmat-collect
```

## Collection Targets For Topic 1

For the energetic cocrystal topic, collect at least:

- `https://dev.lib-mat.ac.cn/energetic`: database search/filter/list page.
- `https://dev.lib-mat.ac.cn/energetic-compute`: compute task list.
- `https://dev.lib-mat.ac.cn/energetic-compute/form`: new compute task form, read-only.
- At least one existing result page visible from the task list, such as `/energetic-compute/result/<task-id>`.

For `https://dev.lib-mat.ac.cn/energetic`, do a full page inventory before summarizing:

- Capture the default page.
- Expand the search type selector and record all options. Known options include `元素`, `SMILES`, and `ID标识符`; verify them in the browser for the current run.
- Switch each search type and record the input shape:
  - `元素`: element selector, including whether multi-select is indicated and example visible elements. Apply the multi-view method to determine whether it is an input, dropdown, grid, periodic-table widget, or embedded component.
  - `SMILES`: SMILES1 and SMILES2 inputs plus “填充到SMILES1/SMILES2” operations. Apply the multi-view method to detect whether the mode also contains a structure editor, drawing canvas, iframe, autocomplete, or other auxiliary input.
  - `ID标识符`: ID input format and placeholder, such as comma-separated examples. Apply the multi-view method to confirm whether it is plain text input or has an auxiliary selector/editor.
  - Record concrete implementation details only after verification. Examples from prior runs include a Ketcher structure drawing iframe `id="ifKetcher"` in SMILES mode and a `periodicTable` grid in element mode, but do not assume these names are stable without checking the current run.
- Record every property filter checkbox/slider: 形成能, 生成热, 爆热, 爆速, 爆压, 爆温, 爆容. Note default ranges and whether sliders are disabled until their checkbox is enabled.
- Record list/card fields: image/structure preview, 编号, SMILES1, SMILES2, 结构类型, 形成能, 爆热, 爆速, 爆压, 爆温, 爆容.
- Capture pagination controls and list scale, including total result count, page size, next/previous, and jump-to-page.
- Click at least one material row/card to verify the detail route and capture the material detail page.
  - Apply effective content sampling to detail pages. If a detail page has an empty structure viewer or other key module, keep it as empty-state evidence and continue to another real material sample when allowed.
  - It is acceptable to combine multiple detail pages, for example one page for route/basic fields and another page for structure viewer or populated property modules.

For `https://dev.lib-mat.ac.cn/energetic-compute/form`, inspect all form modes and controls without submitting unless authorized:

- Base fields: task name, description, SMILES.
- Calculation sections: 共晶组分筛选, 结构搜索, 关键性质计算.
- Parameters: 配体数量, 计算方法, 配比, 配置文件, 自动入库阈值, Density, threshold, ForceTol, StressTol, max retries, timeout, interval, wait checks.
- Expand calculation method dropdowns or editable config dialogs only if doing so does not save changes.

For result pages:

- Capture both an in-progress task page when available and at least one completed historical result page.
- Record status labels/buttons, but do not click pause/rerun/delete/download.
- Open read-only MORE/性质选择 panels when present and safe.
- Record task configuration, group/component list, ratio, energy, density, explosive performance fields, and “已入库” markers.
- Apply effective content sampling. A completed result page whose table/cards say no data or whose component calculations failed is not enough to prove successful result-field capability; keep it as failure/empty-state evidence and look for another real completed sample when allowed.

Record:

- Page purpose and user-facing title.
- Page inventory first, then relevance classification.
- Inputs/filters/form fields.
- Core data objects and visible fields.
- Task statuses and progress fields.
- Available operations, but do not trigger mutating operations.
- Result fields and “已入库” markers.
- Screenshots and text artifact paths.
- Gaps that remain unverified, especially hidden flows, long-running task completion, failed/cancelled/retry states, download formats, and business rules behind automatic storage.
