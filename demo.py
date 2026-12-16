#!/usr/bin/env python3
"""Self-contained real Git/CLI demo. Human confirmations here are simulated."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(output=None, repo_path=None):
    if repo_path is None:
        parent = Path(tempfile.mkdtemp(prefix='agenttrace-v2-demo-')).resolve()
        repo = parent / 'title-project'
    else:
        repo = Path(repo_path).resolve()
        parent = repo.parent
        parent.mkdir(parents=True, exist_ok=True)
    # Refuse an existing directory: a demo must never reset a user's work.
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.DEVNULL).decode().strip()

    def cli(*args, expected=0):
        r = subprocess.run([sys.executable, str(ROOT / 'cli.py'), '--repo', str(repo), *args], capture_output=True, text=True)
        assert r.returncode == expected, r.stdout + r.stderr
        return json.loads(r.stdout)

    git('init', '-b', 'main')
    git('config', 'user.name', 'AgentTrace Demo')
    git('config', 'user.email', 'demo@example.invalid')
    git('config', 'commit.gpgsign', 'false')
    (repo / '.gitignore').write_text('__pycache__/\n*.pyc\n')
    (repo / 'title.py').write_text('def valid_title(s):\n    return isinstance(s, str)\n')
    git('add', '.')
    git('commit', '-m', 'demo baseline')
    card = cli('new', '--goal', '공백 제목을 거절해 의미 없는 작업을 방지한다', '--constraints', '외부 API 없이 로컬 실행', '--requirement', 'R01')
    cid = card['id']
    cli('confirm-why', cid)
    cli('decision', cid, '--choice', '공백 제거 후 길이 검사', '--reason', '문자열 타입만 확인하면 공백 입력을 허용한다', '--alternatives', 'DB 단계 거절은 피드백이 늦어 제외')
    cli('confirm-decision', cid)
    (repo / 'test_title.py').write_text("import unittest\nfrom title import valid_title\nclass TitleTest(unittest.TestCase):\n    def test_title(self):\n        self.assertFalse(valid_title('   '))\n        self.assertTrue(valid_title('회고'))\n")
    cli('capture', cid)
    failed = cli('verify', cid, '--', sys.executable, '-m', 'unittest', 'discover', expected=1)
    (repo / 'title.py').write_text('def valid_title(s):\n    return isinstance(s, str) and bool(s.strip())\n')
    cli('capture', cid)
    passed = cli('verify', cid, '--', sys.executable, '-m', 'unittest', 'discover')
    cli('review', cid, '--approved', '--note', '시연 스크립트의 모의 사람 확인. 실제 사용자 평가 아님.')
    git('add', '.')
    git('commit', '-m', 'reject whitespace title')
    revision = git('rev-parse', 'HEAD')
    cli('link', cid, '--revision', revision)
    complete = cli('show', cid)
    assert complete['status']['complete']
    # Metadata-only second card does not change the source tree.
    draft = cli('new', '--goal', '검증하지 않은 작업을 완료로 표시하지 않는다', '--requirement', 'R08')
    incomplete = cli('show', draft['id'])
    assert not incomplete['status']['complete']
    (repo / 'title.py').write_text('def valid_title(s):\n    return True\n')
    stale = cli('show', cid)
    assert not stale['status']['flags']['verification']
    assert not stale['status']['flags']['review']
    git('restore', 'title.py')
    cli('export', cid, '--output', str(parent / 'complete.json'))
    cli('export', draft['id'], '--output', str(parent / 'incomplete.json'))
    summary = {'repo': str(repo), 'complete_card': cid, 'incomplete_card': draft['id'],
               'commit': revision, 'failed_test': failed, 'passed_test': passed,
               'complete_status': complete['status'], 'incomplete_status': incomplete['status'],
               'after_code_change': stale['status'],
               'human_review': 'simulated by demo script, not a real user evaluation'}
    if output:
        out = Path(output)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'result.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
        (out / 'complete.json').write_text(json.dumps(complete, ensure_ascii=False, indent=2), encoding='utf-8')
        (out / 'incomplete.json').write_text(json.dumps(incomplete, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else None), ensure_ascii=False, indent=2))
