from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from conductor.ingest.chain_loader import load_chain_artifact, load_chain_artifacts


class ChainLoaderTests(unittest.TestCase):
    def test_recommended_chain_loads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_artifact(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            })
            artifact = load_chain_artifact(root, 'chain-abc')
        self.assertEqual(artifact['status'], 'recommended')

    def test_verified_chain_loads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_artifact(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'bluebench_run_id': 'run-1',
                'runtime_result': {'runtime_delta_ms': -10.0, 'verdict': 'confirmed'},
                'status': 'verified',
            })
            artifact = load_chain_artifact(root, 'chain-abc')
        self.assertEqual(artifact['status'], 'verified')

    def test_missing_chain_fails_clearly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(FileNotFoundError, 'chain artifact not found'):
                load_chain_artifact(Path(tmp), 'missing-chain')

    def test_multiple_chain_artifacts_load_for_conflict_inspection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_artifact(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            })
            _write_artifact(root, 'chain-abc.extra', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'core/runtime.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            })
            artifacts = load_chain_artifacts(root, 'chain-abc')
        self.assertEqual(len(artifacts), 2)


def _write_artifact(root: Path, name: str, payload: dict[str, object]) -> None:
    path = root / '.benchchain' / f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
