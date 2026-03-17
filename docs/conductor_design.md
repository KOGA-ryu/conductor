# Conductor Design

## Purpose

Conductor is a thin downstream orchestrator for the bench ecosystem.

It answers:
- what is the current chain state?
- what is the next valid step?
- should the workflow continue, stop, or block?

## What Conductor Is

- a packet consumer
- a chain-state inspector
- a deterministic next-step selector
- a stop-rule enforcer

## What Conductor Is Not

- not a runtime truth engine
- not a diff truth engine
- not a test truth engine
- not a workflow god-object
- not an AI planner

## Downstream Rule

Conductor is downstream only.

It consumes:
- canonical packets
- canonical chain artifacts

It does not compute new runtime, diff, or test evidence.

## Core Rules

1. If benchmark recommendation exists and no verified investigation result exists:
   - `run_bluebench_compare`
2. If test recommendation exists and no verified test chain exists:
   - `run_test_chain`
3. If review packet exists and no runtime/test action is justified yet:
   - `inspect_review_target`
4. If chain is already verified and no new evidence exists:
   - `stop`
5. If evidence is incomplete or conflicting in a blocking way:
   - `blocked`

## Packet Shape

`next_step_packet`

```json
{
  "schema_version": "1",
  "packet_type": "next_step",
  "chain_id": "chain-abc",
  "status": "continue",
  "next_action": "run_bluebench_compare",
  "target": "engine/scanner_engine.py",
  "reason": [
    "runtime-relevant diff target exists",
    "no verified runtime result attached"
  ],
  "constraints": [
    "use existing chain_id",
    "do not infer runtime verdict before compare"
  ],
  "confidence": "high"
}
```

## Stop and Blocked Semantics

- `continue`: a canonical next step exists
- `stop`: the chain is terminal without new evidence
- `blocked`: the workflow cannot continue until a packet or chain inconsistency is repaired

## Why Downstream Only Matters

This keeps tool boundaries clean:
- BlueBench owns runtime truth
- DeltaBench owns diff/test relevance truth
- Conductor owns workflow continuity only
