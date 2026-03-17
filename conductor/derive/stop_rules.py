from __future__ import annotations

from typing import Any


def evaluate_stop_rules(chain_state: dict[str, Any], packets: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    packet_types = set(chain_state.get("packet_types") or [])
    conflicts = list(chain_state.get("conflicts") or [])
    missing = list(chain_state.get("missing") or [])

    if conflicts:
        return {
            "status": "blocked",
            "reason": conflicts[:2],
            "constraints": ["repair conflicting chain artifacts before continuing"],
            "confidence": "high",
        }
    if any("missing" in item for item in missing if "chain" in item or "packet" in item):
        return {
            "status": "blocked",
            "reason": missing[:2],
            "constraints": ["repair packet before continuing"],
            "confidence": "high",
        }

    for packet in packets:
        packet_type = str(packet.get("packet_type") or "")
        if packet_type == "benchmark_recommendation" and not str(packet.get("review_target") or ""):
            return {
                "status": "blocked",
                "reason": ["benchmark recommendation packet missing canonical target"],
                "constraints": ["repair packet before continuing"],
                "confidence": "high",
            }
        if packet_type == "test_recommendation" and not list(packet.get("recommended_tests") or []):
            return {
                "status": "blocked",
                "reason": ["test recommendation packet missing recommended tests"],
                "constraints": ["repair packet before continuing"],
                "confidence": "high",
            }

    if chain_state.get("current_state") == "verified" and not any(packet_type in {"benchmark_recommendation", "test_recommendation", "review_packet"} for packet_type in packet_types):
        return {
            "status": "stop",
            "reason": ["runtime verdict already verified", "no stronger follow-up justified"],
            "constraints": ["do not continue chain without new evidence"],
            "confidence": "high",
        }
    if chain_state.get("current_state") == "verified" and chain_state.get("has_verified_runtime"):
        return {
            "status": "stop",
            "reason": ["runtime verdict already verified", "no stronger follow-up justified"],
            "constraints": ["do not continue chain without new evidence"],
            "confidence": "high",
        }
    return None
