from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from conductor.execute.step_executor import execute_task_step
from workstate.task_record import create_task_record
from workstate.task_store import TaskStore


class StepExecutorTests(unittest.TestCase):
    def test_executes_allowed_compare_step_and_records_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = TaskStore(root)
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

            result = execute_task_step(
                task_id='task-1',
                project_root=root,
                packets=[packet],
                runner=lambda command, cwd: {'exit_code': 0, 'stdout': 'ok', 'stderr': ''},
            )

            self.assertEqual(result['execution_status'], 'executed')
            self.assertEqual(result['task_status'], 'in_progress')
            self.assertEqual(result['command_template_id'], 'bluebench_compare_v1')
            saved = store.load('task-1')
            self.assertEqual(saved['attempts'][-1]['result'], 'executed')
            artifact = json.loads(Path(result['artifact_ref']).read_text(encoding='utf-8'))
            self.assertEqual(artifact['execution_status'], 'executed')
            self.assertEqual(artifact['command'][0], 'bluebench')

    def test_refuses_non_delegable_action(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = TaskStore(root)
            store.save(
                create_task_record(
                    task_id='task-1',
                    job_type='review_diff',
                    status='recommended',
                    goal='review the diff',
                    next_allowed_actions=['inspect_review_target'],
                )
            )
            packet = {
                'schema_version': '1',
                'packet_type': 'review_packet',
                'tool': 'deltabench',
                'diff_id': 'feature_x_vs_main',
                'primary_risk_targets': [{'path': 'engine/scanner_engine.py'}],
                'confidence': 'medium',
            }

            result = execute_task_step(task_id='task-1', project_root=root, packets=[packet], runner=lambda command, cwd: {'exit_code': 0})

            self.assertEqual(result['execution_status'], 'rejected')
            self.assertIn('not supported', result['reason'])
            self.assertEqual(store.load('task-1')['status'], 'blocked')

    def test_stop_or_block_next_step_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = TaskStore(root)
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
            _write_chain(root, 'chain-abc', {
                'chain_id': 'chain-abc',
                'review_target': 'engine/scanner_engine.py',
                'recommended_bluebench_action': 'run_bluebench_compare',
                'bluebench_run_id': 'run-1',
                'runtime_result': {'runtime_delta_ms': -10.0, 'verdict': 'confirmed'},
                'status': 'verified',
            })

            result = execute_task_step(task_id='task-1', project_root=root, chain_id='chain-abc', runner=lambda command, cwd: {'exit_code': 0})

            self.assertEqual(result['execution_status'], 'blocked')
            self.assertEqual(result['task_status'], 'stop')
            self.assertIn('runtime verdict already verified', result['reason'])

    def test_failed_command_records_compact_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = TaskStore(root)
            store.save(
                create_task_record(
                    task_id='task-1',
                    job_type='validate_tests',
                    status='recommended',
                    goal='run recommended tests',
                    chain_id='chain-abc',
                    next_allowed_actions=['run_test_chain'],
                )
            )
            packet = {
                'schema_version': '1',
                'packet_type': 'test_recommendation',
                'tool': 'deltabench',
                'chain_id': 'chain-abc',
                'diff_id': 'feature_x_vs_main',
                'recommended_tests': [{'target': 'tests/test_scanner_engine.py', 'target_ref': {'type': 'file', 'path': 'tests/test_scanner_engine.py'}}],
                'status': 'recommended',
            }

            result = execute_task_step(
                task_id='task-1',
                project_root=root,
                packets=[packet],
                runner=lambda command, cwd: {'exit_code': 3, 'stdout': '', 'stderr': 'boom'},
            )

            self.assertEqual(result['execution_status'], 'failed')
            self.assertEqual(result['task_status'], 'blocked')
            saved = store.load('task-1')
            self.assertIn('command exited with code 3', saved['blockers'])
            artifact = json.loads(Path(result['artifact_ref']).read_text(encoding='utf-8'))
            self.assertEqual(artifact['stderr_preview'], 'boom')


def _write_chain(root: Path, chain_id: str, payload: dict[str, object]) -> None:
    path = root / '.benchchain' / f'{chain_id}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
