from __future__ import annotations

from typing import Any

from shared.task_contract import validate_task_contract


def map_job_type(*, packets: list[dict[str, Any]] | None = None, chain_artifacts: list[dict[str, Any]] | None = None) -> str | None:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    chain_artifacts = [dict(item) for item in list(chain_artifacts or []) if isinstance(item, dict)]

    if _first_packet(packets, 'benchmark_recommendation') is not None:
        return 'investigate_regression'
    if any(str(item.get('chain_type') or '') == 'test' for item in chain_artifacts) or _first_packet(packets, 'test_recommendation') is not None:
        return 'validate_tests'
    if _first_packet(packets, 'review_packet') is not None:
        return 'review_diff'
    if _first_packet(packets, 'action_packet') is not None:
        return 'enrich_hotspot_context'
    return None


def contract_inputs_for(
    job_type: str,
    *,
    chain_id: str,
    packets: list[dict[str, Any]] | None = None,
    chain_artifacts: list[dict[str, Any]] | None = None,
    next_packet: dict[str, Any] | None = None,
) -> dict[str, Any]:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    chain_artifacts = [dict(item) for item in list(chain_artifacts or []) if isinstance(item, dict)]
    next_packet = dict(next_packet or {})

    target = _target_from_next_packet(next_packet) or _target_from_packets(packets) or _target_from_artifacts(chain_artifacts)
    diff_id = _diff_id_from_packets(packets) or _diff_id_from_artifacts(chain_artifacts)

    inputs: dict[str, Any] = {'chain_id': chain_id, 'target': target, 'diff_id': diff_id}
    return {key: value for key, value in inputs.items() if value not in (None, '', [])}


def validate_next_step_contract(
    next_packet: dict[str, Any],
    *,
    chain_id: str,
    packets: list[dict[str, Any]] | None = None,
    chain_artifacts: list[dict[str, Any]] | None = None,
) -> list[str]:
    job_type = str(next_packet.get('job_type') or '')
    if not job_type:
        return []
    provided_inputs = contract_inputs_for(
        job_type,
        chain_id=chain_id,
        packets=packets,
        chain_artifacts=chain_artifacts,
        next_packet=next_packet,
    )
    return validate_task_contract(job_type, provided_inputs, requested_action=str(next_packet.get('next_action') or ''))


def _first_packet(packets: list[dict[str, Any]], packet_type: str) -> dict[str, Any] | None:
    for packet in packets:
        if str(packet.get('packet_type') or '') == packet_type:
            return packet
    return None


def _target_from_next_packet(packet: dict[str, Any]) -> str:
    target = packet.get('target')
    if isinstance(target, dict):
        return str(target.get('path') or '')
    return ''


def _target_from_packets(packets: list[dict[str, Any]]) -> str:
    for packet in packets:
        packet_type = str(packet.get('packet_type') or '')
        if packet_type == 'benchmark_recommendation' and packet.get('review_target'):
            return str(packet.get('review_target') or '')
        if packet_type == 'review_packet':
            targets = [dict(item) for item in list(packet.get('primary_risk_targets') or []) if isinstance(item, dict)]
            if targets:
                return str(targets[0].get('path') or '')
        if packet_type == 'test_recommendation':
            tests = [dict(item) for item in list(packet.get('recommended_tests') or []) if isinstance(item, dict)]
            if tests:
                return str(tests[0].get('target') or '')
        if packet_type == 'action_packet':
            target = packet.get('primary_target')
            if isinstance(target, dict):
                return str(target.get('path') or '')
    return ''


def _target_from_artifacts(chain_artifacts: list[dict[str, Any]]) -> str:
    for artifact in chain_artifacts:
        if artifact.get('review_target'):
            return str(artifact.get('review_target') or '')
    return ''


def _diff_id_from_packets(packets: list[dict[str, Any]]) -> str:
    for packet in packets:
        if packet.get('diff_id'):
            return str(packet.get('diff_id') or '')
    return ''


def _diff_id_from_artifacts(chain_artifacts: list[dict[str, Any]]) -> str:
    for artifact in chain_artifacts:
        if artifact.get('diff_id'):
            return str(artifact.get('diff_id') or '')
    return ''
