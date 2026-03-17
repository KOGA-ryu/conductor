from __future__ import annotations

import unittest

from conductor.adapters.codex.next_step_packet import build_next_step_packet
from conductor.derive.task_contracts import map_job_type


class TaskContractMappingTests(unittest.TestCase):
    def test_benchmark_state_maps_to_investigate_regression(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'benchmark_recommendation',
            'tool': 'deltabench',
            'diff_id': 'feature_x_vs_main',
            'chain_id': 'chain-abc',
            'review_target': 'engine/scanner_engine.py',
            'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
            'confidence': 'high',
        }]
        self.assertEqual(map_job_type(packets=packets, chain_artifacts=[]), 'investigate_regression')

    def test_review_packet_maps_to_review_diff(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'review_packet',
            'tool': 'deltabench',
            'primary_risk_targets': [{'path': 'engine/scanner_engine.py'}],
            'confidence': 'medium',
        }]
        self.assertEqual(map_job_type(packets=packets, chain_artifacts=[]), 'review_diff')

    def test_test_recommendation_maps_to_validate_tests(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'test_recommendation',
            'tool': 'deltabench',
            'chain_id': 'chain-abc',
            'diff_id': 'feature_x_vs_main',
            'recommended_tests': [{'target': 'tests/test_scanner_engine.py', 'target_ref': {'type': 'file', 'path': 'tests/test_scanner_engine.py'}}],
            'status': 'recommended',
        }]
        self.assertEqual(map_job_type(packets=packets, chain_artifacts=[]), 'validate_tests')

    def test_action_packet_maps_to_enrich_hotspot_context(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'action_packet',
            'run_id': 'run-b',
            'primary_target': {'type': 'file', 'path': 'app/main.py'},
            'recommended_actions': [],
        }]
        self.assertEqual(map_job_type(packets=packets, chain_artifacts=[]), 'enrich_hotspot_context')

    def test_next_step_action_is_allowed_by_mapped_contract(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'benchmark_recommendation',
            'tool': 'deltabench',
            'diff_id': 'feature_x_vs_main',
            'chain_id': 'chain-abc',
            'review_target': 'engine/scanner_engine.py',
            'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
            'confidence': 'high',
        }]
        packet = build_next_step_packet(chain_id='chain-abc', packets=packets, chain_artifacts=[])
        self.assertEqual(packet['job_type'], 'investigate_regression')
        self.assertNotIn('contract_validation_errors', packet)

    def test_blocked_case_still_respects_contract(self) -> None:
        packets = [{
            'schema_version': '1',
            'packet_type': 'action_packet',
            'run_id': 'run-b',
            'primary_target': {'type': 'file', 'path': 'app/main.py'},
            'recommended_actions': [],
        }]
        packet = build_next_step_packet(chain_id='chain-abc', packets=packets, chain_artifacts=[{'chain_id': 'chain-abc', 'review_target': 'other.py', 'recommended_bluebench_action': 'run_bluebench_compare', 'status': 'recommended'}])
        self.assertEqual(packet['next_action'], 'stop_with_reason')
        self.assertNotIn('contract_validation_errors', packet)


if __name__ == '__main__':
    unittest.main()
