from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_VOCAB_PATH = Path(__file__).resolve().parents[1] / 'contracts' / 'packet_vocabulary.json'
_VOCAB = json.loads(_VOCAB_PATH.read_text(encoding='utf-8'))
_ALLOWED_STATUSES = set(_VOCAB['statuses'])
_ALLOWED_ACTIONS = set(_VOCAB['actions'])
_REQUIRED_HEADERS = tuple(_VOCAB['required_headers'])
_REQUIRED_TARGET_KEYS = tuple(_VOCAB['target_schema']['required_keys'])


def validate_packet_headers(packet: dict[str, Any]) -> list[str]:
    return [f"missing required header: {key}" for key in _REQUIRED_HEADERS if key not in packet]


def validate_status(packet: dict[str, Any]) -> list[str]:
    status = packet.get('status')
    if status is None:
        return []
    if str(status) not in _ALLOWED_STATUSES:
        return [f"invalid status: {status}"]
    return []


def validate_actions(packet: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    next_action = packet.get('next_action')
    if next_action is not None and str(next_action) not in _ALLOWED_ACTIONS:
        errors.append(f"invalid action: {next_action}")
    return errors


def validate_targets(packet: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    target = packet.get('target')
    if target is not None:
        if not isinstance(target, dict):
            errors.append('target must be an object')
        else:
            for key in _REQUIRED_TARGET_KEYS:
                if key not in target:
                    errors.append(f"target missing key: {key}")
    targets = packet.get('targets')
    if targets is not None:
        if not isinstance(targets, list):
            errors.append('targets must be a list')
        else:
            for index, item in enumerate(targets):
                if not isinstance(item, dict):
                    errors.append(f"targets[{index}] must be an object")
                    continue
                for key in _REQUIRED_TARGET_KEYS:
                    if key not in item:
                        errors.append(f"targets[{index}] missing key: {key}")
    return errors


def validate_packet(packet: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    errors.extend(validate_packet_headers(packet))
    errors.extend(validate_status(packet))
    errors.extend(validate_actions(packet))
    errors.extend(validate_targets(packet))
    return errors
