"""Versioned JSON cards, atomic replacement and cross-process exclusive writes."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
import uuid
from .redaction import clean
from .repository import TraceError


def now():
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, repo):
        self.repo = repo
        self.directory = repo.storage
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)

    def path(self, card_id):
        try:
            if str(uuid.UUID(card_id)) != card_id:
                raise ValueError()
        except (ValueError, TypeError, AttributeError):
            raise TraceError('잘못된 카드 ID입니다.') from None
        return self.directory / (card_id + '.json')

    def read(self, card_id):
        try:
            card = json.loads(self.path(card_id).read_text(encoding='utf-8'))
        except FileNotFoundError:
            raise TraceError('카드를 찾을 수 없습니다. 대상 저장소와 ID를 확인하세요.') from None
        except (ValueError, UnicodeError):
            raise TraceError(f'카드 JSON이 손상되었습니다: {card_id}') from None
        required = {'id', 'repo', 'goal', 'constraints', 'requirement', 'goal_version', 'events', 'schema'}
        if not isinstance(card, dict) or not required <= card.keys() or card['schema'] != 2 or card['id'] != card_id or not isinstance(card['events'], list):
            raise TraceError(f'지원하지 않거나 손상된 카드 형식: {card_id}')
        fields = {
            'why_confirmed': {'version': int},
            'decision': {'choice': str, 'reason': str, 'alternatives': str},
            'decision_confirmed': {'decision_id': str},
            'capture': {'fingerprint': str, 'head': str, 'files': str, 'diff': str, 'untracked': list},
            'verification': {'result': str, 'before': str, 'after': str, 'command': list},
            'review': {'approved': bool, 'key': str},
            'commit': {'hash': str, 'fingerprint': str},
            'goal_edited': {'version': int},
            'event_deleted': {'event_id': str},
        }
        if not all(isinstance(card[k], str) for k in ['repo', 'goal', 'constraints', 'requirement']) or type(card['goal_version']) is not int:
            raise TraceError(f'카드 필드 형식이 손상되었습니다: {card_id}')
        for event in card['events']:
            if not isinstance(event, dict) or not all(isinstance(event.get(k), str) for k in ['id', 'time', 'source', 'kind']):
                raise TraceError(f'이벤트 형식이 손상되었습니다: {card_id}')
            expected = fields.get(event['kind'])
            if expected is None or not all(type(event.get(k)) is typ for k, typ in expected.items()):
                raise TraceError(f'이벤트 필드 형식이 손상되었습니다: {card_id}')
        if card['repo'] != str(self.repo.root):
            raise TraceError('카드에 고정된 저장소 경로와 다릅니다. 저장소 이동은 현재 지원하지 않습니다.')
        return clean(card)

    @contextmanager
    def lock(self):
        lock = self.directory / '.write-lock'
        deadline = time.monotonic() + 5
        while True:
            try:
                lock.mkdir()
                break
            except FileExistsError:
                if time.monotonic() > deadline:
                    raise TraceError('다른 기록 작업이 실행 중입니다. 중단된 작업의 잠금은 README를 확인하세요.')
                time.sleep(0.05)
        try:
            yield
        finally:
            lock.rmdir()

    def save(self, card):
        dest = self.path(card['id'])
        temp = dest.with_suffix('.' + str(uuid.uuid4()) + '.tmp')
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(clean(card), f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, dest)
        finally:
            temp.unlink(missing_ok=True)

    def all(self):
        return [self.read(p.stem) for p in sorted(self.directory.glob('*.json'))]

    def create(self, goal, constraints='', requirement=''):
        if not goal.strip():
            raise TraceError('목표가 비어 있습니다.')
        card = {'schema': 2, 'id': str(uuid.uuid4()), 'repo': str(self.repo.root),
                'goal': goal.strip(), 'constraints': constraints, 'requirement': requirement,
                'goal_version': 1, 'created_at': now(), 'events': []}
        with self.lock():
            self.save(card)
        return self.read(card['id'])

    @staticmethod
    def append(card, kind, source, **data):
        event = {'id': str(uuid.uuid4()), 'time': now(), 'source': source, 'kind': kind, **data}
        card['events'].append(event)
        return event
