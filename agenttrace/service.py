"""Trace workflow. Human confirmation is an explicit action, not authentication."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
from .repository import Repository, TraceError
from .store import Store, now
from .redaction import clean


def latest(card, kind):
    return next((e for e in reversed(card['events']) if e['kind'] == kind), None)


def review_key(card, fingerprint):
    decision = latest(card, 'decision')
    capture = latest(card, 'capture')
    verification = latest(card, 'verification')
    value = [card['goal_version'], fingerprint, decision and decision['id'],
             capture and capture['id'], verification and verification['id']]
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()


def status(card, fingerprint):
    events = card['events']
    why = latest(card, 'why_confirmed')
    decision = latest(card, 'decision')
    capture = latest(card, 'capture')
    check = latest(card, 'verification')
    review = latest(card, 'review')
    commit = latest(card, 'commit')
    flags = {
        'why': bool(why and why['version'] == card['goal_version']),
        'decision': bool(decision and any(e['kind'] == 'decision_confirmed' and e.get('decision_id') == decision['id'] for e in events)),
        'capture': bool(capture and capture['fingerprint'] == fingerprint),
        'verification': bool(check and check['result'] == 'passed' and check['before'] == check['after'] == fingerprint),
        'review': bool(review and review['approved'] and review['key'] == review_key(card, fingerprint)),
        'commit': bool(commit and commit['fingerprint'] == fingerprint),
    }
    labels = {'why': '목표 미확인', 'decision': '결정 이유 미확인', 'capture': '변경 수집 필요',
              'verification': '검증 없음·실패·오래됨', 'review': '사람 검토 필요', 'commit': '일치하는 커밋 미연결'}
    missing = [labels[k] for k, ok in flags.items() if not ok]
    return {'flags': flags, 'missing': missing, 'complete': not missing,
            'label': '완료' if not missing else ('재검토' if review else '진행 중')}


class Service:
    def __init__(self, root):
        self.repo = Repository(root)
        self.store = Store(self.repo)

    def show(self, card_id):
        card = self.store.read(card_id)
        fingerprint = self.repo.fingerprint()
        return {'card': card, 'status': status(card, fingerprint), 'branch': self.repo.git('branch', '--show-current').strip()}

    def listing(self, query='', missing=False):
        fp = self.repo.fingerprint()
        result = []
        for card in self.store.all():
            state = status(card, fp)
            if query.casefold() not in json.dumps(card, ensure_ascii=False).casefold():
                continue
            if missing and state['complete']:
                continue
            result.append({'id': card['id'], 'goal': card['goal'], 'requirement': card['requirement'], 'status': state})
        return {'repo': str(self.repo.root), 'branch': self.repo.git('branch', '--show-current').strip(), 'cards': result}

    def mutate(self, card_id, action, **data):
        with self.store.lock():
            card = self.store.read(card_id)
            if action == 'edit':
                goal = data['goal'].strip()
                if not goal:
                    raise TraceError('목표가 비어 있습니다.')
                card.update(goal=goal, constraints=data.get('constraints', card['constraints']),
                            requirement=data.get('requirement', card['requirement']), goal_version=card['goal_version'] + 1)
                Store.append(card, 'goal_edited', 'human', version=card['goal_version'])
            elif action == 'confirm-why':
                Store.append(card, 'why_confirmed', 'human', version=card['goal_version'])
            elif action == 'decision':
                if not data['reason'].strip() or not data['choice'].strip():
                    raise TraceError('선택과 이유를 모두 입력하세요.')
                Store.append(card, 'decision', data.get('source', 'agent-cli'), choice=data['choice'], reason=data['reason'], alternatives=data.get('alternatives', ''))
            elif action == 'confirm-decision':
                decision = latest(card, 'decision')
                if not decision:
                    raise TraceError('확인할 결정 초안이 없습니다.')
                Store.append(card, 'decision_confirmed', 'human', decision_id=decision['id'])
            elif action == 'capture':
                Store.append(card, 'capture', 'git', **self.repo.snapshot())
            elif action == 'review':
                approved = data['approved']
                fp = self.repo.fingerprint()
                flags = status(card, fp)['flags']
                if approved and not all(flags[k] for k in ['why', 'decision', 'capture', 'verification']):
                    raise TraceError('목표·결정 확인, 최신 변경 수집과 성공한 검증 후 승인하세요.')
                Store.append(card, 'review', 'human', approved=approved, note=data.get('note', ''), key=review_key(card, fp))
            elif action == 'link':
                revision = self.repo.resolve(data.get('revision', 'HEAD'))
                fingerprint = self.repo.fingerprint(revision)
                Store.append(card, 'commit', 'git', hash=revision, fingerprint=fingerprint,
                             subject=self.repo.git('show', '-s', '--format=%s', revision).strip())
            elif action == 'delete-event':
                event_id = data['event_id']
                if not any(e['id'] == event_id for e in card['events']):
                    raise TraceError('이벤트를 찾을 수 없습니다.')
                card['events'] = [e for e in card['events'] if e['id'] != event_id]
                # Deleting evidence invalidates all approvals; do not preserve the removed payload.
                card['events'] = [e for e in card['events'] if e['kind'] != 'review']
                Store.append(card, 'event_deleted', 'human', event_id=event_id)
            else:
                raise TraceError('지원하지 않는 작업입니다.')
            self.store.save(card)
        return self.show(card_id)

    def verify(self, card_id, argv, timeout=120):
        if not argv or not argv[0] or not 0 < timeout <= 600:
            raise TraceError('테스트 명령과 0~600초 이내 제한이 필요합니다.')
        # Validate card before executing anything. The caller explicitly chooses the command.
        self.store.read(card_id)
        started = now()
        before = self.repo.fingerprint()
        result, code = 'error', None
        error = ''
        with tempfile.TemporaryFile() as output:
            process = None
            try:
                process = subprocess.Popen(argv, cwd=self.repo.root, stdout=output, stderr=subprocess.STDOUT,
                                           start_new_session=(os.name != 'nt'))
                code = process.wait(timeout=timeout)
                result = 'passed' if code == 0 else 'failed'
            except subprocess.TimeoutExpired:
                if os.name != 'nt':
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                process.wait()
                result, error = 'timeout', '테스트 시간 제한 초과'
            except OSError as exc:
                error = str(exc)
            output.seek(0, 2)
            size = output.tell()
            output.seek(max(0, size - 16000))
            summary = output.read().decode('utf-8', 'replace')
        try:
            after = self.repo.fingerprint()
        except TraceError as exc:
            after = 'unavailable'
            error += str(exc)
        with self.store.lock():
            card = self.store.read(card_id)
            Store.append(card, 'verification', 'test-process', command=argv, cwd=str(self.repo.root),
                         started=started, finished=now(), head=self.repo.head(), before=before, after=after,
                         result=result, exit_code=code, output=summary, output_truncated=size > 16000, error=error)
            self.store.save(card)
        return {'result': result, 'exit_code': code, 'stable': before == after, 'card_id': card_id}

    def delete(self, card_id):
        with self.store.lock():
            self.store.read(card_id)
            self.store.path(card_id).unlink()
        return {'deleted': card_id}

    def export(self, card_id, destination):
        data = self.show(card_id)
        dest = Path(destination).resolve()
        if dest.is_relative_to(self.repo.storage):
            raise TraceError('기록 저장소 안으로 내보낼 수 없습니다.')
        # Exclusive create prevents accidental replacement of a source file or symlink.
        with dest.open('x', encoding='utf-8') as f:
            json.dump(clean(data), f, ensure_ascii=False, indent=2)
        return {'exported': str(dest)}
