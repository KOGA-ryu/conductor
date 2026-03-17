from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_chain_artifact(project_root: str | Path, chain_id: str) -> dict[str, Any]:
    path = Path(project_root).expanduser().resolve() / ".benchchain" / f"{chain_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"chain artifact not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("chain artifact must be a JSON object")
    return payload


def load_chain_artifacts(project_root: str | Path, chain_id: str) -> list[dict[str, Any]]:
    root = Path(project_root).expanduser().resolve() / ".benchchain"
    if not root.is_dir():
        return []
    artifacts: list[dict[str, Any]] = []
    for path in sorted(root.glob(f"{chain_id}*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            artifacts.append(payload)
    return artifacts
