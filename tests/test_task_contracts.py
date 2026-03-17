from __future__ import annotations

import unittest

from shared.task_contract import get_task_contract, load_task_contracts


class TaskContractLoadingTests(unittest.TestCase):
    def test_contracts_load_successfully(self) -> None:
        contracts = load_task_contracts()
        self.assertIn('job_types', contracts)

    def test_all_required_job_types_exist(self) -> None:
        for job_type in ('investigate_regression', 'review_diff', 'validate_tests', 'enrich_hotspot_context'):
            self.assertIsNotNone(get_task_contract(job_type))


if __name__ == '__main__':
    unittest.main()
