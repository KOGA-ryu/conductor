from __future__ import annotations

import unittest

from workstate.task_record import create_task_record
from workstate.task_status import build_status_view, format_status_view


class TaskStatusTests(unittest.TestCase):
    def test_recommended_task_renders_correctly(self) -> None:
        record = create_task_record(
            task_id='task-rec',
            job_type='review_diff',
            status='recommended',
            goal='review the diff',
            verified_facts=['diff packet exists'],
            next_allowed_actions=['inspect_review_target'],
        )
        view = build_status_view(record)
        lines = format_status_view(view)
        self.assertIn('Status: recommended', lines)
        self.assertIn('- diff packet exists', lines)

    def test_blocked_task_renders_correctly(self) -> None:
        record = create_task_record(
            task_id='task-blocked',
            job_type='investigate_regression',
            status='blocked',
            goal='verify runtime issue',
            blockers=['missing compare path'],
            next_allowed_actions=['stop_with_reason'],
        )
        view = build_status_view(record)
        self.assertEqual(view['status'], 'blocked')

    def test_verified_task_renders_correctly(self) -> None:
        record = create_task_record(
            task_id='task-verified',
            job_type='validate_tests',
            status='verified',
            goal='validate tests',
            verified_facts=['test_result_summary attached'],
            next_allowed_actions=['stop_with_reason'],
        )
        view = build_status_view(record)
        self.assertEqual(view['status'], 'verified')
        self.assertEqual(view['verified_facts'], ['test_result_summary attached'])


if __name__ == '__main__':
    unittest.main()
