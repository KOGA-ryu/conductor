from __future__ import annotations

import unittest

from conductor.derive.stop_rules import evaluate_stop_rules


class StopRuleTests(unittest.TestCase):
    def test_already_verified_without_new_evidence_stops(self) -> None:
        state = {
            "packet_types": [],
            "current_state": "verified",
            "conflicts": [],
            "missing": [],
            "has_verified_runtime": True,
        }
        result = evaluate_stop_rules(state)
        self.assertEqual(result["status"], "stop")
        self.assertIn('runtime verdict already verified', result['reason'][0])

    def test_trying_to_continue_past_verified_stop_point_stops(self) -> None:
        state = {
            "packet_types": ["benchmark_recommendation"],
            "current_state": "verified",
            "conflicts": [],
            "missing": [],
            "has_verified_runtime": True,
        }
        result = evaluate_stop_rules(state, packets=[{'packet_type': 'benchmark_recommendation', 'review_target': 'engine/scanner_engine.py'}])
        self.assertEqual(result["status"], "stop")

    def test_missing_required_packet_fields_blocks(self) -> None:
        state = {
            "packet_types": ["benchmark_recommendation"],
            "current_state": "packet_only",
            "conflicts": [],
            "missing": ["benchmark packet missing review_target"],
            "has_verified_runtime": False,
        }
        result = evaluate_stop_rules(state)
        self.assertEqual(result["status"], "blocked")

    def test_no_canonical_target_blocks(self) -> None:
        state = {
            "packet_types": ["benchmark_recommendation"],
            "current_state": "packet_only",
            "conflicts": [],
            "missing": [],
            "has_verified_runtime": False,
        }
        result = evaluate_stop_rules(state, packets=[{'packet_type': 'benchmark_recommendation', 'review_target': ''}])
        self.assertEqual(result["status"], "blocked")
        self.assertIn('canonical target', result['reason'][0])

    def test_conflicting_chain_artifacts_block(self) -> None:
        state = {
            "packet_types": [],
            "current_state": "recommended",
            "conflicts": ["conflicting review_target values"],
            "missing": [],
            "has_verified_runtime": False,
        }
        result = evaluate_stop_rules(state)
        self.assertEqual(result["status"], "blocked")

    def test_invalid_supporting_test_packet_blocks(self) -> None:
        state = {
            "packet_types": ["test_recommendation"],
            "current_state": "packet_only",
            "conflicts": [],
            "missing": [],
            "has_verified_runtime": False,
        }
        result = evaluate_stop_rules(state, packets=[{'packet_type': 'test_recommendation', 'recommended_tests': []}])
        self.assertEqual(result["status"], "blocked")


if __name__ == '__main__':
    unittest.main()
