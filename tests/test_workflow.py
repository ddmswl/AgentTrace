import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from agenttrace.repository import TraceError
from agenttrace.service import Service, latest
from agenttrace.redaction import clean

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='agenttrace-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'Trace Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.write('.gitignore', '__pycache__/\n*.pyc\n')
        self.write('app.py', 'value = 1\n')
        self.commit('baseline')
        self.s = Service(self.root)
        self.id = self.s.store.create('빈 제목 거절', '외부 API 없음', 'R01')['id']

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.DEVNULL).decode().strip()

    def write(self, name, body):
        (self.root / name).write_text(body, encoding='utf-8')

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def flags(self):
        return self.s.show(self.id)['status']['flags']

    def prepare(self):
        self.s.mutate(self.id, 'confirm-why')
        self.s.mutate(self.id, 'decision', choice='입력 검사', reason='빈 값을 차단', alternatives='DB 거절은 피드백이 늦음')
        self.s.mutate(self.id, 'confirm-decision')
        self.write('app.py', 'value = 2\n')
        self.s.mutate(self.id, 'capture')
        self.s.verify(self.id, [sys.executable, '-c', 'assert 2 == 2'])

    def test_full_flow_persists_and_reverse_query(self):
        self.prepare()
        self.s.mutate(self.id, 'review', approved=True, note='테스트와 diff 확인')
        revision = self.commit('input validation')
        self.s.mutate(self.id, 'link', revision=revision)
        reopened = Service(self.root)
        self.assertTrue(reopened.show(self.id)['status']['complete'])
        self.assertEqual(reopened.listing(query=revision)['cards'][0]['id'], self.id)
        self.assertEqual(reopened.listing(missing=True)['cards'], [])

    def test_goal_edit_invalidates_confirmation_and_review(self):
        self.prepare()
        self.s.mutate(self.id, 'review', approved=True)
        self.s.mutate(self.id, 'edit', goal='새 목표')
        self.assertFalse(self.flags()['why'])
        self.assertFalse(self.flags()['review'])

    def test_code_change_invalidates_verification_review_and_capture(self):
        self.prepare()
        self.s.mutate(self.id, 'review', approved=True)
        self.write('app.py', 'value = 3\n')
        for flag in ['verification', 'review', 'capture']:
            self.assertFalse(self.flags()[flag])

    def test_decision_draft_needs_human_confirmation(self):
        self.prepare()
        self.s.mutate(self.id, 'review', approved=True)
        self.s.mutate(self.id, 'decision', choice='새 선택', reason='새 이유')
        self.assertFalse(self.flags()['decision'])
        self.assertFalse(self.flags()['review'])

    def test_failed_test_cannot_approve(self):
        self.prepare()
        r = self.s.verify(self.id, [sys.executable, '-c', 'raise SystemExit(4)'])
        self.assertEqual(r['exit_code'], 4)
        self.assertFalse(self.flags()['verification'])
        with self.assertRaises(TraceError):
            self.s.mutate(self.id, 'review', approved=True)

    def test_timeout_and_spawn_failure_are_not_pass(self):
        r = self.s.verify(self.id, [sys.executable, '-c', 'import time; time.sleep(5)'], timeout=.05)
        self.assertEqual(r['result'], 'timeout')
        r = self.s.verify(self.id, ['agenttrace-command-that-does-not-exist'])
        self.assertEqual(r['result'], 'error')
        self.assertFalse(self.flags()['verification'])

    def test_test_that_changes_files_is_not_current(self):
        r = self.s.verify(self.id, [sys.executable, '-c', "from pathlib import Path; Path('app.py').write_text('value=99')"])
        self.assertEqual(r['result'], 'passed')
        self.assertFalse(r['stable'])
        self.assertFalse(self.flags()['verification'])

    def test_untracked_file_content_is_captured_and_changes_fingerprint(self):
        self.prepare()
        self.write('new.txt', '새 파일\n')
        self.assertFalse(self.flags()['verification'])
        self.s.mutate(self.id, 'capture')
        capture = latest(self.s.store.read(self.id), 'capture')
        self.assertIn('새 파일', capture['untracked'][0]['content'])

    def test_repository_selection_is_explicit_from_other_cwd(self):
        r = subprocess.run([sys.executable, str(ROOT / 'cli.py'), '--repo', str(self.root), 'show', self.id], cwd='/tmp', capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)['card']['repo'], str(self.root.resolve()))
        other = self.root / 'subdir'
        other.mkdir()
        with self.assertRaises(TraceError):
            Service(other)

    def test_commit_must_exist_and_match_current_contents(self):
        self.prepare()
        self.s.mutate(self.id, 'link', revision='HEAD')
        self.assertFalse(self.flags()['commit'])
        with self.assertRaises(TraceError):
            self.s.mutate(self.id, 'link', revision='--help')
        with self.assertRaises(TraceError):
            self.s.mutate(self.id, 'link', revision='no-such-commit')

    def test_redaction_covers_goal_decision_diff_output_export(self):
        secret = 'sk-' + 'A' * 25
        self.s.mutate(self.id, 'edit', goal='goal ' + secret)
        self.s.mutate(self.id, 'decision', choice='token=EXAMPLE_SECRET', reason='hello@example.com')
        self.write('app.py', "key = '" + secret + "'\n")
        self.s.mutate(self.id, 'capture')
        self.s.verify(self.id, [sys.executable, '-c', "print('" + secret + "')"])
        with tempfile.TemporaryDirectory() as out:
            dest = Path(out) / 'trace.json'
            self.s.export(self.id, dest)
            for text in [dest.read_text(), self.s.store.path(self.id).read_text()]:
                self.assertNotIn(secret, text)
                self.assertNotIn('EXAMPLE_SECRET', text)
                self.assertNotIn('hello@example.com', text)
        self.assertEqual(clean('a@b'), 'a@b')

    def test_sensitive_untracked_file_excluded(self):
        self.write('.env', 'UNRECOGNIZABLE_RANDOM_SECRET')
        self.s.mutate(self.id, 'capture')
        self.assertNotIn('UNRECOGNIZABLE_RANDOM_SECRET', self.s.store.path(self.id).read_text())

    def test_delete_event_removes_payload_and_review(self):
        self.prepare()
        self.s.mutate(self.id, 'review', approved=True)
        decision = latest(self.s.store.read(self.id), 'decision')
        self.s.mutate(self.id, 'delete-event', event_id=decision['id'])
        card = self.s.store.read(self.id)
        self.assertIsNone(latest(card, 'decision'))
        self.assertFalse(self.flags()['review'])
        with self.assertRaises(TraceError):
            self.s.mutate(self.id, 'delete-event', event_id=decision['id'])

    def test_export_exclusive_and_delete_card(self):
        with tempfile.TemporaryDirectory() as out:
            dest = Path(out) / 'trace.json'
            self.s.export(self.id, dest)
            with self.assertRaises(FileExistsError):
                self.s.export(self.id, dest)
        self.s.delete(self.id)
        with self.assertRaises(TraceError):
            self.s.show(self.id)

    def test_invalid_id_and_corrupt_json_fail_visibly(self):
        with self.assertRaises(TraceError):
            self.s.show('../escape')
        self.s.store.path(self.id).write_text('{broken')
        with self.assertRaisesRegex(TraceError, '손상'):
            self.s.listing()

    def test_concurrent_writes_do_not_lose_events(self):
        def add(n):
            return Service(self.root).mutate(self.id, 'decision', choice=str(n), reason='parallel check')
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(add, range(8)))
        self.assertEqual(len(self.s.store.read(self.id)['events']), 8)

    def test_cli_failed_verification_has_nonzero_exit(self):
        r = subprocess.run([sys.executable, str(ROOT / 'cli.py'), '--repo', str(self.root), 'verify', self.id, '--', sys.executable, '-c', 'raise SystemExit(3)'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(json.loads(r.stdout)['result'], 'failed')

    def test_empty_goal_rejected(self):
        with self.assertRaises(TraceError):
            self.s.store.create('  ')

    def test_structurally_corrupt_event_fails_visibly(self):
        card = self.s.store.read(self.id)
        card['events'] = [{'kind': 'verification', 'id': 'x', 'time': 'x', 'source': 'x'}]
        self.s.store.save(card)
        with self.assertRaisesRegex(TraceError, '손상'):
            self.s.show(self.id)


if __name__ == '__main__':
    unittest.main()
