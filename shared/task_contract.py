from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_CONTRACT_PATH = Path(__file__).resolve().parents[1] / 'contracts' / 'task_contracts.json'


def load_task_contracts() -> dict[str, Any]:
    return json.loads(_CONTRACT_PATH.read_text(encoding='utf-8'))


def get_task_contract(job_type: str) -> dict[str, Any] | None:
    return dict(load_task_contracts().get('job_types', {}).get(job_type) or {}) or None


def validate_task_contract(job_type: str, provided_inputs: dict[str, Any], requested_action: str | None = None) -> list[str]:
    contract = get_task_contract(job_type)
    if contract is None:
        return [f'unknown job_type: {job_type}']

    errors: list[str] = []
    for key in contract.get('required_inputs', []):
        value = provided_inputs.get(key)
        if value is None or value == '' or value == []:
            errors.append(f'missing required input: {key}')
    if requested_action is not None and requested_action not in contract.get('allowed_next_actions', []):
        errors.append(f'action not allowed for {job_type}: {requested_action}')
    return errors


def allowed_tools_for(job_type: str) -> list[str]:
    contract = get_task_contract(job_type)
    return list(contract.get('allowed_tools', [])) if contract else []


def allowed_actions_for(job_type: str) -> list[str]:
    contract = get_task_contract(job_type)
    return list(contract.get('allowed_next_actions', [])) if contract else []
