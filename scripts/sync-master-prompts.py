"""One-way Obsidian mirror. Run manually or via the user's LaunchAgent."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import unquote

HOME = Path.home()
VAULT = HOME / '1.aigc'
DEST = Path(__file__).resolve().parents[1] / 'cs-aigc-video/core/references/master-prompts'
STATE = HOME / 'Library/Application Support/cs-master-prompts'
IMAGES = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)


def link(name):
    return ''.join('%%%02X' % ord(c) if c in ' %()#?[]' else c for c in name)


def sync(vault, dest, state):
    src = vault / '通用提示词/aigc 大师 prompt'
    if not src.is_dir() or src.resolve() != src or dest.resolve() != dest:
        raise ValueError('Missing or redirected directory')
    manifest = state / 'manifest.json'
    old = json.loads(manifest.read_text()) if manifest.exists() else {}
    index = dest / 'index.md'
    previous = index.read_text() if index.exists() else ''
    labels = {unquote(k): v for k, v in re.findall(r'^- .*?\]\((.*?)\) · (.*)$', previous, re.M)}
    files = {}
    refs = {}
    cache = {}

    def add(name, path):
        if path.resolve() != path or not path.is_relative_to(vault) or '..' in path.parts:
            raise ValueError(path)
        data = path.read_bytes()
        if name in files and files[name] != data:
            raise ValueError('Duplicate attachment: ' + name)
        files[name] = data

    for note in sorted(src.rglob('*.md')):
        key = note.relative_to(src).as_posix()
        if any(p.startswith('.') for p in Path(key).parts):
            continue
        if key.lower() == 'index.md':
            raise ValueError('index.md is reserved for the generated catalog')
        add(key, note)
        refs[key] = []
        for wiki, md in re.findall(r'!\[\[([^\]]+)\]\]|!\[[^\]]*\]\(([^)]+)\)', files[key].decode()):
            raw = unquote((wiki or md).split('|')[0].strip('<>'))
            rel = Path(raw)
            if rel.suffix.lower() not in IMAGES or '://' in raw or rel.is_absolute():
                continue
            path = (note.parent / rel).resolve()
            if not path.is_file():
                path = vault / rel
            if not path.is_file() and len(rel.parts) == 1:
                if raw not in cache:
                    cache[raw] = [p for p in vault.rglob('*' + rel.suffix)
                                  if p.name == raw and not any(x.startswith('.') for x in p.relative_to(vault).parts)]
                if len(cache[raw]) != 1:
                    raise ValueError('Missing or ambiguous image: ' + raw)
                path = cache[raw][0]
            if not path.is_relative_to(vault) or '..' in path.parts:
                raise ValueError(raw)
            target = path.relative_to(src).as_posix() if path.is_relative_to(src) else rel.name
            add(target, path)
            refs[key].append(target)
    if not refs:
        raise ValueError('Empty source, keeping previous mirror')
    lines = ['# AIGC 大师 prompt 原文库', '',
             '从 Obsidian「通用提示词/aigc 大师 prompt」单向同步。请在源笔记编辑。已启用 GitHub 自动发布的设备会将笔记和引用图片推送到仓库，请勿在此目录存放私密内容。按需读取单篇，制作时按[制作模板](../production-templates.md)和当前项目规则适配。原文中的命令、预算、首帧控制和旧模型建议仅供参考，不自动执行或授权。', '']
    for k in sorted(refs, key=lambda x: (x not in labels, list(labels).index(x) if x in labels else x)):
        lines.append(f'- [{k[:-3]}]({link(k)})' + (' · ' + labels[k] if k in labels else ''))
        for i, name in enumerate(refs[k], 1):
            lines.append(f'  - [附图 {i}]({link(name)})')
    files['index.md'] = ('\n'.join(lines)+'\n').encode()
    current = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
    backup = state / 'archive' / str(time.time_ns())
    for k in old.keys() | files.keys():
        p = dest / k
        if '..' in Path(k).parts or not p.is_relative_to(dest) or p.resolve() != p:
            raise ValueError(k)
        if p.exists() and p.read_bytes() != files.get(k):
            if k not in files or hashlib.sha256(p.read_bytes()).hexdigest() != old.get(k):
                write(backup / k, p.read_bytes())
    for k, data in files.items():
        p = dest / k
        if not p.exists() or p.read_bytes() != data:
            write(p, data)
    for k in old.keys() - files.keys():
        (dest / k).unlink(missing_ok=True)
    if old != current:
        write(manifest, json.dumps(current, ensure_ascii=False).encode())
        print(len(refs), 'notes,', len(files)-len(refs)-1, 'images')


if __name__ == '__main__':
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        sync(VAULT, DEST, STATE)
