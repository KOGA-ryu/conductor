from __future__ import annotations

import unittest

from conductor.derive.next_step import build_next_step


class NextStepTests(unittest.TestCase):
    def test_benchmark_recommendation_without_verified_result_runs_compare(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'benchmark_recommendation',
            'tool': 'deltabench',
            'diff_id': 'feature_x_vs_main',
            'chain_id': 'chain-abc',
            'review_target': 'engine/scanner_engine.py',
            'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
            'confidence': 'high',
        }
        result = build_next_step(chain_id='chain-abc', packets=[packet], chain_artifacts=[])
        self.assertEqual(result['status'], 'recommended')
        self.assertEqual(result['next_action'], 'run_bluebench_compare')
        self.assertEqual(result['target']['path'], 'engine/scanner_engine.py')

    def test_test_recommendation_without_verified_result_runs_test_chain(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'test_recommendation',
            'tool': 'deltabench',
            'chain_id': 'chain-abc',
            'diff_id': 'feature_x_vs_main',
            'recommended_tests': [{'target': 'tests/test_scanner_engine.py', 'target_ref': {'type': 'file', 'path': 'tests/test_scanner_engine.py'}}],
            'status': 'recommended',
        }
        result = build_next_step(chain_id='chain-abc', packets=[packet], chain_artifacts=[])
        self.assertEqual(result['status'], 'recommended')
        self.assertEqual(result['next_action'], 'run_test_chain')

    def test_review_packet_only_inspects_review_target(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'review_packet',
            'tool': 'deltabench',
            'primary_risk_targets': [{'path': 'engine/scanner_engine.py'}],
            'confidence': 'medium',
        }
        result = build_next_step(chain_id='chain-abc', packets=[packet], chain_artifacts=[])
        self.assertEqual(result['next_action'], 'inspect_review_target')
        self.assertEqual(result['status'], 'recommended')

    def test_verified_chain_stops(self) -> None:
        chain = {
            'chain_id': 'chain-abc',
            'review_target': 'engine/scanner_engine.py',
            'recommended_bluebench_action': 'run_bluebench_compare',
            'bluebench_run_id': 'run-1',
            'runtime_result': {'runtime_delta_ms': -10.0, 'verdict': 'confirmed'},
            'status': 'verified',
        }
        result = build_next_step(chain_id='chain-abc', packets=[], chain_artifacts=[chain])
        self.assertEqual(result['status'], 'stop')
        self.assertEqual(result['next_action'], 'stop_with_reason')

    def test_invalid_packet_or_missing_target_blocks(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'benchmark_recommendation',
            'tool': 'deltabench',
            'chain_id': 'chain-abc',
            'diff_id': 'feature_x_vs_main',
            'targets': [],
            'confidence': 'medium',
        }
        result = build_next_step(chain_id='chain-abc', packets=[packet], chain_artifacts=[])
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['next_action'], 'stop_with_reason')


if __name__ == '__main__':
    unittest.main()
