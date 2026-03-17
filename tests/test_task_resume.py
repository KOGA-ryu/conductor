from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from workstate.cli import main
from workstate.task_record import create_task_record
from workstate.task_resume import build_resume_view, latest_rejected_path
from workstate.task_store import TaskStore


class TaskResumeTests(unittest.TestCase):
    def test_latest_rejected_path_is_recoverable(self) -> None:
        record = create_task_record(
            task_id='scanner-opt-014',
            job_type='investigate_regression',
            status='blocked',
            goal='verify overlap scheduling improves runtime',
            attempts=[
                {'action': 'run_overlap_experiment', 'result': 'rejected', 'reason': 'worse end-to-end runtime'},
            ],
            blockers=['no justified next move in same bottleneck class'],
            next_allowed_actions=['stop_with_reason'],
        )
        rejected = latest_rejected_path(record)
        self.assertEqual(rejected['action'], 'run_overlap_experiment')
        view = build_resume_view(record)
        self.assertEqual(view['latest_rejected_path']['reason'], 'worse end-to-end runtime')

    def test_resume_cli_outputs_operational_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TaskStore(Path(tmp))
            store.save(
                create_task_record(
                    task_id='task-1',
                    job_type='review_diff',
                    status='recommended',
                    goal='review the diff',
                    verified_facts=['review packet exists'],
                    next_allowed_actions=['inspect_review_target'],
                    evidence_refs=['review_packet.json'],
                )
            )
            output = io.StringIO()
            exit_code = main(['resume', '--task-id', 'task-1', '--project-root', tmp], stdout=output)
            self.assertEqual(exit_code, 0)
            text = output.getvalue()
            self.assertIn('review packet exists', text)
            self.assertIn('inspect_review_target', text)

    def test_missing_task_fails_clearly(self) -> None:
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            exit_code = main(['status', '--task-id', 'missing', '--project-root', tmp], stdout=output)
            self.assertEqual(exit_code, 2)
            self.assertIn('task not found: missing', output.getvalue())

    def test_execute_cli_runs_one_allowed_step(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TaskStore(Path(tmp))
            store.save(
                create_task_record(
                    task_id='task-1',
                    job_type='investigate_regression',
                    status='recommended',
                    goal='verify runtime regression',
                    chain_id='chain-abc',
                    next_allowed_actions=['run_bluebench_compare'],
                )
            )
            packet_path = Path(tmp) / 'packet.json'
            packet_path.write_text(
                json.dumps(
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
                ),
                encoding='utf-8',
            )
            output = io.StringIO()
            exit_code = main(
                ['execute', '--task-id', 'task-1', '--project-root', tmp, '--packet', str(packet_path)],
                stdout=output,
                runner=lambda command, cwd: {'exit_code': 0, 'stdout': 'ok', 'stderr': ''},
            )
            self.assertEqual(exit_code, 0)
            payload = json.loads(output.getvalue())
            self.assertEqual(payload['execution_result']['execution_status'], 'executed')
            self.assertEqual(store.load('task-1')['status'], 'in_progress')


if __name__ == '__main__':
    unittest.main()
