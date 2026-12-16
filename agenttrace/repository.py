"""Git inspection without shell interpolation or executing external diff drivers."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

MAX_FILES = 3000
MAX_BYTES = 32 * 1024 * 1024


class TraceError(Exception):
    pass


class Repository:
    def __init__(self, root):
        self.root = Path(root).resolve()
        top = Path(self.git('rev-parse', '--show-toplevel').strip()).resolve()
        if top != self.root:
            raise TraceError('저장소 최상위 경로를 --repo로 지정하세요.')
        self.git('rev-parse', '--verify', 'HEAD')
        self.algorithm = self.git('rev-parse', '--show-object-format').strip()
        self.storage = Path(self.git('rev-parse', '--absolute-git-dir').strip()) / 'agenttrace-v2'

    def git(self, *args, binary=False):
        try:
            r = subprocess.run(['git', '-C', str(self.root), '-c', 'core.quotePath=false',
                                '-c', 'core.fsmonitor=false', *args], capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise TraceError(f'Git 실행 오류: {exc}') from exc
        if r.returncode:
            raise TraceError(r.stderr.decode('utf-8', 'replace').strip() or 'Git 명령 실패')
        return r.stdout if binary else r.stdout.decode('utf-8', 'replace')

    def head(self):
        return self.git('rev-parse', 'HEAD').strip()

    def resolve(self, ref):
        # --end-of-options prevents a user-provided revision from being an option.
        return self.git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}').strip()

    @staticmethod
    def digest(entries):
        return hashlib.sha256(json.dumps(sorted(entries), ensure_ascii=True).encode()).hexdigest()

    def fingerprint(self, revision=None):
        if revision:
            rows = self.git('ls-tree', '-rz', revision, binary=True).split(b'\0')
            entries = []
            for row in filter(None, rows):
                meta, filename = row.split(b'\t', 1)
                mode, kind, oid = meta.decode().split()
                entries.append((os.fsdecode(filename), mode, oid))
            return self.digest(entries)
        filenames = sorted(set(filter(None, self.git('ls-files', '-z', '--cached', '--others', '--exclude-standard', binary=True).split(b'\0'))))
        if len(filenames) > MAX_FILES:
            raise TraceError(f'파일 수 제한({MAX_FILES})을 초과했습니다. .gitignore를 확인하세요.')
        total, entries = 0, []
        for raw in filenames:
            filename = os.fsdecode(raw)
            p = self.root / filename
            # Do not follow symlinks, including symlinked parent directories.
            if any(parent.is_symlink() for parent in p.parents if parent != self.root and self.root in parent.parents):
                raise TraceError('심볼릭 링크 경유 파일은 지원하지 않습니다.')
            if p.is_symlink():
                data, mode = os.fsencode(os.readlink(p)), '120000'
            elif not p.exists():
                continue
            elif not p.is_file():
                raise TraceError('서브모듈 등 일반 파일이 아닌 항목은 현재 지원하지 않습니다.')
            else:
                total += p.stat().st_size
                if total > MAX_BYTES:
                    raise TraceError('작업 파일 총 크기 제한(32 MiB)을 초과했습니다.')
                data = p.read_bytes()
                mode = '100755' if p.stat().st_mode & 0o111 else '100644'
            oid = hashlib.new(self.algorithm, b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
            entries.append((filename, mode, oid))
        return self.digest(entries)

    def snapshot(self):
        before = self.fingerprint()
        diff = self.git('diff', '--no-ext-diff', '--no-textconv', 'HEAD', '--')
        files = self.git('status', '--short', '--untracked-files=all')
        extras = []
        for raw in filter(None, self.git('ls-files', '-z', '--others', '--exclude-standard', binary=True).split(b'\0')):
            name = os.fsdecode(raw)
            p = self.root / name
            sensitive = p.name.startswith('.env') or p.suffix in {'.pem', '.key', '.p12'} or p.name in {'id_rsa', 'id_ed25519'}
            if sensitive or p.is_symlink() or not p.is_file() or p.stat().st_size > 100_000:
                extras.append({'file': name, 'content': '[내용 수집 제외: 민감 파일/링크/크기 제한]'})
            else:
                try:
                    extras.append({'file': name, 'content': p.read_bytes().decode('utf-8')})
                except UnicodeDecodeError:
                    extras.append({'file': name, 'content': '[바이너리 내용 제외]'})
        if before != self.fingerprint():
            raise TraceError('수집 중 파일이 변경되었습니다. 저장 후 다시 수집하세요.')
        return {'fingerprint': before, 'head': self.head(), 'files': files,
                'diff': diff[:200_000], 'diff_truncated': len(diff) > 200_000, 'untracked': extras}
