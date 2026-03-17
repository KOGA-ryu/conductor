# Task Contracts v1

Task Contracts define narrow, delegable job types for the bench ecosystem.
They constrain lawful work. They do not compute runtime truth, diff truth, or test truth.

## investigate_regression
Purpose:
Verify whether a runtime-relevant change produced a measurable runtime issue.

Required inputs:
- chain_id
- target

Allowed tools:
- conductor
- bluebench

Expected artifacts:
- benchmark_recommendation
- chain_artifact
- runtime_result

Stop conditions:
- chain already verified
- missing canonical target
- invalid or incomplete benchmark recommendation
- no valid compare path
- conflicting chain artifacts

Success conditions:
- chain status becomes verified
- runtime_result attached
- verdict attached

Allowed next actions:
- run_bluebench_compare
- stop_with_reason

## review_diff
Purpose:
Analyze a diff and produce a compact review ordering / next-step surface.

Required inputs:
- diff_id

Allowed tools:
- conductor
- deltabench

Expected artifacts:
- diff_evidence
- review_packet
- benchmark_recommendation
- test_recommendation

Stop conditions:
- missing base/head input
- malformed diff packet
- no canonical review target

Success conditions:
- review_packet exists
- status is recommended or complete enough for next routing

Allowed next actions:
- inspect_review_target
- run_bluebench_compare
- run_test_chain
- stop_with_reason

## validate_tests
Purpose:
Connect recommended tests to actual executed test results.

Required inputs:
- chain_id

Allowed tools:
- conductor
- testbench

Expected artifacts:
- test_recommendation
- test_chain
- test_result_summary

Stop conditions:
- chain already verified
- missing test report
- invalid test recommendation
- no canonical target set

Success conditions:
- executed_tests attached
- test_result_summary attached
- chain status becomes verified

Allowed next actions:
- run_test_chain
- stop_with_reason

## enrich_hotspot_context
Purpose:
Attach compact factual reference context to an already relevant hotspot target.

Required inputs:
- target

Allowed tools:
- conductor
- bluebench
- langdb

Expected artifacts:
- context_packet
- reference_packet

Stop conditions:
- no relevant symbol/module/header
- no LangDB match
- target not already relevant
- enrichment would exceed compression budget

Success conditions:
- compact factual reference notes attached
- packet remains within compression budget

Allowed next actions:
- inspect_review_target
- stop_with_reason
