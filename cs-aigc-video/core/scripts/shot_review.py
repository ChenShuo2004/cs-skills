"""python3 core/scripts/shot_review.py INPUT.json NEW_DIRECTORY [--plan]"""
import argparse
import base64
import json
import re
from html import escape
from pathlib import Path

from export_pdf_bible import export_pdf

CSS = """
@page{size:A4;margin:17mm 18mm}
body{margin:0;font:15px/1.7 "PingFang SC",sans-serif;color:#193438}
section+section{break-before:page}
header{border-top:5px solid #195953;padding-top:12px;color:#976331;letter-spacing:2px}
h1{font-size:32px;margin:22px 0 12px}
h2{font-size:19px;color:#14655c;margin:22px 0 6px;break-after:avoid}
p{margin:7px 0} h1+p{background:#edf4f1;padding:14px}
img{display:block;max-width:100%;max-height:83mm;margin:auto}
figure{break-inside:avoid;margin:14px 0;border-bottom:1px solid #bed2cb;padding-bottom:8px}
"""


def render(source, dest, name):
    pages = []
    for i, part in enumerate(re.split(r'^# ', source, flags=re.M)[1:], 1):
        body = [f'<header>CS　/　AIGC　　 {escape(name)}　　 {i:02}</header>']
        for j, line in enumerate(part.splitlines()):
            if not line:
                continue
            if line.startswith('!['):
                caption, uri = line[2:-1].split('](', 1)
                body.append(f'<figure><img src="{escape(uri)}">{escape(caption)}</figure>')
                continue
            tag = 'h1' if not j else 'h2' if line.startswith('## ') else 'p'
            body.append(f'<{tag}>{escape(line.removeprefix("## "))}</{tag}>')
        pages.append('<section>' + ''.join(body) + '</section>')
    base = dest / name
    base.with_suffix('.md').write_text(source, encoding='utf8')
    html = base.with_suffix('.html')
    style = CSS
    if '附件' in name:
        style += 'body{font:14px/1.45 "PingFang SC",sans-serif}h2{margin:11px 0 3px;font-size:16px}p{margin:4px 0}h1{margin:12px 0 8px;font-size:25px}'
    html.write_text('<!doctype html><meta charset=utf-8><style>'+style+'</style>'+''.join(pages), encoding='utf8')
    export_pdf(html, base.with_suffix('.pdf'), None)


def build(data, root, internal):
    ids, sections, missing = set(), [], []
    for clip in data['clips']:
        vid, length = clip['id'], clip['duration']
        if not re.fullmatch(r'V[0-9]+', vid) or vid in ids or type(length) != int or not 4 <= length <= 30:
            raise ValueError(vid)
        ids.add(vid)
        start = clip['start']
        sections.append(f"# {vid}　{clip['scene']}\n成片 {start}–{start+length} 秒　/　片内 {length} 秒")

        def asset(label, file):
            if not file or file not in clip['approved']:
                missing.append(label)
                sections.append(label + '　待补图或待审核')
                return
            path = root / file
            ext = path.suffix.lower()
            if ext not in ('.png', '.jpg', '.jpeg'):
                raise ValueError(file)
            mime = 'png' if ext == '.png' else 'jpeg'
            payload = base64.b64encode(path.read_bytes()).decode()
            sections.append(f'![{label}](data:image/{mime};base64,{payload})')

        if clip['motion'] or clip.get('map'):
            asset(vid+' 移动图', clip['map'])
        cursor = 0
        for sid, a, b, action, file in clip['shots']:
            if sid in ids or not re.fullmatch(vid+r'-[0-9]+', sid) or a != cursor or not a < b:
                raise ValueError(sid)
            ids.add(sid)
            cursor = b
            sections.append(f'## {sid}　{a}–{b} 秒\n{action}')
            asset(sid, file)
        if cursor != length:
            raise ValueError(vid+' 时长不闭合')
        if internal:
            sections.append('## 制作记录\n'+clip['internal'])
    if not ids:
        raise ValueError('缺少视频')
    sections[0] = sections[0].replace('# ', '## ', 1)
    for item in data['rounds']:
        sections.append(f"# {item['id']}　修改确认\n{item['public']}")
        for n, (target, change, state) in enumerate(item['items'], 1):
            if target not in ids:
                raise ValueError(target)
            sections.append(f"## {item['id']}-{n:02}　{target}　{state}\n{change}")
        if internal:
            sections.append('## 制作影响\n'+item['internal'])
        sections.append('## 本轮回复草稿\n请核对以上修改范围。如有遗漏，请一并补充。我们将在范围确认后安排修改。\n确认人 __________　日期 __________　意见 __________________')
    status = f'草案 · {len(missing)} 处图像待补或待审' if missing else '图像已登记 · 待人工复核'
    return f"# {data['title']}　{data['version']}\n{status}\n"+'\n'.join(sections)+'\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--plan', action='store_true')
    args = parser.parse_args()
    project = json.loads(args.input.read_text(encoding='utf8'))
    outputs = {name: build(project, args.input.parent, flag)
               for name, flag in [('客户分镜附件', False), ('内部分镜附件', True)]}
    if args.plan:
        outputs['分镜与交付方案'] = (Path(__file__).resolve().parents[1]/'references/shot-review.md').read_text(encoding='utf8')
    args.dest.mkdir(parents=True, exist_ok=False)
    for title, document in outputs.items():
        render(document, args.dest.resolve(), title)
