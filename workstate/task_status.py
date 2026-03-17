from __future__ import annotations

from typing import Any


def build_status_view(record: dict[str, Any]) -> dict[str, Any]:
    attempts = [dict(item) for item in list(record.get('attempts') or []) if isinstance(item, dict)]
    latest_attempt = attempts[-1] if attempts else None
    return {
        'task_id': str(record.get('task_id') or ''),
        'job_type': str(record.get('job_type') or ''),
        'status': str(record.get('status') or ''),
        'goal': str(record.get('goal') or ''),
        'verified_facts': [str(item) for item in list(record.get('verified_facts') or [])[:3]],
        'latest_attempt': latest_attempt,
        'next_allowed_actions': [str(item) for item in list(record.get('next_allowed_actions') or [])[:2]],
        'evidence_refs': [str(item) for item in list(record.get('evidence_refs') or [])[:3]],
    }


def format_status_view(view: dict[str, Any]) -> list[str]:
    lines = [
        'Work State',
        f"Task ID: {view.get('task_id', '')}",
        f"Job Type: {view.get('job_type', '')}",
        f"Status: {view.get('status', '')}",
        f"Goal: {view.get('goal', '')}",
        'Verified Facts:',
    ]
    facts = list(view.get('verified_facts') or [])
    if facts:
        lines.extend(f'- {item}' for item in facts[:3])
    else:
        lines.append('- none')
    latest_attempt = view.get('latest_attempt')
    if isinstance(latest_attempt, dict):
        lines.append(f"Latest Attempt: {latest_attempt.get('action', '')} ({latest_attempt.get('result', '')})")
    return lines[:10]
