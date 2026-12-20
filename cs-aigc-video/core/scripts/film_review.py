"""Local shot evidence and revision tracking. No generation or upload."""
import argparse
import json
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from check_shot_plan import check, require, seconds
from project import digest, load, local


def run(*cmd):
    result = subprocess.run(cmd, capture_output=True)
    require(not result.returncode, result.stderr.decode(errors="replace")[-600:] or "媒体工具失败")
    return result.stdout


def layout(plan):
    check(plan)
    return [dict(node=n["id"], shot=s["id"], start=s["start"], end=s["end"],
                 local_start=round(s["start"]-n["shots"][0]["start"],6),
                 lines=s["lines"], assets=s["assets"])
            for n in plan["nodes"] for s in n["shots"]]


def capture(root, movie, version, previous=None, silent=False):
    root = root.resolve()
    require(re.fullmatch(r"v[\w.-]+", version), "版本须以 v 开头")
    target = local(root, "review/"+version)
    require(not target.exists(), "版本已存在，请另存新版本")
    src, plan = local(root,movie), local(root,"shot-plan.json")
    before = [digest(src),digest(plan)]
    rows = layout(load(plan))
    streams = json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",str(src)))
    video = next((s for s in streams["streams"] if s["codec_type"]=="video"
                  and not s.get("disposition",{}).get("attached_pic")),None)
    require(video, "没有视频轨")
    rate = float(Fraction(video["avg_frame_rate"]))
    require(rate>0, "帧率无效")
    audio = any(s["codec_type"]=="audio" for s in streams["streams"])
    duration = float(video.get("duration") or streams["format"]["duration"])
    require(abs(duration-rows[-1]["end"]) <= 1/rate+1e-6, "成片与分镜相差超过一帧，先对齐最终剪辑时码")
    require(audio or silent, "缺音轨，确认是无声片才使用 --silent")
    require(not silent or not any(r["lines"] for r in rows), "有台词的分镜不能声明无声")
    args = ["ffmpeg","-nostdin","-v","error","-xerror"]
    mapping = f"0:{video['index']}"
    run(*args,"-i",str(src),"-map",mapping,"-map","0:a?","-f","null","-")
    record = dict(version=version,movie=movie,media_hash=before[0],plan_hash=before[1],
                  duration=duration,fps=rate,size=[video["width"],video["height"]],
                  audio=audio,shots=rows,issues=[],previous=previous)
    if previous:
        require(previous.endswith("/review.json"),"需要上一版 review.json")
        old = local(root,previous)
        prior = load(old)
        record["previous_hash"] = digest(old)
        record["issues"] = [dict(x,status="recheck",verification="") for x in prior["issues"]]
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        tmp = Path(folder)
        for i,row in enumerate(rows,1):
            a,b = row["start"],row["end"]
            gap = min((b-a)/4,1/rate)
            row.update(visual="",sound="",frames=[])
            for j,t in enumerate([a+gap,(a+b)/2,b-gap]):
                name = f"{i:03d}-{j}.jpg"
                run(*args,"-ss",f"{t:.6f}","-i",str(src),"-map",mapping,
                    "-frames:v","1","-q:v","2",str(tmp/name))
                require((tmp/name).stat().st_size, f"{name} 取帧失败")
                row["frames"].append(dict(at=t,file=name,sha=digest(tmp/name)))
        require(before == [digest(src),digest(plan)],"取证期间源文件变化")
        (tmp/"review.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        tmp.rename(target)
    return target/"review.json"


def pending(root, path, files=None):
    root = root.resolve()
    rec = load(local(root,path))
    movie = rec["movie"]
    require(path == f"review/{rec['version']}/review.json", "审片记录版本路径不符")
    if files is not None:
        require(movie in files, "成片须登记在当前阶段")
    require(digest(local(root,movie))==rec["media_hash"],"成片已替换，请新建版本")
    plan = local(root,"shot-plan.json")
    require(digest(plan)==rec["plan_hash"],"分镜变化，请重新取证")
    expected = layout(load(plan))
    require(len(expected)==len(rec["shots"]), "缺少镜头记录")
    tasks = []
    for i,(row, ref) in enumerate(zip(rec["shots"],expected),1):
        require(all(row[k]==v for k,v in ref.items()), "镜头编号或时码不符")
        require(len(row["frames"])==3,"取证帧不齐")
        for j,frame in enumerate(row["frames"]):
            require(frame["file"]==f"{i:03d}-{j}.jpg","取证帧编号不符")
            p = local(root,str(Path(path).parent/frame["file"]))
            require(digest(p)==frame["sha"],"取证帧变化 "+str(p))
        for key in (["visual","sound"] if rec["audio"] else ["visual"]):
            if not row[key].strip():
                tasks.append(row["shot"]+(" 待看画面" if key=="visual" else " 待听原声"))
    issues = {x["id"]:x for x in rec["issues"]}
    require(len(issues)==len(rec["issues"]), "问题编号重复")
    if rec.get("previous"):
        old = local(root,rec["previous"])
        require(digest(old)==rec["previous_hash"],"上一版审片记录已变动")
        require(all(x["id"] in issues for x in load(old)["issues"]), "遗漏旧版问题")
    for key,x in issues.items():
        require(key.strip() and all(x[k].strip() for k in ("observed","fix","accept")), "问题缺少证据、修法或验收标准")
        t = seconds(x["at"])
        shot = next((r for r in expected if r["start"] <= t < r["end"]),None)
        require(shot and x["shot"]==shot["shot"],f"{key} 问题时码与镜号不符")
        require(x["status"] in ("open","recheck","verified","accepted"),"问题状态无效")
        if x["status"] in ("open","recheck") or not x.get("verification","").strip():
            i = expected.index(shot)
            adjacent = "、".join(s["shot"] for s in expected[max(0,i-1):i+2])
            offset = t-seconds(shot["start"])+seconds(shot["local_start"])
            tasks.append(f"{key} {shot['node']}/{shot['shot']} 全片 {t}s，节点 {offset}s "
                         f"{x['observed']} → {x['fix']}，验收 {x['accept']}，连看 {adjacent}")
    return tasks


def clip(root, path, at, out):
    root = root.resolve()
    rec = load(local(root,path))
    src = local(root,rec["movie"])
    require(digest(src)==rec["media_hash"], "成片已替换")
    require(0 <= at < rec["duration"], "回放时间越界")
    require(out.suffix.lower()==".mp4", "回放输出须为 mp4")
    start = max(0,at-1)
    run("ffmpeg","-nostdin","-n","-v","error","-ss",str(start),"-i",str(src),
        "-t",str(min(rec["duration"],at+1)-start),"-map","0:V:0","-map","0:a:0?",
        "-c:v","libx264","-crf","16","-c:a","aac",str(out.resolve()))
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    sub = cli.add_subparsers(dest="cmd",required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("movie")
    cap.add_argument("version")
    cap.add_argument("--previous")
    cap.add_argument("--silent",action="store_true")
    sub.add_parser("check").add_argument("record")
    replay = sub.add_parser("clip")
    replay.add_argument("record")
    replay.add_argument("at",type=float)
    replay.add_argument("out",type=Path)
    args = cli.parse_args()
    try:
        if args.cmd == "capture":
            print(capture(args.root,args.movie,args.version,args.previous,args.silent))
        elif args.cmd == "clip":
            print(clip(args.root,args.record,args.at,args.out))
        else:
            items = pending(args.root,args.record)
            print("\n".join(items) if items else "记录齐备，仍须用户验收")
            raise SystemExit(int(bool(items)))
    except (ValueError,OSError,KeyError,TypeError,AttributeError,ZeroDivisionError) as exc:
        cli.error(str(exc))
