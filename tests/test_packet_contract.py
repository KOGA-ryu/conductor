from __future__ import annotations

import json
import unittest

from conductor.adapters.codex.next_step_packet import build_next_step_packet
from shared.packet_contract import validate_actions, validate_packet, validate_packet_headers, validate_status, validate_targets


class SharedPacketContractTests(unittest.TestCase):
    def test_valid_packet_passes(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'next_step',
            'tool': 'conductor',
            'chain_id': 'chain-abc',
            'status': 'blocked',
            'next_action': 'stop_with_reason',
            'target': {'type': 'file', 'path': 'engine/scanner_engine.py'},
        }
        self.assertEqual(validate_packet(packet), [])

    def test_invalid_status_fails(self) -> None:
        packet = {'schema_version': '1', 'packet_type': 'next_step', 'tool': 'conductor', 'status': 'continue'}
        self.assertTrue(validate_status(packet))

    def test_invalid_action_fails(self) -> None:
        packet = {'schema_version': '1', 'packet_type': 'next_step', 'tool': 'conductor', 'next_action': 'launch_magic'}
        self.assertTrue(validate_actions(packet))

    def test_invalid_target_shape_fails(self) -> None:
        packet = {'schema_version': '1', 'packet_type': 'next_step', 'tool': 'conductor', 'target': {'path': 'engine/scanner_engine.py'}}
        self.assertTrue(validate_targets(packet))

    def test_missing_required_headers_fail(self) -> None:
        packet = {'packet_type': 'next_step'}
        self.assertTrue(validate_packet_headers(packet))

    def test_extra_fields_are_allowed(self) -> None:
        packet = {
            'schema_version': '1',
            'packet_type': 'next_step',
            'tool': 'conductor',
            'status': 'stop',
            'next_action': 'stop_with_reason',
            'extra': {'note': 'ok'},
        }
        self.assertEqual(validate_packet(packet), [])

    def test_next_step_packet_contains_required_contract_fields(self) -> None:
        packet = build_next_step_packet(
            chain_id='chain-abc',
            packets=[
                {
                    'schema_version': '1',
                    'packet_type': 'benchmark_recommendation',
                    'tool': 'deltabench',
                    'diff_id': 'feature_x_vs_main',
                    'chain_id': 'chain-abc',
                    'review_target': 'engine/scanner_engine.py',
                    'targets': [{'type': 'file', 'path': 'engine/scanner_engine.py'}],
                    'confidence': 'high',
                }
            ],
            chain_artifacts=[],
        )
        for key in ('schema_version', 'packet_type', 'tool', 'chain_id', 'status', 'next_action', 'reason', 'constraints', 'confidence'):
            self.assertIn(key, packet)
        self.assertEqual(packet['target'], {'type': 'file', 'path': 'engine/scanner_engine.py'})
        self.assertEqual(packet['validation_errors'], [])

    def test_next_step_packet_stays_compact(self) -> None:
        packet = build_next_step_packet(
            chain_id='chain-abc',
            packets=[],
            chain_artifacts=[],
        )
        self.assertLess(len(json.dumps(packet, sort_keys=True).encode('utf-8')), 1200)
        self.assertNotIn('narrative', packet)
        self.assertNotIn('full_report_text', packet)


if __name__ == '__main__':
    unittest.main()
