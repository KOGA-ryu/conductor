from __future__ import annotations

import unittest

from shared.task_contract import allowed_actions_for, allowed_tools_for, validate_task_contract


class TaskContractValidationTests(unittest.TestCase):
    def test_valid_investigate_regression_inputs_pass(self) -> None:
        errors = validate_task_contract('investigate_regression', {'chain_id': 'chain-abc', 'target': 'engine/scanner_engine.py'}, 'run_bluebench_compare')
        self.assertEqual(errors, [])

    def test_missing_required_input_fails(self) -> None:
        errors = validate_task_contract('investigate_regression', {'chain_id': 'chain-abc'}, 'run_bluebench_compare')
        self.assertTrue(any('missing required input: target' in item for item in errors))

    def test_invalid_next_action_fails(self) -> None:
        errors = validate_task_contract('validate_tests', {'chain_id': 'chain-abc'}, 'run_bluebench_compare')
        self.assertTrue(any('action not allowed' in item for item in errors))

    def test_unknown_job_type_fails(self) -> None:
        errors = validate_task_contract('invent_job', {'chain_id': 'chain-abc'})
        self.assertTrue(any('unknown job_type' in item for item in errors))

    def test_allowed_tools_and_actions_are_exposed(self) -> None:
        self.assertIn('bluebench', allowed_tools_for('investigate_regression'))
        self.assertIn('run_test_chain', allowed_actions_for('validate_tests'))


if __name__ == '__main__':
    unittest.main()
