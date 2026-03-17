# Packet Vocabulary

This contract defines the minimal shared packet vocabulary for BlueBench, DeltaBench, Conductor, and future Bench siblings.

## Required Header Fields

When applicable, packets should include:
- `schema_version`
- `packet_type`
- `tool`
- `chain_id` for chain-aware packets

## Allowed Status Values

- `recommended`
- `verified`
- `blocked`
- `stop`

Tools must not invent new status strings.

## Allowed Action Vocabulary

- `inspect_review_target`: inspect the canonical review target before branching further.
- `run_bluebench_compare`: run a BlueBench compare step for runtime verification.
- `run_test_chain`: execute the recommended test-validation step.
- `check_failure_history`: inspect compact failure memory before continuing.
- `stop_with_reason`: stop or block the workflow with an explicit reason.

## Target Schema

Standard single target form:

```json
{
  "type": "file",
  "path": "engine/scanner_engine.py"
}
```

List form is also allowed:

```json
{
  "targets": [
    {"type": "file", "path": "engine/scanner_engine.py"}
  ]
}
```

## Rules

- tools may extend packet content but should preserve shared header fields
- packets must remain compact
- packets must not embed full diffs or full runtime evidence blobs
- this contract is a vocabulary layer, not a schema framework
