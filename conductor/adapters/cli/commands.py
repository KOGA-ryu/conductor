from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from conductor.adapters.codex.next_step_packet import build_next_step_packet
from conductor.derive.chain_state import build_chain_state
from conductor.ingest.chain_loader import load_chain_artifact, load_chain_artifacts
from conductor.ingest.packet_loader import load_packet


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Conductor CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    next_step_parser = subparsers.add_parser("next-step", help="Emit the next valid workflow step.")
    next_step_parser.add_argument("--chain-id")
    next_step_parser.add_argument("--project-root", default=str(Path.cwd()))
    next_step_parser.add_argument("--packet")

    chain_state_parser = subparsers.add_parser("chain-state", help="Show compact chain state.")
    chain_state_parser.add_argument("--chain-id", required=True)
    chain_state_parser.add_argument("--project-root", default=str(Path.cwd()))
    return parser


def main(argv: list[str] | None = None, *, stdout: TextIO | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output = stdout or sys.stdout

    if args.command == "next-step":
        if args.packet:
            try:
                packet = load_packet(Path(args.packet))
            except (ValueError, OSError, json.JSONDecodeError) as exc:
                output.write(str(exc) + "\n")
                return 2
            chain_id = str(args.chain_id or packet.get("chain_id") or "")
            if not chain_id:
                output.write("missing chain_id for next-step\n")
                return 2
            chain_artifacts = load_chain_artifacts(Path(args.project_root), chain_id)
            payload = build_next_step_packet(chain_id=chain_id, packets=[packet], chain_artifacts=chain_artifacts)
            output.write(json.dumps({"formatted_summary": _format_next_step(payload), "next_step_packet": payload}, indent=2, sort_keys=True) + "\n")
            return 0
        if args.chain_id:
            chain_artifacts = load_chain_artifacts(Path(args.project_root), str(args.chain_id))
            payload = build_next_step_packet(chain_id=str(args.chain_id), packets=[], chain_artifacts=chain_artifacts)
            output.write(json.dumps({"formatted_summary": _format_next_step(payload), "next_step_packet": payload}, indent=2, sort_keys=True) + "\n")
            return 0
        output.write("one of --packet or --chain-id is required\n")
        return 2

    if args.command == "chain-state":
        try:
            artifact = load_chain_artifact(Path(args.project_root), str(args.chain_id))
        except FileNotFoundError as exc:
            output.write(str(exc) + "\n")
            return 2
        payload = build_chain_state(chain_id=str(args.chain_id), packets=[], chain_artifacts=[artifact])
        output.write(json.dumps({"formatted_summary": _format_chain_state(payload), "chain_state": payload}, indent=2, sort_keys=True) + "\n")
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


def _format_next_step(packet: dict[str, object]) -> list[str]:
    lines = [
        "Conductor Next Step",
        f"Chain ID: {packet.get('chain_id', '')}",
        f"Status: {packet.get('status', '')}",
        f"Next Action: {packet.get('next_action', '')}",
        f"Target: {dict(packet.get('target') or {}).get('path', '') or '-'}",
        "Reason:",
    ]
    lines.extend(f"- {item}" for item in list(packet.get("reason") or [])[:2])
    lines.append("Constraints:")
    lines.extend(f"- {item}" for item in list(packet.get("constraints") or [])[:2])
    lines.append(f"Confidence: {packet.get('confidence', '')}")
    return lines[:10]


def _format_chain_state(state: dict[str, object]) -> list[str]:
    lines = [
        "Conductor Chain State",
        f"Chain ID: {state.get('chain_id', '')}",
        f"Current State: {state.get('current_state', '')}",
        "Artifacts Present:",
    ]
    lines.extend(f"- {item}" for item in list(state.get("artifacts_present") or [])[:3])
    lines.append("Missing:")
    missing = list(state.get("missing") or [])
    if missing:
        lines.extend(f"- {item}" for item in missing[:3])
    else:
        lines.append("- none")
    return lines[:10]


if __name__ == "__main__":
    raise SystemExit(main())
