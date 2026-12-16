#!/usr/bin/env python3
"""Create the portable IDE demo once; preserve all work on later launches."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo import run
from agenttrace.service import Service


def prepare():
    repo = ROOT / 'demo-output' / 'title-project'
    if repo.exists():
        # Check the repository and its stored identities without modifying code.
        result = Service(repo).listing()
        print(json.dumps({'repo': str(repo.resolve()), 'preserved': True,
                          'cards': len(result['cards'])}, ensure_ascii=False))
    else:
        result = run(ROOT / 'demo-output', repo_path=repo)
        print(json.dumps({'repo': result['repo'], 'preserved': False,
                          'cards': 2}, ensure_ascii=False))


if __name__ == '__main__':
    prepare()
