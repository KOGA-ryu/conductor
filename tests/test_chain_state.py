from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from conductor.derive.chain_state import build_chain_state
from conductor.ingest.chain_loader import load_chain_artifact


class ChainStateTests(unittest.TestCase):
    def test_recommended_chain_loads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chain_dir = root / '.benchchain'
            chain_dir.mkdir(parents=True, exist_ok=True)
            (chain_dir / 'chain-abc.json').write_text(
                json.dumps(
                    {
                        'chain_id': 'chain-abc',
                        'diff_id': 'feature_x_vs_main',
                        'review_target': 'engine/scanner_engine.py',
                        'recommended_bluebench_action': 'run_bluebench_compare',
                        'status': 'recommended',
                    }
                ),
                encoding='utf-8',
            )
            artifact = load_chain_artifact(root, 'chain-abc')
            state = build_chain_state(chain_id='chain-abc', packets=[], chain_artifacts=[artifact])
        self.assertEqual(state['current_state'], 'recommended')

    def test_verified_chain_loads(self) -> None:
        chain = {
            'chain_id': 'chain-abc',
            'review_target': 'engine/scanner_engine.py',
            'recommended_bluebench_action': 'run_bluebench_compare',
            'runtime_result': {'runtime_delta_ms': -12.0, 'verdict': 'confirmed'},
            'status': 'verified',
        }
        state = build_chain_state(chain_id='chain-abc', packets=[], chain_artifacts=[chain])
        self.assertEqual(state['current_state'], 'verified')
        self.assertTrue(state['has_verified_runtime'])

    def test_missing_chain_state_is_classified_clearly(self) -> None:
        state = build_chain_state(chain_id='chain-abc', packets=[], chain_artifacts=[])
        self.assertEqual(state['current_state'], 'missing')

    def test_conflicting_chain_artifacts_are_detected(self) -> None:
        state = build_chain_state(
            chain_id='chain-abc',
            packets=[],
            chain_artifacts=[
                {'chain_id': 'chain-abc', 'review_target': 'engine/scanner_engine.py', 'recommended_bluebench_action': 'run_bluebench_compare', 'status': 'recommended'},
                {'chain_id': 'chain-abc', 'review_target': 'core/runtime.py', 'recommended_bluebench_action': 'run_bluebench_compare', 'status': 'recommended'},
            ],
        )
        self.assertIn('conflicting review_target values', state['conflicts'])

    def test_conflicting_packet_and_artifact_state_is_detected(self) -> None:
        state = build_chain_state(
            chain_id='chain-abc',
            packets=[
                {
                    'packet_type': 'benchmark_recommendation',
                    'review_target': 'engine/scanner_engine.py',
                }
            ],
            chain_artifacts=[
                {'chain_id': 'chain-abc', 'review_target': 'core/runtime.py', 'recommended_bluebench_action': 'run_bluebench_compare', 'status': 'recommended'},
            ],
        )
        self.assertIn('conflicting packet and chain target values', state['conflicts'])

    def test_artifact_missing_required_fields_is_reported(self) -> None:
        state = build_chain_state(
            chain_id='chain-abc',
            packets=[],
            chain_artifacts=[{'chain_id': 'chain-abc', 'status': 'recommended'}],
        )
        self.assertTrue(any('missing review_target' in item for item in state['missing']))


if __name__ == '__main__':
    unittest.main()
