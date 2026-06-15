---
name: libmat-topic-business-extractor
description: Subagent-orchestrated extraction of user-role business workflows, resource semantics, programmer-facing UI component contracts, and page/domain differences from existing LibMat deep-collection artifacts. Use after libmat-deep-page-collector has collected evidence and Codex must turn artifacts into rebuild-ready HTML/JSON outputs without recollecting pages. The main agent only scopes, writes task packets, launches isolated codex-session workers, validates fragments, merges outputs, and reports quality; concrete page facts, component specs, resource semantics, actor workflow synthesis, variants, and audits are performed by subagents with independent workspaces.
---

# LibMat Topic Business Extractor

Use this skill after `libmat-deep-page-collector` has produced artifacts and the user wants business flows, UI implementation specs, resource semantics, domain differences, reusable business-skill material, or frontend requirements from those artifacts.

This skill consumes existing evidence only. It must not browse, log in, recollect pages, or execute app actions unless the user explicitly switches back to collection.

## Core Contract

The main agent is an orchestrator, not the analyst.

- Main agent owns scope, task packets, worker isolation, validation, retry decisions, global merge, and final reporting.
- Subagents own concrete work: page facts, component contracts, resource semantics, variants, actor workflow synthesis, and quality audit.
- Business flow output must be driven by a target user role and goal, not by page order or entry inventory.
- UI component output is written for programmers and must describe implementable display and behavior contracts.
- Every factual claim needs evidence paths. Unsupported, readonly, empty, blocked, 404, white-shell, skipped unsafe, and unverified states are first-class outcomes.
- Cross-entry handoffs must be typed. Never present an unverified manual handoff as a required system flow.

## Interpretation Layers

Use these layers for extraction depth:

| Layer | Name | Purpose |
|---|---|---|
| `I0` | Scope Contract | Declare artifact root, output directory, target actor, requested outputs, worker backend, isolation mode, and unsupported source areas. |
| `I1` | Evidence Index | Inventory available collection artifacts, page domains, state files, screenshots, network/text evidence, gaps, and unsupported claims. |
| `I2` | Task Packet Plan | Split work into isolated worker tasks with explicit read paths, write dirs, required references, schema, claim caps, and validation rules. |
| `I3` | Worker Fact Extraction | Workers extract page facts, component contracts, resource semantics, variants, gaps, and unsupported claims. |
| `I4` | Actor Workflow Synthesis | A dedicated workflow worker turns accepted fragments into role-specific operation workflow, edges, optional branches, stop conditions, and unsupported handoffs. |
| `I5` | Quality Audit | A dedicated audit worker checks role fit, step inputs/outputs, edge types, evidence paths, unsupported boundaries, and UI component implementability. |
| `I6` | Merge And Publication | Main agent validates fragments, merges HTML/JSON, checks outputs, serves/publishes when requested, and reports risks. |

If evidence only supports lower layers, cap the claim and record a gap rather than inventing behavior.

## Worker Model

Default orchestration is subagent-backed:

- `orchestration_mode=subagent_backed`
- `delegation_backend=codex_session`
- `worker_skill=codex-session-worker-delegation`
- `worker_type=codex_cli_session`
- `isolation.mode=strict` when the user asks for independent workspaces or when tasks are complex

Codex-session workers do not inherit main-agent context. Every task packet must include:

- assigned `worker_type`
- target actor and goal when relevant
- exact readable artifact paths
- exact writable fragment directory
- required references
- task-local rule summary
- expected files: `business-fragment.json`, `summary.md`, `validation.json`
- evidence rules and claim caps

Workers write only to their assigned directory:

```text
<out-dir>/fragments/<worker-id>/
  business-fragment.json
  summary.md
  validation.json
```

Workers must not modify global outputs such as `business-model.json`, `business-flow.html`, `ui-components.html`, `domain-differences.html`, `validation-report.json`, or `evidence-index.json`.

## Worker Types

Use the minimum worker set needed, but keep complex work delegated.

- `evidence-index-worker`: inventories evidence when the mechanical script is insufficient.
- `page-fact-worker`: extracts page/domain facts, states, visible capabilities, skipped actions, and unsupported page outcomes.
- `component-contract-worker`: extracts programmer-facing UI component contracts.
- `resource-semantics-worker`: extracts domain resources such as model cards, datasets, tasks, reports, simulations, tools, and their inputs/outputs/use cases.
- `variant-difference-worker`: compares page/domain/database/tab/mode/state differences and implementation impact.
- `actor-workflow-synthesizer`: synthesizes the user-role workflow from accepted fragments. This worker owns the operation outline and workflow edges.
- `quality-auditor-worker`: reviews merged fragments before publication. It does not edit code or global outputs.

For topic2-style evidence, the actor workflow worker should reason from the material scientist's goal, for example: candidate materials, chemical formulas, CIF structures, target properties, distribution analysis, model resources, datasets, and evidence boundaries.

## Workflow

1. Establish `I0` scope.
   - Identify artifact root, output directory, target actor profile, requested outputs, isolation mode, worker backend, and forbidden actions.

2. Build `I1` evidence index.
   - Main agent may run the mechanical script:
     ```bash
     python3 .codex/skills/libmat-topic-business-extractor/scripts/collect_fragments.py \
       --artifact-dir <artifact> \
       --out-dir <artifact>/business-model
     ```
   - If evidence discovery is ambiguous, delegate `evidence-index-worker`.

3. Create `I2` task packets.
   - Split by worker type and evidence ownership.
   - Include only the paths the worker needs.
   - Include `references/output-schema.md` plus any task-local notes.
   - Include accepted output schema and validation gates.

4. Launch isolated workers.
   - Prefer `codex-session-worker-delegation`.
   - Workers produce only their fragment files.
   - Main agent monitors read-only status files and validates completed fragments.
   - Retry by writing a new task packet when a fragment fails validation.

5. Run actor workflow synthesis.
   - Launch after page facts, resource semantics, variants, and component summaries are accepted.
   - The workflow worker must output `actor_profile`, `operation_workflow`, `workflow_edges`, `optional_branches`, `stop_conditions`, and `unsupported_edges`.
   - The workflow must be role-specific and evidence-bound.

6. Run quality audit.
   - Audit role fit, workflow step inputs/outputs, edge conditions, optional/manual handoffs, unsupported boundaries, evidence paths, and UI component implementability.
   - Main agent may only merge after the audit has no blocking findings, or must report accepted residual risks.

7. Merge outputs.
   - Run:
     ```bash
     python3 .codex/skills/libmat-topic-business-extractor/scripts/merge_outputs.py \
       --fragments-dir <out-dir>/fragments \
       --out-dir <out-dir>
     ```
   - Final outputs are HTML plus JSON:
     - `index.html`
     - `business-flow.html`
     - `ui-components.html`
     - `domain-differences.html`
     - `database-differences.html` compatibility alias
     - `business-model.json`
     - `validation-report.json`

8. Final validation.
   - Main agent checks JSON parseability, HTML parseability, required output files, zero missing-evidence errors, accepted warnings, and service/link availability if deployment was requested.

## Output Rules

`business-flow.html`:

- Render `actor_profile` first.
- Start with a numbered user-operation outline.
- Then render same-numbered step details.
- Each step must include user intent, inputs, action, system observation, decision rule, outputs, next decisions, evidence boundary, and evidence paths.
- Edges must label `verified_system_transition`, `manual_context_transfer`, `optional_research_branch`, or `blocked_or_unsupported`.

`ui-components.html`:

- Render programmer-facing component contracts: responsibility, hierarchy, visual structure, layout, controls, state model, props/config, events, output contract, interaction behavior, data dependencies, integration notes, boundaries, and tests.

`domain-differences.html`:

- Render common skeleton, variants, compared domains, implementation impact, and evidence boundaries.

Keep unsupported and skipped actions explicit. Do not silently remove them from the workflow.

## References

- `references/output-schema.md`: fragment schema, worker contracts, workflow edge types, validation gates, and merged output shape.

## Scripts

- `scripts/collect_fragments.py`: mechanical evidence index builder.
- `scripts/merge_outputs.py`: fragment merger and HTML/JSON renderer.
