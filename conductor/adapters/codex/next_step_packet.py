from __future__ import annotations

from typing import Any

from conductor.derive.next_step import build_next_step


def build_next_step_packet(*, chain_id: str, packets: list[dict[str, Any]] | None = None, chain_artifacts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return build_next_step(chain_id=chain_id, packets=packets, chain_artifacts=chain_artifacts)
