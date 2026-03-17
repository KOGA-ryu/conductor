from __future__ import annotations

from typing import Any

from shared.packet_contract import validate_packet

from .chain_state import build_chain_state
from .stop_rules import evaluate_stop_rules
from .task_contracts import map_job_type, validate_next_step_contract


def build_next_step(*, chain_id: str, packets: list[dict[str, Any]] | None = None, chain_artifacts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    chain_artifacts = [dict(item) for item in list(chain_artifacts or []) if isinstance(item, dict)]
    chain_state = build_chain_state(chain_id=chain_id, packets=packets, chain_artifacts=chain_artifacts)
    stop = evaluate_stop_rules(chain_state, packets=packets)
    if stop is not None:
        return _finalize(
            {
                'schema_version': '1',
                'packet_type': 'next_step',
                'tool': 'conductor',
                'chain_id': chain_id,
                'status': stop['status'],
                'next_action': 'stop_with_reason',
                'target': _target_object(_canonical_target(packets, chain_artifacts)),
                'reason': stop['reason'],
                'constraints': stop['constraints'],
                'confidence': stop['confidence'],
            }, packets=packets, chain_artifacts=chain_artifacts
        )

    benchmark_packet = _first_packet(packets, 'benchmark_recommendation')
    test_packet = _first_packet(packets, 'test_recommendation')
    review_packet = _first_packet(packets, 'review_packet')

    if benchmark_packet is not None and not chain_state.get('has_verified_runtime'):
        target = str(benchmark_packet.get('review_target') or _target_from_targets(benchmark_packet))
        return _finalize(
            {
                'schema_version': '1',
                'packet_type': 'next_step',
                'tool': 'conductor',
                'chain_id': chain_id,
                'status': 'recommended',
                'next_action': 'run_bluebench_compare',
                'target': _target_object(target),
                'reason': ['runtime-relevant diff target exists', 'no verified runtime result attached'],
                'constraints': ['use existing chain_id', 'do not infer runtime verdict before compare'],
                'confidence': 'high' if target else 'medium',
            }, packets=packets, chain_artifacts=chain_artifacts
        )

    if test_packet is not None and not chain_state.get('has_verified_test'):
        target = _first_test_target(test_packet)
        return _finalize(
            {
                'schema_version': '1',
                'packet_type': 'next_step',
                'tool': 'conductor',
                'chain_id': chain_id,
                'status': 'recommended',
                'next_action': 'run_test_chain',
                'target': _target_object(target),
                'reason': ['test recommendation exists', 'no verified test result attached'],
                'constraints': ['use existing chain_id', 'attach compact test report after execution'],
                'confidence': 'high' if target else 'medium',
            }, packets=packets, chain_artifacts=chain_artifacts
        )

    action_packet = _first_packet(packets, 'action_packet')

    if review_packet is not None:
        target = _first_review_target(review_packet)
        if not target:
            return _finalize(
                {
                    'schema_version': '1',
                    'packet_type': 'next_step',
                    'tool': 'conductor',
                    'chain_id': chain_id,
                    'status': 'blocked',
                    'next_action': 'stop_with_reason',
                    'target': _target_object(''),
                    'reason': ['review packet missing canonical target'],
                    'constraints': ['repair packet before continuing'],
                    'confidence': 'high',
                }, packets=packets, chain_artifacts=chain_artifacts
            )
        return _finalize(
            {
                'schema_version': '1',
                'packet_type': 'next_step',
                'tool': 'conductor',
                'chain_id': chain_id,
                'status': 'recommended',
                'next_action': 'inspect_review_target',
                'target': _target_object(target),
                'reason': ['review packet exists', 'no stronger runtime or test action is justified yet'],
                'constraints': ['inspect canonical review target before branching workflow'],
                'confidence': 'medium',
            }, packets=packets, chain_artifacts=chain_artifacts
        )

    return _finalize(
        {
            'schema_version': '1',
            'packet_type': 'next_step',
            'tool': 'conductor',
            'chain_id': chain_id,
            'status': 'blocked',
            'next_action': 'stop_with_reason',
            'target': _target_object(_canonical_target(packets, chain_artifacts)),
            'reason': ['no canonical packet available for next-step derivation'],
            'constraints': ['provide a canonical packet or chain artifact before continuing'],
            'confidence': 'high',
        }, packets=packets, chain_artifacts=chain_artifacts
    )


def _finalize(packet: dict[str, Any], *, packets: list[dict[str, Any]], chain_artifacts: list[dict[str, Any]]) -> dict[str, Any]:
    job_type = map_job_type(packets=packets, chain_artifacts=chain_artifacts)
    if job_type:
        packet['job_type'] = job_type
        contract_errors = validate_next_step_contract(packet, chain_id=str(packet.get('chain_id') or ''), packets=packets, chain_artifacts=chain_artifacts)
        if contract_errors:
            packet['contract_validation_errors'] = contract_errors
    packet['validation_errors'] = validate_packet(packet)
    return packet


def _target_object(path: str) -> dict[str, str]:
    return {'type': 'file', 'path': str(path or '')}


def _first_packet(packets: list[dict[str, Any]], packet_type: str) -> dict[str, Any] | None:
    for packet in packets:
        if str(packet.get('packet_type') or '') == packet_type:
            return packet
    return None


def _first_review_target(packet: dict[str, Any]) -> str:
    targets = [dict(item) for item in list(packet.get('primary_risk_targets') or []) if isinstance(item, dict)]
    return str((targets[0].get('path') if targets else '') or '')


def _target_from_targets(packet: dict[str, Any]) -> str:
    targets = [dict(item) for item in list(packet.get('targets') or []) if isinstance(item, dict)]
    return str((targets[0].get('path') if targets else '') or '')


def _target_from_action_packet(packet: dict[str, Any]) -> str:
    target = packet.get('primary_target')
    if isinstance(target, dict):
        return str(target.get('path') or '')
    return ''


def _first_test_target(packet: dict[str, Any]) -> str:
    tests = [dict(item) for item in list(packet.get('recommended_tests') or []) if isinstance(item, dict)]
    return str((tests[0].get('target') if tests else '') or '')


def _canonical_target(packets: list[dict[str, Any]], chain_artifacts: list[dict[str, Any]]) -> str:
    for packet in packets:
        if str(packet.get('packet_type') or '') == 'benchmark_recommendation' and packet.get('review_target'):
            return str(packet.get('review_target'))
        if str(packet.get('packet_type') or '') == 'review_packet':
            target = _first_review_target(packet)
            if target:
                return target
        if str(packet.get('packet_type') or '') == 'test_recommendation':
            target = _first_test_target(packet)
            if target:
                return target
    for artifact in chain_artifacts:
        if artifact.get('review_target'):
            return str(artifact.get('review_target'))
    return ''
