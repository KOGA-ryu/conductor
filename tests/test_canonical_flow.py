from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from conductor.adapters.codex.next_step_packet import build_next_step_packet
from conductor.derive.chain_state import build_chain_state
from conductor.ingest.chain_loader import load_chain_artifacts
from conductor.ingest.packet_loader import load_packet


class CanonicalFlowTests(unittest.TestCase):
    def test_benchmark_chain_progresses_from_recommended_to_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chain_id = 'chain-abc'
            packet_path = root / 'benchmark_packet.json'
            packet_path.write_text(json.dumps({
                'schema_version': '1',
                'packet_type': 'benchmark_recommendation',
                'tool': 'deltabench',
                'diff_id': 'feature_x_vs_main',
                'chain_id': chain_id,
                'review_target': 'engine/scanner_engine.py',
                'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
                'confidence': 'high',
            }), encoding='utf-8')
            _write_artifact(root, chain_id, {
                'chain_id': chain_id,
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            })

            packet = load_packet(packet_path)
            artifacts = load_chain_artifacts(root, chain_id)
            first = build_next_step_packet(chain_id=chain_id, packets=[packet], chain_artifacts=artifacts)
            self.assertEqual(first['chain_id'], chain_id)
            self.assertEqual(first['status'], 'recommended')
            self.assertEqual(first['next_action'], 'run_bluebench_compare')

            _write_artifact(root, chain_id, {
                'chain_id': chain_id,
                'diff_id': 'feature_x_vs_main',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'bluebench_run_id': 'run-1',
                'runtime_result': {'runtime_delta_ms': -10.0, 'verdict': 'confirmed'},
                'status': 'verified',
            })
            artifacts = load_chain_artifacts(root, chain_id)
            state = build_chain_state(chain_id=chain_id, packets=[packet], chain_artifacts=artifacts)
            second = build_next_step_packet(chain_id=chain_id, packets=[packet], chain_artifacts=artifacts)

        self.assertEqual(state['current_state'], 'verified')
        self.assertEqual(second['chain_id'], chain_id)
        self.assertEqual(second['status'], 'stop')
        self.assertEqual(second['next_action'], 'stop_with_reason')


def _write_artifact(root: Path, chain_id: str, payload: dict[str, object]) -> None:
    path = root / '.benchchain' / f'{chain_id}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
