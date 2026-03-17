# Resumable Work State v1

Resumable Work State stores durable operational task state for the bench ecosystem.
It preserves task identity, lawful next actions, rejected paths, blockers, and evidence references.

What it is:
- compact task records
- one JSON artifact per task
- explicit state and fact separation
- resume/status views for cheap session restart

What it is not:
- chat memory
- transcript replay
- packet/blob storage
- truth computation
- workflow planning

Rules:
- keep verified, derived, inferred, and pending items separate
- store evidence references, not embedded packet bodies
- preserve rejected attempts explicitly
- preserve blockers and next allowed actions explicitly
- use Task Contracts only to validate lawful next actions
