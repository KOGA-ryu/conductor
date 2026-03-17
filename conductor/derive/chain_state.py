from __future__ import annotations

from typing import Any


INVESTIGATION_REQUIRED_KEYS = {"chain_id", "review_target", "recommended_bluebench_action", "status"}
TEST_REQUIRED_KEYS = {"chain_id", "chain_type", "recommended_tests", "status"}


def build_chain_state(*, chain_id: str, packets: list[dict[str, Any]] | None = None, chain_artifacts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    chain_artifacts = [dict(item) for item in list(chain_artifacts or []) if isinstance(item, dict)]

    packet_types = sorted({str(packet.get("packet_type") or "") for packet in packets if packet.get("packet_type")})
    artifact_types = sorted({str(item.get("chain_type") or "investigation") for item in chain_artifacts})
    missing: list[str] = []
    conflicts: list[str] = []

    for artifact in chain_artifacts:
        if str(artifact.get("chain_type") or "investigation") == "test":
            for key in sorted(TEST_REQUIRED_KEYS - set(artifact.keys())):
                missing.append(f"test chain missing {key}")
        else:
            for key in sorted(INVESTIGATION_REQUIRED_KEYS - set(artifact.keys())):
                missing.append(f"investigation chain missing {key}")

    review_targets = {str(item.get("review_target") or "") for item in chain_artifacts if item.get("review_target")}
    if len(review_targets) > 1:
        conflicts.append("conflicting review_target values")

    packet_targets = {target for target in _packet_targets(packets) if target}
    if review_targets and packet_targets and review_targets.isdisjoint(packet_targets):
        conflicts.append("conflicting packet and chain target values")

    statuses = {str(item.get("status") or "") for item in chain_artifacts if item.get("status")}
    current_state = "missing"
    if "verified" in statuses:
        current_state = "verified"
    elif "recommended" in statuses:
        current_state = "recommended"
    elif packet_types:
        current_state = "packet_only"

    has_verified_runtime = any(bool((item.get("runtime_result") or {}).get("verdict")) for item in chain_artifacts)
    has_verified_test = any(str(item.get("chain_type") or "") == "test" and str(item.get("status") or "") == "verified" for item in chain_artifacts)
    if any(packet_type == "benchmark_recommendation" for packet_type in packet_types) and not chain_artifacts:
        missing.append("verified runtime result")
    if any(packet_type == "test_recommendation" for packet_type in packet_types) and not has_verified_test:
        missing.append("verified test result")

    return {
        "chain_id": chain_id,
        "current_state": current_state,
        "packet_types": packet_types,
        "artifact_types": artifact_types,
        "artifacts_present": _artifacts_present(packet_types, chain_artifacts),
        "missing": _dedupe(missing),
        "conflicts": _dedupe(conflicts),
        "has_verified_runtime": has_verified_runtime,
        "has_verified_test": has_verified_test,
    }


def _packet_targets(packets: list[dict[str, Any]]) -> list[str]:
    targets: list[str] = []
    for packet in packets:
        packet_type = str(packet.get('packet_type') or '')
        if packet_type == 'benchmark_recommendation' and packet.get('review_target'):
            targets.append(str(packet.get('review_target') or ''))
        elif packet_type == 'review_packet':
            primary_targets = [dict(item) for item in list(packet.get('primary_risk_targets') or []) if isinstance(item, dict)]
            if primary_targets:
                targets.append(str(primary_targets[0].get('path') or ''))
        elif packet_type == 'test_recommendation':
            recommended_tests = [dict(item) for item in list(packet.get('recommended_tests') or []) if isinstance(item, dict)]
            if recommended_tests:
                targets.append(str(recommended_tests[0].get('target') or ''))
    return targets


def _artifacts_present(packet_types: list[str], chain_artifacts: list[dict[str, Any]]) -> list[str]:
    present = [*packet_types]
    if chain_artifacts:
        present.append("chain_artifact")
    return sorted(set(item for item in present if item))


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
