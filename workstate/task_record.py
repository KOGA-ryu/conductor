from __future__ import annotations

from typing import Any

from shared.task_contract import allowed_actions_for, get_task_contract

ALLOWED_STATUSES = {"recommended", "in_progress", "verified", "blocked", "stop"}
FORBIDDEN_BLOB_KEYS = {"full_packet", "full_packets", "full_log", "raw_log", "transcript", "raw_output"}
LIST_FIELDS = (
    "evidence_refs",
    "verified_facts",
    "derived_facts",
    "inferred_facts",
    "pending_items",
    "next_allowed_actions",
    "blockers",
    "caveats",
    "rollback",
)


def create_task_record(
    *,
    task_id: str,
    job_type: str,
    status: str,
    goal: str,
    success_conditions: list[str] | None = None,
    stop_conditions: list[str] | None = None,
    chain_id: str | None = None,
    evidence_refs: list[str] | None = None,
    verified_facts: list[str] | None = None,
    derived_facts: list[str] | None = None,
    inferred_facts: list[str] | None = None,
    pending_items: list[str] | None = None,
    attempts: list[dict[str, str]] | None = None,
    next_allowed_actions: list[str] | None = None,
    blockers: list[str] | None = None,
    caveats: list[str] | None = None,
    rollback: list[str] | None = None,
) -> dict[str, Any]:
    record = {
        "schema_version": "1",
        "task_id": task_id,
        "job_type": job_type,
        "status": status,
        "goal": goal,
        "success_conditions": list(success_conditions or []),
        "stop_conditions": list(stop_conditions or []),
        "chain_id": chain_id or "",
        "evidence_refs": list(evidence_refs or []),
        "verified_facts": list(verified_facts or []),
        "derived_facts": list(derived_facts or []),
        "inferred_facts": list(inferred_facts or []),
        "pending_items": list(pending_items or []),
        "attempts": [dict(item) for item in list(attempts or []) if isinstance(item, dict)],
        "next_allowed_actions": list(next_allowed_actions or []),
        "blockers": list(blockers or []),
        "caveats": list(caveats or []),
        "rollback": list(rollback or []),
    }
    errors = validate_task_record(record)
    if errors:
        raise ValueError("; ".join(errors))
    return record


def update_task_record(record: dict[str, Any], **updates: Any) -> dict[str, Any]:
    merged = dict(record)
    merged.update(updates)
    errors = validate_task_record(merged)
    if errors:
        raise ValueError("; ".join(errors))
    return merged


def validate_task_record(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("task_id", "job_type", "status", "goal"):
        value = record.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing required field: {key}")

    status = str(record.get("status") or "")
    if status and status not in ALLOWED_STATUSES:
        errors.append(f"invalid status: {status}")

    for key in FORBIDDEN_BLOB_KEYS:
        if key in record:
            errors.append(f"forbidden blob field: {key}")

    for key in LIST_FIELDS:
        value = record.get(key, [])
        if not isinstance(value, list):
            errors.append(f"field must be a list: {key}")
            continue
        for item in value:
            if not isinstance(item, str):
                errors.append(f"field must contain strings only: {key}")
                break

    attempts = record.get("attempts", [])
    if not isinstance(attempts, list):
        errors.append("field must be a list: attempts")
    else:
        for attempt in attempts:
            if not isinstance(attempt, dict):
                errors.append("attempts must contain objects")
                break
            if not str(attempt.get("action") or ""):
                errors.append("attempt missing action")
                break
            if not str(attempt.get("result") or ""):
                errors.append("attempt missing result")
                break

    chain_id = record.get("chain_id", "")
    if chain_id not in ("", None) and not isinstance(chain_id, str):
        errors.append("chain_id must be a string")

    evidence_refs = record.get("evidence_refs", [])
    if isinstance(evidence_refs, list):
        for item in evidence_refs:
            if not isinstance(item, str):
                errors.append("evidence_refs must contain strings only")
                break

    job_type = str(record.get("job_type") or "")
    contract = get_task_contract(job_type)
    if contract is None and job_type:
        errors.append(f"unknown job_type: {job_type}")
    elif contract is not None:
        allowed_actions = set(allowed_actions_for(job_type))
        for action in list(record.get("next_allowed_actions") or []):
            if action not in allowed_actions:
                errors.append(f"next action not allowed for {job_type}: {action}")
                break

    return errors


def attach_chain_artifact(record: dict[str, Any], chain_artifact: dict[str, Any], *, artifact_ref: str | None = None) -> dict[str, Any]:
    updated = dict(record)
    chain_id = str(chain_artifact.get("chain_id") or updated.get("chain_id") or "")
    if chain_id:
        updated["chain_id"] = chain_id
    if artifact_ref:
        _append_unique(updated, "evidence_refs", artifact_ref)
    review_target = str(chain_artifact.get("review_target") or "")
    if review_target:
        _append_unique(updated, "verified_facts", f"review target: {review_target}")
    status = str(chain_artifact.get("status") or "")
    if status in ALLOWED_STATUSES:
        updated["status"] = status
    recommended_action = str(chain_artifact.get("recommended_bluebench_action") or "")
    if recommended_action:
        _append_unique(updated, "next_allowed_actions", recommended_action)
    runtime_result = chain_artifact.get("runtime_result")
    if isinstance(runtime_result, dict):
        verdict = str(runtime_result.get("verdict") or "")
        if verdict:
            _append_unique(updated, "verified_facts", f"runtime verdict: {verdict}")
        delta = runtime_result.get("runtime_delta_ms")
        if delta not in (None, ""):
            _append_unique(updated, "verified_facts", f"runtime delta ms: {delta}")
    errors = validate_task_record(updated)
    if errors:
        raise ValueError("; ".join(errors))
    return updated


def attach_packet(record: dict[str, Any], packet: dict[str, Any], *, artifact_ref: str | None = None) -> dict[str, Any]:
    updated = dict(record)
    if artifact_ref:
        _append_unique(updated, "evidence_refs", artifact_ref)
    chain_id = str(packet.get("chain_id") or updated.get("chain_id") or "")
    if chain_id:
        updated["chain_id"] = chain_id
    packet_type = str(packet.get("packet_type") or "")
    if packet_type == "next_step":
        status = str(packet.get("status") or "")
        if status in ALLOWED_STATUSES:
            updated["status"] = status
        action = str(packet.get("next_action") or "")
        if action:
            updated["next_allowed_actions"] = [action]
        reasons = [str(item) for item in list(packet.get("reason") or []) if str(item)]
        for reason in reasons[:2]:
            _append_unique(updated, "derived_facts", reason)
    elif packet_type in {"benchmark_recommendation", "review_packet", "test_recommendation", "action_packet"}:
        _append_unique(updated, "derived_facts", f"packet attached: {packet_type}")
    errors = validate_task_record(updated)
    if errors:
        raise ValueError("; ".join(errors))
    return updated


def _append_unique(record: dict[str, Any], field: str, value: str) -> None:
    values = list(record.get(field) or [])
    if value and value not in values:
        values.append(value)
    record[field] = values
