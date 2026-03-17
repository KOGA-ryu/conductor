from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from workstate.task_record import create_task_record
from workstate.task_store import TaskStore


class TaskStoreTests(unittest.TestCase):
    def test_create_read_update_task_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TaskStore(Path(tmp))
            record = create_task_record(
                task_id='task-1',
                job_type='investigate_regression',
                status='recommended',
                goal='verify regression',
                next_allowed_actions=['run_bluebench_compare'],
            )
            path = store.save(record)
            self.assertTrue(path.exists())
            loaded = store.load('task-1')
            self.assertEqual(loaded['goal'], 'verify regression')
            updated = store.update('task-1', status='blocked', blockers=['missing compare path'])
            self.assertEqual(updated['status'], 'blocked')
            self.assertEqual(store.load('task-1')['blockers'], ['missing compare path'])

    def test_missing_task_fails_clearly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TaskStore(Path(tmp))
            with self.assertRaisesRegex(FileNotFoundError, 'task not found: missing'):
                store.load('missing')


if __name__ == '__main__':
    unittest.main()
