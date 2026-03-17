from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Callable

from conductor.derive.next_step import build_next_step
from conductor.derive.task_contracts import contract_inputs_for
from conductor.ingest.chain_loader import load_chain_artifacts
from shared.task_contract import allowed_actions_for, validate_task_contract
from workstate.task_record import update_task_record
from workstate.task_store import TaskStore

CommandRunner = Callable[[list[str], Path], dict[str, Any]]

_EXECUTABLE_ACTIONS = {
    'run_bluebench_compare': 'bluebench_compare_v1',
    'run_test_chain': 'test_chain_v1',
}


def execute_task_step(
    *,
    task_id: str,
    project_root: Path | str,
    packets: list[dict[str, Any]] | None = None,
    chain_id: str = '',
    runner: CommandRunner | None = None,
) -> dict[str, Any]:
    root = Path(project_root)
    store = TaskStore(root)
    record = store.load(task_id)
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    effective_chain_id = chain_id or str((packets[0].get('chain_id') if packets else '') or record.get('chain_id') or '')
    chain_artifacts = load_chain_artifacts(root, effective_chain_id) if effective_chain_id else []
    next_step = build_next_step(chain_id=effective_chain_id, packets=packets, chain_artifacts=chain_artifacts)
    return execute_next_step(
        record=record,
        next_step=next_step,
        store=store,
        project_root=root,
        packets=packets,
        chain_artifacts=chain_artifacts,
        runner=runner or _run_command,
    )


def execute_next_step(
    *,
    record: dict[str, Any],
    next_step: dict[str, Any],
    store: TaskStore,
    project_root: Path,
    packets: list[dict[str, Any]] | None = None,
    chain_artifacts: list[dict[str, Any]] | None = None,
    runner: CommandRunner,
) -> dict[str, Any]:
    packets = [dict(item) for item in list(packets or []) if isinstance(item, dict)]
    chain_artifacts = [dict(item) for item in list(chain_artifacts or []) if isinstance(item, dict)]
    task_id = str(record.get('task_id') or '')
    job_type = str(record.get('job_type') or '')
    action = str(next_step.get('next_action') or '')
    chain_id = str(next_step.get('chain_id') or record.get('chain_id') or '')
    target_path = str(dict(next_step.get('target') or {}).get('path') or '')

    validation_errors = [str(item) for item in list(next_step.get('validation_errors') or []) if str(item)]
    validation_errors.extend(str(item) for item in list(next_step.get('contract_validation_errors') or []) if str(item))
    contract_errors = validate_task_contract(
        job_type,
        contract_inputs_for(job_type, chain_id=chain_id, packets=packets, chain_artifacts=chain_artifacts, next_packet=next_step),
        requested_action=action,
    )
    validation_errors.extend(contract_errors)

    if str(record.get('status') or '') in {'blocked', 'stop'}:
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='blocked',
            task_status=str(record.get('status') or 'blocked'),
            reason='task is already blocked or stopped',
            next_step=next_step,
            template_id='',
            command=[],
        )

    if str(next_step.get('status') or '') in {'blocked', 'stop'}:
        reason = _join_reason(next_step) or 'next step is not executable'
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='blocked',
            task_status=str(next_step.get('status') or 'blocked'),
            reason=reason,
            next_step=next_step,
            template_id='',
            command=[],
        )

    if validation_errors:
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='rejected',
            task_status='blocked',
            reason='; '.join(_dedupe(validation_errors)[:2]),
            next_step=next_step,
            template_id='',
            command=[],
        )

    allowed_actions = set(str(item) for item in list(record.get('next_allowed_actions') or []))
    if action not in allowed_actions or action not in set(allowed_actions_for(job_type)):
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='rejected',
            task_status='blocked',
            reason=f'action not currently allowed: {action}',
            next_step=next_step,
            template_id='',
            command=[],
        )

    template_id = _EXECUTABLE_ACTIONS.get(action, '')
    if not template_id:
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='rejected',
            task_status='blocked',
            reason=f'delegated execution not supported for action: {action}',
            next_step=next_step,
            template_id='',
            command=[],
        )

    command = _build_command(action=action, chain_id=chain_id, target_path=target_path)
    if not command:
        return _persist_result(
            store=store,
            record=record,
            action=action,
            execution_status='rejected',
            task_status='blocked',
            reason=f'missing required execution inputs for action: {action}',
            next_step=next_step,
            template_id=template_id,
            command=[],
        )

    outcome = runner(command, project_root)
    exit_code = int(outcome.get('exit_code', 1))
    execution_status = 'executed' if exit_code == 0 else 'failed'
    task_status = 'in_progress' if exit_code == 0 else 'blocked'
    reason = '' if exit_code == 0 else f'command exited with code {exit_code}'
    return _persist_result(
        store=store,
        record=record,
        action=action,
        execution_status=execution_status,
        task_status=task_status,
        reason=reason,
        next_step=next_step,
        template_id=template_id,
        command=command,
        exit_code=exit_code,
        stdout=str(outcome.get('stdout') or ''),
        stderr=str(outcome.get('stderr') or ''),
    )


def format_execution_summary(result: dict[str, Any]) -> list[str]:
    lines = [
        'Conductor Step Execution',
        f"Task ID: {result.get('task_id', '')}",
        f"Job Type: {result.get('job_type', '')}",
        f"Action: {result.get('next_action', '')}",
        f"Execution Status: {result.get('execution_status', '')}",
        f"Task Status: {result.get('task_status', '')}",
        f"Artifact Ref: {result.get('artifact_ref', '') or '-'}",
    ]
    reason = str(result.get('reason') or '')
    if reason:
        lines.append(f'Reason: {reason}')
    return lines[:8]


def _build_command(*, action: str, chain_id: str, target_path: str) -> list[str]:
    if not chain_id:
        return []
    if action == 'run_bluebench_compare':
        if not target_path:
            return []
        return ['bluebench', 'compare', '--chain-id', chain_id, '--target', target_path]
    if action == 'run_test_chain':
        command = ['testbench', 'run', '--chain-id', chain_id]
        if target_path:
            command.extend(['--target', target_path])
        return command
    return []


def _run_command(command: list[str], cwd: Path) -> dict[str, Any]:
    completed = subprocess.run(command, cwd=str(cwd), capture_output=True, text=True, check=False)
    return {
        'exit_code': completed.returncode,
        'stdout': completed.stdout,
        'stderr': completed.stderr,
    }


def _persist_result(
    *,
    store: TaskStore,
    record: dict[str, Any],
    action: str,
    execution_status: str,
    task_status: str,
    reason: str,
    next_step: dict[str, Any],
    template_id: str,
    command: list[str],
    exit_code: int | None = None,
    stdout: str = '',
    stderr: str = '',
) -> dict[str, Any]:
    task_id = str(record.get('task_id') or '')
    job_type = str(record.get('job_type') or '')
    chain_id = str(next_step.get('chain_id') or record.get('chain_id') or '')
    attempt_index = len(list(record.get('attempts') or [])) + 1
    artifact_name = f'{task_id}-{attempt_index:03d}-{_slug(action or "step")}.json'
    artifact_payload = {
        'schema_version': '1',
        'artifact_type': 'execution_result',
        'task_id': task_id,
        'job_type': job_type,
        'chain_id': chain_id,
        'next_action': action,
        'execution_status': execution_status,
        'task_status': task_status,
        'command_template_id': template_id,
        'command': list(command),
        'exit_code': exit_code,
        'reason': reason,
        'target': dict(next_step.get('target') or {}),
        'stdout_preview': stdout[:240],
        'stderr_preview': stderr[:240],
    }
    artifact_path = store.write_artifact(artifact_name, artifact_payload)

    attempts = [dict(item) for item in list(record.get('attempts') or []) if isinstance(item, dict)]
    attempt = {'action': action, 'result': execution_status, 'artifact_ref': str(artifact_path)}
    if reason:
        attempt['reason'] = reason
    attempts.append(attempt)

    evidence_refs = list(str(item) for item in list(record.get('evidence_refs') or []))
    if str(artifact_path) not in evidence_refs:
        evidence_refs.append(str(artifact_path))

    verified_facts = list(str(item) for item in list(record.get('verified_facts') or []))
    fact = f'delegated execution {execution_status}: {action}'
    if fact not in verified_facts:
        verified_facts.append(fact)

    blockers = list(str(item) for item in list(record.get('blockers') or []))
    if reason and execution_status in {'blocked', 'rejected', 'failed'} and reason not in blockers:
        blockers.append(reason)

    updated = update_task_record(
        record,
        status=task_status,
        chain_id=chain_id or str(record.get('chain_id') or ''),
        attempts=attempts,
        evidence_refs=evidence_refs,
        verified_facts=verified_facts,
        blockers=blockers,
        next_allowed_actions=['stop_with_reason'],
    )
    store.save(updated)
    return {
        'task_id': task_id,
        'job_type': job_type,
        'chain_id': chain_id,
        'next_action': action,
        'execution_status': execution_status,
        'task_status': updated['status'],
        'artifact_ref': str(artifact_path),
        'command_template_id': template_id,
        'command': list(command),
        'reason': reason,
    }


def _join_reason(next_step: dict[str, Any]) -> str:
    return '; '.join(str(item) for item in list(next_step.get('reason') or [])[:2] if str(item))


def _slug(value: str) -> str:
    cleaned = [char if char.isalnum() else '-' for char in value]
    return ''.join(cleaned).strip('-') or 'step'


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
