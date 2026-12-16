#!/usr/bin/env python3
"""Run from any working directory with an explicit --repo argument."""
import argparse
import json
import sys
from agenttrace.service import Service
from agenttrace.repository import TraceError
from agenttrace.redaction import clean


def parser():
    p = argparse.ArgumentParser(description='AgentTrace — 목표·결정·변경·검증·커밋 연결')
    p.add_argument('--repo', required=True, help='첫 커밋이 존재하는 Git 저장소 최상위 절대 경로')
    sub = p.add_subparsers(dest='action', required=True)
    new = sub.add_parser('new')
    new.add_argument('--goal', required=True)
    new.add_argument('--constraints', default='')
    new.add_argument('--requirement', default='')
    listing = sub.add_parser('list')
    listing.add_argument('--query', default='')
    listing.add_argument('--missing', action='store_true')
    for action in ['show', 'edit', 'confirm-why', 'decision', 'confirm-decision', 'capture', 'verify', 'review', 'link', 'delete-event', 'delete', 'export']:
        q = sub.add_parser(action)
        q.add_argument('id')
        if action == 'edit':
            q.add_argument('--goal', required=True)
            q.add_argument('--constraints')
            q.add_argument('--requirement')
        elif action == 'decision':
            q.add_argument('--choice', required=True)
            q.add_argument('--reason', required=True)
            q.add_argument('--alternatives', default='')
            q.add_argument('--source', choices=['human', 'agent-cli'], default='agent-cli')
        elif action == 'verify':
            q.add_argument('--timeout', type=float, default=120)
            q.add_argument('command', nargs=argparse.REMAINDER, help='-- 뒤에 실행 파일과 인자')
        elif action == 'review':
            q.add_argument('--approved', action='store_true')
            q.add_argument('--note', default='')
        elif action == 'link':
            q.add_argument('--revision', default='HEAD')
        elif action == 'delete-event':
            q.add_argument('--event-id', required=True)
        elif action == 'export':
            q.add_argument('--output', required=True)
    return p


def main():
    args = vars(parser().parse_args())
    try:
        service = Service(args.pop('repo'))
        action = args.pop('action')
        card_id = args.pop('id', None)
        exit_code = 0
        if action == 'new':
            result = service.store.create(**args)
        elif action == 'list':
            result = service.listing(**args)
        elif action == 'show':
            result = service.show(card_id)
        elif action == 'verify':
            command = args['command']
            if command and command[0] == '--':
                command = command[1:]
            result = service.verify(card_id, command, args['timeout'])
            exit_code = 0 if result['result'] == 'passed' and result['stable'] else 1
        elif action == 'delete':
            result = service.delete(card_id)
        elif action == 'export':
            result = service.export(card_id, args['output'])
        else:
            result = service.mutate(card_id, action, **{k: v for k, v in args.items() if v is not None})
        print(json.dumps(clean(result), ensure_ascii=False))
        return exit_code
    except (TraceError, OSError, ValueError) as exc:
        print(json.dumps({'error': clean(str(exc))}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
