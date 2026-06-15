---
name: topic-runtime-pack-auditor
description: Audit and upgrade mat-lib topic runtime packs and topic Skills using the Topic2 V3 pattern. Use when Codex is asked to check whether another topic is complete, align a topic with platform LLM execution, replace hard-coded route decisions with LLM proposals plus registry/tool validation, add evidence lineage, downstream blocking, draft asset boundaries, or implement missing tests and contracts.
---

# Topic Runtime Pack Auditor

Use this skill to review or improve a mat-lib topic runtime pack so it follows the architecture proven in Topic2 V3:

```text
platform LLM proposes scientific/business intent and route
  -> local registries define legal roles, capabilities, evidence, and conflicts
  -> tools validate and execute deterministically
  -> downstream Skills reuse validated context instead of rerouting
  -> final outputs stay draft/review-bound unless a human confirms them
```

Do not copy Topic2 battery semantics into another domain. Generalize the pattern: identify that topic's candidate resources, context resources, validation resources, properties, model capabilities, evidence sources, route conflicts, and final result contracts.

## Workflow

1. Inspect the topic pack before editing.
   - Run `git status --short`.
   - Read `README.md`, `PACK_MANIFEST.yaml`, topic configs, Skill `SKILL.md`, prompts, schemas, tool scripts, fixtures, and tests.
   - Search for route, validation, asset, and expert-confirmation logic with `rg`.
   - Identify dirty files and work with existing changes.

2. Build the domain model.
   - List each database/resource/library in the topic.
   - Classify each as candidate source, context source, validation/evidence source, model source, or output asset source.
   - Define which task intents each source can support as a final candidate source.
   - Define which sources can only be context or validation, even if platform scheduling treats them as peer libraries.

3. Separate LLM proposal from tool authority.
   - LLM-owned fields should be named as proposals, such as `*_proposal`, `scientific_intent_packet`, `business_intent_packet`, or `route_rationale`.
   - Tool-owned fields should include `validated_*`, `tool_validation`, `route_conflict_state`, lineage, normalized properties, and draft/human-review state.
   - Strip or ignore LLM-supplied authority fields such as `registry_validated`, `expert_confirmed`, `asset_persisted`, `score_verified`, `source_verified`, or `validation_status`.

4. Introduce or strengthen registries.
   - Prefer registries over hard-coded branch logic.
   - At minimum, create or update registries for resources/databases, properties/metrics, model capabilities, evidence sources, and conflict rules.
   - Keep scripts responsible for reading registries, validating schemas, querying local fixtures/providers, normalizing units/fields, and packaging JSON contracts.

5. Enforce downstream context reuse.
   - Selection/routing Skill owns route validation.
   - Downstream Skills must consume `validated_*`, `tool_validation`, and `route_conflict_state`.
   - Downstream Skills must not silently reinterpret the database route.
   - If validation fails or `route_conflict_state.blocking=true`, downstream Skills should return `interaction_required` or `blocked_by_route_validation`, not a normal ranking/recommendation.

6. Bind outputs to evidence.
   - Every final candidate/result row should expose `database_id` or `source_id`, `allowed_as_final_candidate`, and a lineage object with source table/path and source record ID.
   - Context-only sources must not leak into final candidate ranking unless the registry explicitly allows it.
   - Scientific/business explanations should use a claim ledger or equivalent evidence ledger that ties claims to evidence refs and marks unsupported claims as blocked.

7. Keep final results draft-safe.
   - Recommendations, assets, hypotheses, model-fill results, and next actions must remain draft or pending review unless the topic has an explicit human-confirmation step.
   - Tool code should force `expert_confirmed=false`, no production asset write, and `requires_human_confirmation=true` for draft flows.

8. Add regression tests.
   - Cover a valid LLM-proposed route.
   - Cover an invalid/conflicting route.
   - Cover LLM authority-field injection.
   - Cover unknown resource/database IDs.
   - Cover context-source leakage into final ranking.
   - Cover property normalization and model-capability boundaries when relevant.
   - Cover draft-only recommendation/asset behavior.

9. Verify and report.
   - Run the topic's full test suite.
   - Run targeted runtime probes when tests do not directly cover the new contracts.
   - Remove generated caches.
   - Report what was changed, what passed, and any platform integration requirements.

## Implementation Rules

- Prefer existing topic structure and local helper APIs.
- Keep changes scoped to the current topic pack and its Skills.
- Preserve platform import compatibility unless the user explicitly asks for a breaking contract.
- When a breaking contract is needed, update docs, prompts, schemas, examples, tests, and mention the platform-side migration.
- Do not let prompt wording be the only guardrail for authority, persistence, or route legality; enforce those in tool code.
- Do not treat all registered sources as scientifically equivalent. Platform peers can have different candidate eligibility, context eligibility, result contracts, and model capabilities.

## Reference

Load `references/checklist.md` when you need a detailed audit matrix, acceptance criteria, or test case templates.
