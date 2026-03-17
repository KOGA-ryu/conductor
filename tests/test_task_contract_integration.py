from __future__ import annotations

import unittest

from workstate.task_record import attach_chain_artifact, attach_packet, create_task_record, validate_task_record


class TaskContractIntegrationTests(unittest.TestCase):
    def test_next_allowed_actions_align_with_contract_vocabulary(self) -> None:
        record = create_task_record(
            task_id='task-1',
            job_type='investigate_regression',
            status='recommended',
            goal='verify runtime issue',
            next_allowed_actions=['run_bluebench_compare'],
        )
        self.assertEqual(validate_task_record(record), [])

    def test_chain_id_linkage_is_preserved(self) -> None:
        record = create_task_record(
            task_id='task-1',
            job_type='investigate_regression',
            status='recommended',
            goal='verify runtime issue',
            next_allowed_actions=['run_bluebench_compare'],
        )
        updated = attach_chain_artifact(
            record,
            {
                'chain_id': 'chain-abc',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'status': 'recommended',
            },
            artifact_ref='chain-abc.json',
        )
        self.assertEqual(updated['chain_id'], 'chain-abc')
        self.assertIn('chain-abc.json', updated['evidence_refs'])
        self.assertIn('review target: engine/scanner_engine.py', updated['verified_facts'])

    def test_no_truth_recomputation_occurs(self) -> None:
        record = create_task_record(
            task_id='task-1',
            job_type='investigate_regression',
            status='recommended',
            goal='verify runtime issue',
            next_allowed_actions=['run_bluebench_compare'],
        )
        updated = attach_chain_artifact(
            record,
            {
                'chain_id': 'chain-abc',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'runtime_result': {'runtime_delta_ms': -5.0, 'verdict': 'confirmed'},
                'status': 'verified',
            },
            artifact_ref='chain-abc.json',
        )
        self.assertEqual(updated['status'], 'verified')
        self.assertIn('runtime verdict: confirmed', updated['verified_facts'])
        self.assertEqual(updated['derived_facts'], [])

    def test_next_step_packet_can_drive_next_allowed_actions(self) -> None:
        record = create_task_record(
            task_id='task-1',
            job_type='review_diff',
            status='recommended',
            goal='review the diff',
            next_allowed_actions=['inspect_review_target'],
        )
        updated = attach_packet(
            record,
            {
                'schema_version': '1',
                'packet_type': 'next_step',
                'tool': 'conductor',
                'chain_id': 'chain-abc',
                'status': 'recommended',
                'next_action': 'inspect_review_target',
                'target': {'type': 'file', 'path': 'engine/scanner_engine.py'},
                'reason': ['review packet exists'],
                'constraints': ['inspect canonical review target'],
                'confidence': 'medium',
            },
            artifact_ref='next_step.json',
        )
        self.assertEqual(updated['next_allowed_actions'], ['inspect_review_target'])
        self.assertIn('next_step.json', updated['evidence_refs'])


if __name__ == '__main__':
    unittest.main()
