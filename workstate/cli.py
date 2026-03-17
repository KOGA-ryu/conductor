from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from conductor.execute.step_executor import execute_task_step, format_execution_summary
from conductor.ingest.packet_loader import load_packet
from workstate.task_record import attach_chain_artifact, attach_packet, create_task_record
from workstate.task_resume import build_resume_view, format_resume_view
from workstate.task_status import build_status_view, format_status_view
from workstate.task_store import TaskStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Workstate CLI')
    subparsers = parser.add_subparsers(dest='command', required=True)

    status_parser = subparsers.add_parser('status', help='Show compact task status.')
    status_parser.add_argument('--task-id', required=True)
    status_parser.add_argument('--project-root', default=str(Path.cwd()))

    resume_parser = subparsers.add_parser('resume', help='Show compact resume view.')
    resume_parser.add_argument('--task-id', required=True)
    resume_parser.add_argument('--project-root', default=str(Path.cwd()))

    update_parser = subparsers.add_parser('update', help='Create or update a task record.')
    update_parser.add_argument('--task-id', required=True)
    update_parser.add_argument('--project-root', default=str(Path.cwd()))
    update_parser.add_argument('--job-type')
    update_parser.add_argument('--status')
    update_parser.add_argument('--goal')
    update_parser.add_argument('--chain-id')
    update_parser.add_argument('--packet-ref', action='append', default=[])

    execute_parser = subparsers.add_parser('execute', help='Execute one lawful delegated step.')
    execute_parser.add_argument('--task-id', required=True)
    execute_parser.add_argument('--project-root', default=str(Path.cwd()))
    execute_parser.add_argument('--chain-id')
    execute_parser.add_argument('--packet')
    return parser


def main(argv: list[str] | None = None, *, stdout: TextIO | None = None, runner: object | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output = stdout or sys.stdout
    store = TaskStore(Path(args.project_root))

    if args.command == 'status':
        try:
            record = store.load(str(args.task_id))
        except FileNotFoundError as exc:
            output.write(str(exc) + "\n")
            return 2
        view = build_status_view(record)
        output.write(json.dumps({'formatted_summary': format_status_view(view), 'status_view': view}, indent=2, sort_keys=True) + "\n")
        return 0

    if args.command == 'resume':
        try:
            record = store.load(str(args.task_id))
        except FileNotFoundError as exc:
            output.write(str(exc) + "\n")
            return 2
        view = build_resume_view(record)
        output.write(json.dumps({'formatted_summary': format_resume_view(view), 'resume_view': view}, indent=2, sort_keys=True) + "\n")
        return 0

    if args.command == 'update':
        try:
            record = store.load(str(args.task_id))
        except FileNotFoundError:
            if not (args.job_type and args.status and args.goal):
                output.write('creating a task requires --job-type, --status, and --goal\n')
                return 2
            record = create_task_record(task_id=str(args.task_id), job_type=str(args.job_type), status=str(args.status), goal=str(args.goal))

        if args.chain_id:
            record['chain_id'] = str(args.chain_id)
            artifact_path = Path(args.project_root) / '.benchchain' / f'{args.chain_id}.json'
            if artifact_path.exists():
                record = attach_chain_artifact(record, json.loads(artifact_path.read_text(encoding='utf-8')), artifact_ref=str(artifact_path))
        for packet_ref in list(args.packet_ref or []):
            path = Path(packet_ref)
            if not path.exists():
                output.write(f'packet not found: {packet_ref}\n')
                return 2
            record = attach_packet(record, json.loads(path.read_text(encoding='utf-8')), artifact_ref=str(path))
        if args.status:
            record['status'] = str(args.status)
        if args.goal:
            record['goal'] = str(args.goal)
        if args.job_type:
            record['job_type'] = str(args.job_type)
        store.save(record)
        output.write(json.dumps({'task_id': record['task_id'], 'status': record['status'], 'task_path': str(store.path_for(record['task_id']))}, indent=2, sort_keys=True) + "\n")
        return 0

    if args.command == 'execute':
        packets: list[dict[str, object]] = []
        if args.packet:
            try:
                packets = [load_packet(Path(args.packet))]
            except (ValueError, OSError, json.JSONDecodeError) as exc:
                output.write(str(exc) + "\n")
                return 2
        try:
            result = execute_task_step(
                task_id=str(args.task_id),
                project_root=Path(args.project_root),
                packets=packets,
                chain_id=str(args.chain_id or ''),
                runner=runner,
            )
        except (FileNotFoundError, ValueError) as exc:
            output.write(str(exc) + "\n")
            return 2
        output.write(json.dumps({'formatted_summary': format_execution_summary(result), 'execution_result': result}, indent=2, sort_keys=True) + "\n")
        return 0

    parser.error(f'Unknown command: {args.command}')
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
