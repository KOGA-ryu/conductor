from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .task_record import update_task_record, validate_task_record


class TaskStore:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.base_dir = self.root / '.workstate'
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir = self.base_dir / 'artifacts'
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, task_id: str) -> Path:
        return self.base_dir / f'{task_id}.json'

    def save(self, record: dict[str, Any]) -> Path:
        errors = validate_task_record(record)
        if errors:
            raise ValueError('; '.join(errors))
        path = self.path_for(str(record['task_id']))
        path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding='utf-8')
        return path

    def load(self, task_id: str) -> dict[str, Any]:
        path = self.path_for(task_id)
        if not path.exists():
            raise FileNotFoundError(f'task not found: {task_id}')
        return json.loads(path.read_text(encoding='utf-8'))

    def update(self, task_id: str, **updates: Any) -> dict[str, Any]:
        record = self.load(task_id)
        merged = update_task_record(record, **updates)
        self.save(merged)
        return merged

    def write_artifact(self, artifact_name: str, payload: dict[str, Any]) -> Path:
        path = self.artifacts_dir / artifact_name
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding='utf-8')
        return path
