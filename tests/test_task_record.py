from __future__ import annotations

import unittest

from workstate.task_record import create_task_record, validate_task_record


class TaskRecordTests(unittest.TestCase):
    def test_valid_minimal_task_record(self) -> None:
        record = create_task_record(
            task_id='scanner-opt-014',
            job_type='investigate_regression',
            status='blocked',
            goal='verify overlap scheduling',
            next_allowed_actions=['stop_with_reason'],
        )
        self.assertEqual(record['task_id'], 'scanner-opt-014')
        self.assertEqual(validate_task_record(record), [])

    def test_missing_required_fields_fail_clearly(self) -> None:
        errors = validate_task_record({'job_type': 'review_diff', 'status': 'recommended'})
        self.assertIn('missing required field: task_id', errors)
        self.assertIn('missing required field: goal', errors)

    def test_fact_separation_is_preserved(self) -> None:
        record = create_task_record(
            task_id='task-1',
            job_type='review_diff',
            status='recommended',
            goal='review the diff',
            verified_facts=['diff packet exists'],
            derived_facts=['review target ranked first'],
            inferred_facts=['likely safe if tests pass'],
            pending_items=['attach benchmark recommendation'],
            next_allowed_actions=['inspect_review_target'],
        )
        self.assertEqual(record['verified_facts'][0], 'diff packet exists')
        self.assertEqual(record['derived_facts'][0], 'review target ranked first')
        self.assertEqual(record['inferred_facts'][0], 'likely safe if tests pass')
        self.assertEqual(record['pending_items'][0], 'attach benchmark recommendation')

    def test_embedded_blob_fields_are_rejected(self) -> None:
        record = {
            'task_id': 'task-blob',
            'job_type': 'review_diff',
            'status': 'recommended',
            'goal': 'review diff',
            'next_allowed_actions': ['inspect_review_target'],
            'full_log': 'x' * 1000,
        }
        errors = validate_task_record(record)
        self.assertIn('forbidden blob field: full_log', errors)


if __name__ == '__main__':
    unittest.main()
