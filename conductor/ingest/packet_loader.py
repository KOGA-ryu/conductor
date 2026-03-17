from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from shared.packet_contract import validate_packet

PACKET_TYPE_ALIASES = {
    'hotspot_investigation': 'action_packet',
}

SUPPORTED_PACKET_TYPES = {
    "review_packet",
    "benchmark_recommendation",
    "test_recommendation",
    "action_packet",
    "next_experiment",
}

REQUIRED_PACKET_KEYS = {
    "review_packet": {"schema_version", "packet_type", "tool", "primary_risk_targets", "confidence"},
    "benchmark_recommendation": {"schema_version", "packet_type", "tool", "diff_id", "chain_id", "review_target", "targets", "confidence"},
    "test_recommendation": {"schema_version", "packet_type", "tool", "chain_id", "diff_id", "recommended_tests", "status"},
    "action_packet": {"schema_version", "packet_type", "run_id", "primary_target", "recommended_actions"},
    "next_experiment": {"schema_version", "packet_type", "tool", "target", "recommended_experiment", "confidence"},
}

STATUS_ALIASES = {
    'completed': 'verified',
    'done': 'verified',
    'pending': 'recommended',
    'ready': 'recommended',
}

ACTION_ALIASES = {
    'rerun_hotspot_probe': 'run_bluebench_compare',
    'rerun_targeted_probe': 'run_bluebench_compare',
    'run_compare': 'run_bluebench_compare',
    'execute_tests': 'run_test_chain',
    'review_target': 'inspect_review_target',
}

TOOL_DEFAULTS = {
    'review_packet': 'deltabench',
    'benchmark_recommendation': 'deltabench',
    'test_recommendation': 'deltabench',
    'action_packet': 'bluebench',
    'next_experiment': 'bluebench',
}


def load_packet(packet_path: str | Path) -> dict[str, Any]:
    path = Path(packet_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("packet payload must be a JSON object")

    original_packet_type = str(payload.get("packet_type") or "")
    packet_type = PACKET_TYPE_ALIASES.get(original_packet_type, original_packet_type)
    payload["packet_type"] = packet_type
    if packet_type not in SUPPORTED_PACKET_TYPES:
        raise ValueError(f"unsupported packet_type: {packet_type or '-'}")

    is_legacy_alias = original_packet_type in PACKET_TYPE_ALIASES
    missing = sorted(REQUIRED_PACKET_KEYS.get(packet_type, set()) - set(payload.keys()))
    if is_legacy_alias and 'tool' in missing:
        missing.remove('tool')
    if missing:
        raise ValueError("missing required key(s): " + ", ".join(missing))

    normalized = normalize_packet(payload)
    validation_errors = validate_packet(normalized)
    if validation_errors:
        raise ValueError('; '.join(validation_errors))
    return normalized


def normalize_packet(packet: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(packet)
    packet_type = str(normalized.get('packet_type') or '')
    normalized.setdefault('tool', TOOL_DEFAULTS.get(packet_type, 'unknown'))
    if 'status' in normalized:
        normalized['status'] = STATUS_ALIASES.get(str(normalized.get('status') or ''), str(normalized.get('status') or ''))
    if 'next_action' in normalized:
        normalized['next_action'] = ACTION_ALIASES.get(str(normalized.get('next_action') or ''), str(normalized.get('next_action') or ''))
    if packet_type == 'benchmark_recommendation':
        normalized['targets'] = [_normalize_item_target(dict(item)) for item in list(normalized.get('targets') or []) if isinstance(item, dict)]
        review_target = str(normalized.get('review_target') or _first_path(normalized['targets']))
        normalized['review_target'] = review_target
        normalized['target'] = _target_object(review_target)
    elif packet_type == 'review_packet':
        normalized['primary_risk_targets'] = [_normalize_item_target(dict(item)) for item in list(normalized.get('primary_risk_targets') or []) if isinstance(item, dict)]
        normalized['recommended_next_actions'] = [_normalize_action(dict(item)) for item in list(normalized.get('recommended_next_actions') or []) if isinstance(item, dict)]
    elif packet_type == 'test_recommendation':
        normalized['recommended_tests'] = [_normalize_test_target(dict(item)) for item in list(normalized.get('recommended_tests') or []) if isinstance(item, dict)]
        first = normalized['recommended_tests'][0] if normalized['recommended_tests'] else {}
        normalized.setdefault('target', _target_object(str(first.get('target') or '')))
    elif packet_type == 'next_experiment':
        normalized['target'] = _normalize_target_value(normalized.get('target'), fallback=str(normalized.get('target_path') or ''))
    elif packet_type == 'action_packet':
        normalized['primary_target'] = _normalize_target_value(normalized.get('primary_target'))
        normalized['recommended_actions'] = [_normalize_action(dict(item)) for item in list(normalized.get('recommended_actions') or []) if isinstance(item, dict)]
    return normalized


def _normalize_action(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    if 'action' in normalized:
        normalized['action'] = ACTION_ALIASES.get(str(normalized.get('action') or ''), str(normalized.get('action') or ''))
    target = normalized.get('target')
    if target is not None:
        normalized['target'] = _normalize_target_value(target, fallback=str(normalized.get('target_path') or ''))
    elif normalized.get('path') or normalized.get('file_path'):
        normalized['target'] = _target_object(str(normalized.get('path') or normalized.get('file_path') or ''))
    return normalized


def _normalize_test_target(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    target = str(normalized.get('target') or '')
    normalized.setdefault('target_ref', _target_object(target))
    return normalized


def _normalize_item_target(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    path = str(normalized.get('path') or normalized.get('file_path') or normalized.get('review_target') or '')
    normalized['target'] = _target_object(path)
    if normalized.get('recommended_bluebench_action'):
        normalized['recommended_bluebench_action'] = ACTION_ALIASES.get(
            str(normalized.get('recommended_bluebench_action') or ''),
            str(normalized.get('recommended_bluebench_action') or ''),
        )
    return normalized


def _normalize_target_value(value: Any, *, fallback: str = '') -> dict[str, str]:
    if isinstance(value, dict):
        path = str(value.get('path') or fallback or '')
        target_type = str(value.get('type') or 'file')
        return {'type': target_type, 'path': path}
    if isinstance(value, str):
        return _target_object(value)
    return _target_object(fallback)


def _target_object(path: str) -> dict[str, str]:
    return {'type': 'file', 'path': str(path or '')}


def _first_path(targets: list[dict[str, Any]]) -> str:
    if not targets:
        return ''
    target = dict(targets[0].get('target') or {})
    return str(target.get('path') or targets[0].get('path') or '')
