from __future__ import annotations

from typing import Any


def latest_rejected_path(record: dict[str, Any]) -> dict[str, str] | None:
    attempts = [dict(item) for item in list(record.get('attempts') or []) if isinstance(item, dict)]
    for attempt in reversed(attempts):
        if str(attempt.get('result') or '') == 'rejected':
            return {
                'action': str(attempt.get('action') or ''),
                'reason': str(attempt.get('reason') or ''),
            }
    return None


def build_resume_view(record: dict[str, Any]) -> dict[str, Any]:
    return {
        'task_id': str(record.get('task_id') or ''),
        'job_type': str(record.get('job_type') or ''),
        'status': str(record.get('status') or ''),
        'goal': str(record.get('goal') or ''),
        'verified_facts': [str(item) for item in list(record.get('verified_facts') or [])[:3]],
        'derived_facts': [str(item) for item in list(record.get('derived_facts') or [])[:2]],
        'latest_rejected_path': latest_rejected_path(record),
        'blockers': [str(item) for item in list(record.get('blockers') or [])[:3]],
        'next_allowed_actions': [str(item) for item in list(record.get('next_allowed_actions') or [])[:2]],
        'evidence_refs': [str(item) for item in list(record.get('evidence_refs') or [])[:3]],
        'caveats': [str(item) for item in list(record.get('caveats') or [])[:2]],
    }


def format_resume_view(view: dict[str, Any]) -> list[str]:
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
    rejected = view.get('latest_rejected_path')
    if isinstance(rejected, dict):
        lines.append('Last Rejected Path:')
        lines.append(f"- {rejected.get('action', '')}")
        reason = str(rejected.get('reason') or '')
        if reason:
            lines.append(f'  reason: {reason}')
    blockers = list(view.get('blockers') or [])
    if blockers:
        lines.append('Blockers:')
        lines.extend(f'- {item}' for item in blockers[:2])
    actions = list(view.get('next_allowed_actions') or [])
    if actions:
        lines.append('Next Allowed Actions:')
        lines.extend(f'- {item}' for item in actions[:2])
    refs = list(view.get('evidence_refs') or [])
    if refs:
        lines.append('Evidence Refs:')
        lines.extend(f'- {item}' for item in refs[:2])
    return lines[:18]
