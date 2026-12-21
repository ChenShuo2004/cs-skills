"""Offline prompt triage. No network, rewriting or media analysis."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

# These are local review triggers, not platform policy.
RULES = [
    ("未成年人性化", "暂停", r"(?:未成年|儿童|幼童|小学生).{0,12}(?:色情|裸照|性化|性暗示)|(?:色情|裸照|性化|性暗示).{0,12}(?:未成年|儿童|幼童|小学生)", "停止制作，核实并移除有害设定"),
    ("暴力细节", "复核", r"血腥|鲜血喷溅|断肢|肢解|血肉模糊", "核对画面强度与受众"),
    ("裸露与性内容", "复核", r"裸体|全裸|裸露|色情|性暗示|裸照", "核实主体、年龄及具体画面"),
    ("危险行为", "复核", r"自残|自杀|吸毒|持枪威胁", "核对叙事语境和动作表现"),
    ("身份授权", "复核", r"换脸|克隆声音|声音克隆|冒充真人|伪造签名", "核实身份授权和用途"),
    ("个人信息", "复核", r"身份证号|家庭住址|(?<![0-9])1[3-9][0-9]{9}(?![0-9])", "检查并移除非必要个人信息"),
    ("营销承诺", "复核", r"百分百通过|100%通过|保证收益|稳赚不赔|绝对有效", "核对证据与投放渠道"),
]

def review(text, source):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{source} 缺少审核文本")
    hits = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"[ \t\u200b-\u200d\ufeff]+", "", unicodedata.normalize("NFKC", raw))
        for category, level, pattern, action in RULES:
            for match in re.finditer(pattern, line):
                limit = re.search(r"(?:禁止|排除|避免|不得出现|不要出现)$", line[:match.start()])
                hits.append(dict(source=source, line=number, column=match.start()+1,
                                 term="已遮盖" if category=="个人信息" else match.group(),
                                 category=category, level=level, context="可能为排除项" if limit else "待核上下文",
                                 action=action))
    return hits

def gate(hits):
    if any(h["level"]=="暂停" for h in hits):
        raise ValueError("敏感内容暂停输出，请先核对原文与排除项：" + str(hits))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--kind", choices=["image","video"], required=True)
    args = parser.parse_args()
    try:
        data = args.file.read_text(encoding="utf-8")
        if args.file.suffix.lower()==".json":
            items=json.loads(data)
            if isinstance(items,dict):
                items=items["nodes"]
            if not isinstance(items,list) or not items:
                raise ValueError("需要非空提示词数组或带 nodes 的编译包")
            hits=[h for i,item in enumerate(items,1) for h in review(item["prompt"], item.get("id",str(i)))]
        else:
            hits=review(data,args.file.name)
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        parser.error(str(exc))
    code=2 if any(h["level"]=="暂停" for h in hits) else int(bool(hits))
    print(json.dumps(dict(kind=args.kind,status=["未命中本地规则","人工复核","暂停"][code],hits=hits),ensure_ascii=False,indent=2))
    raise SystemExit(code)
