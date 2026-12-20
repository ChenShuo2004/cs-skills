"""Opt-in LaunchAgent entry point. Only publish manifest-owned prompt files."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

mirror = runpy.run_path(str(Path(__file__).with_name('sync-master-prompts.py')))
ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'cs-aigc-video/core/references/master-prompts/'
REMOTE = 'https://github.com/ChenShuo2004/cs-skills.git'


def publish(root, state, remote=REMOTE):
    def git(*args):
        return subprocess.check_output(
            ['git', '--literal-pathspecs', *args], cwd=root, timeout=90,
            env=dict(os.environ, GIT_TERMINAL_PROMPT='0')).decode().rstrip('\n')

    def check(condition, reason):
        if not condition:
            raise RuntimeError(reason)

    check(git('symbolic-ref', '--short', 'HEAD') == 'main', 'Not on main')
    for opts in [[], ['--push']]:
        check(git('remote', 'get-url', *opts, '--all', 'origin') == remote, 'Unexpected remote')
    record = state / 'github.json'
    current = json.loads((state / 'manifest.json').read_text())
    previous = json.loads(record.read_text()) if record.exists() else {}
    pending = state / 'pending-commit'
    if current == previous and not pending.exists():
        return
    git('fetch', '--quiet', 'origin', 'refs/heads/main:refs/remotes/origin/main')
    head = git('rev-parse', 'HEAD')
    base = git('rev-parse', 'origin/main')
    if pending.exists():
        sha = pending.read_text()
        if base != sha:
            check(head == sha and git('rev-parse', sha+'^') == base, 'Pending commit diverged')
            git('push', 'origin', sha + ':refs/heads/main')
            check(git('ls-remote', 'origin', 'refs/heads/main').split()[0] == sha, 'Verify failed')
        pending.unlink()
        print('Verified GitHub', sha)
        base = sha
    check(head == base, 'Local and remote main differ')
    check(not git('diff', '--cached', '--name-only', '--', PREFIX), 'Prompt edits already staged')
    paths = []
    for name in sorted(current.keys() | previous.keys()):
        path = root / PREFIX / name
        check(path.resolve() == path and path.is_relative_to(root / PREFIX)
              and '..' not in Path(name).parts, 'Unexpected path')
        if name in current:
            data = path.read_bytes()
            check(hashlib.sha256(data).hexdigest() == current[name], 'File changed during sync')
        else:
            check(not path.exists(), 'Unexpected file at deleted path')
        paths.append(PREFIX + name)
    tracked = set(git('ls-files', '-z', '--', PREFIX).split('\0'))
    paths = [p for p in paths if p in tracked or (root / p).exists()]
    if git('status', '--porcelain', '--untracked-files=all', '--', *paths):
        new = [p for p in paths if p not in tracked]
        if new:
            git('add', '--intent-to-add', '--', *new)
        git('commit', '--only', '-m', 'chore(aigc): sync Obsidian master prompts', '--', *paths)
        sha = git('rev-parse', 'HEAD')
        changed = set(git('diff', '--name-only', '-z', head, sha).split('\0')) - {''}
        check(git('rev-parse', sha+'^') == base and changed <= set(paths), 'Unexpected commit')
        mirror['write'](pending, sha.encode())
        git('push', 'origin', sha + ':refs/heads/main')
        check(git('ls-remote', 'origin', 'refs/heads/main').split()[0] == sha, 'Verify failed')
        pending.unlink()
        print('Verified GitHub', sha)
    mirror['write'](record, json.dumps(current, ensure_ascii=False).encode())


if __name__ == '__main__':
    state = mirror['STATE']
    state.mkdir(parents=True, exist_ok=True)
    with (state / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT).strip() != b'main':
            raise SystemExit('Paused outside main')
        mirror['sync'](mirror['VAULT'], mirror['DEST'], state)
        publish(ROOT, state)
