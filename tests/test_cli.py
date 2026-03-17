from __future__ import annotations

import json
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from conductor.adapters.cli.commands import main


class CliTests(unittest.TestCase):
    def test_next_step_by_chain_id_outputs_expected_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_artifact(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'verified',
                'runtime_result': {'runtime_delta_ms': -10.0, 'verdict': 'confirmed'},
            })
            stream = StringIO()
            exit_code = main(['next-step', '--chain-id', 'chain-abc', '--project-root', str(root)], stdout=stream)
        self.assertEqual(exit_code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload['next_step_packet']['status'], 'stop')
        self.assertEqual(payload['next_step_packet']['chain_id'], 'chain-abc')

    def test_next_step_by_packet_outputs_expected_action(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packet_path = root / 'packet.json'
            packet_path.write_text(json.dumps({
                'schema_version': '1',
                'packet_type': 'benchmark_recommendation',
                'tool': 'deltabench',
                'diff_id': 'feature_x_vs_main',
                'chain_id': 'chain-abc',
                'review_target': 'engine/scanner_engine.py',
                'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
                'confidence': 'high',
            }), encoding='utf-8')
            stream = StringIO()
            exit_code = main(['next-step', '--packet', str(packet_path), '--project-root', str(root)], stdout=stream)
        self.assertEqual(exit_code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload['next_step_packet']['next_action'], 'run_bluebench_compare')
        self.assertEqual(payload['next_step_packet']['chain_id'], 'chain-abc')

    def test_chain_state_outputs_expected_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_artifact(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            })
            stream = StringIO()
            exit_code = main(['chain-state', '--chain-id', 'chain-abc', '--project-root', str(root)], stdout=stream)
        self.assertEqual(exit_code, 0)
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload['chain_state']['chain_id'], 'chain-abc')
        self.assertEqual(payload['chain_state']['current_state'], 'recommended')

    def test_missing_chain_produces_clear_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stream = StringIO()
            exit_code = main(['chain-state', '--chain-id', 'missing', '--project-root', tmp], stdout=stream)
        self.assertEqual(exit_code, 2)
        self.assertIn('chain artifact not found', stream.getvalue())

    def test_invalid_packet_path_produces_clear_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stream = StringIO()
            exit_code = main(['next-step', '--packet', str(Path(tmp) / 'missing.json'), '--project-root', tmp], stdout=stream)
        self.assertEqual(exit_code, 2)
        self.assertIn('No such file or directory', stream.getvalue())


def _write_artifact(root: Path, chain_id: str, payload: dict[str, object]) -> None:
    path = root / '.benchchain' / f'{chain_id}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
