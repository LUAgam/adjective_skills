# Topic Runtime Pack Audit Checklist

Use this checklist after reading the topic's own files. Rename concepts to match the topic domain.

## Route And Authority

| Check | Expected Standard |
|---|---|
| LLM route field | Named as proposal, not decision |
| Tool route field | `validated_*` or `effective_*` emitted by script/tool |
| Tool validation | Contains registry/schema/lineage status and blocking conflicts |
| LLM authority injection | Ignored or overwritten by tool code |
| Conflict state | Has `has_conflict`, `severity`, `blocking`, `action`, and reason/options |
| Downstream behavior | Blocks on invalid upstream route instead of proceeding |

Authority fields to distrust when supplied by LLM or user payload:

```text
registry_validated
expert_confirmed
asset_persisted
model_result_confirmed
candidate_source_verified
score_verified
validation_status
write_assets
persisted_to_asset_db
```

## Registry Layers

Create or verify these layers when the topic needs routing across multiple libraries or data sources:

```text
resource/database registry
property/metric registry
model capability registry
evidence source registry
conflict rule registry
```

Each candidate-capable source should define:

```text
source_id
scientific/business role
supported task intents
candidate eligibility
context eligibility
validation eligibility
result contract
ranking scope
required input fields
model-fill capability boundaries
human-review requirements
```

## Result Contracts

Result contracts should differ by source role. Avoid one generic result shape that lets context sources become candidates.

Minimum fields:

```json
{
  "task_type": "...",
  "source_id": "...",
  "candidate_entity": "...",
  "final_result_type": "...",
  "ranking_scope": "...",
  "key_metrics": [],
  "model_fill_targets": [],
  "scientific_boundary": "...",
  "requires_human_review": true
}
```

## Lineage And Evidence

Every final row should expose:

```json
{
  "candidate_id": "...",
  "source_id": "...",
  "database_id": "...",
  "allowed_as_final_candidate": true,
  "candidate_lineage": {
    "candidate_id": "...",
    "database_id": "...",
    "source_table": "...",
    "source_record_id": "...",
    "allowed_as_final_candidate": true
  }
}
```

Explanations should include a claim ledger or equivalent:

```json
{
  "claim": "...",
  "claim_type": "...",
  "evidence_refs": [],
  "evidence_status": "database_record|model_predicted_pending_review|missing",
  "allowed": true,
  "human_review_required": true
}
```

## Normalization And Models

For properties/metrics, verify:

```text
canonical property ID
aliases
canonical unit
raw value and unit preserved
normalized value and unit emitted
applicable source roles
model applicability from registry, not free-form LLM output
```

For model-fill or model-backed results:

```text
model ID and version
input requirements
applicable source IDs
applicable entity roles
output fields and units
execution state
review status
not used as expert-confirmed fact before review
```

## Draft And Asset Boundaries

For recommendation or deposition Skills, enforce in code:

```json
{
  "asset_write_mode": "draft_only",
  "requires_human_confirmation": true,
  "expert_confirmed": false,
  "persisted_to_asset_db": false,
  "no_asset_write_performed": true
}
```

Do not rely on prompts alone to preserve these fields.

## Regression Tests

Add or verify tests for:

```text
valid LLM proposal -> registry validated route -> full chain passes
conflicting LLM proposal -> interaction_required -> downstream blocked
LLM injects authority fields -> ignored -> tool revalidates
unknown source ID -> blocked by registry validation
context source does not enter final ranking
candidate rows include explicit source/database ID and lineage
property aliases normalize to canonical fields/units
model-fill output remains pending review
recommendation remains draft and does not persist assets
old route-decision field is absent or compatibility-shimmed intentionally
```

## Review Conclusion Template

Use this shape when reporting:

```text
Conclusion: complete / mostly complete / incomplete.

Validated:
- ...

Fixed during audit:
- ...

Remaining risks:
- ...

Verification:
- command and result

Integration notes:
- platform field changes
- breaking-contract notes
```
