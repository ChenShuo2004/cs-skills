"""Local storyboard sheets and silent 25 fps timing previews. No model calls."""
import argparse
import json
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps

from check_shot_plan import require
from director_book import prepare

SIZE = {"16:9":(1920,1080), "9:16":(1080,1920), "1:1":(1080,1080),
        "4:3":(1440,1080), "3:4":(1080,1440), "21:9":(2520,1080)}
FPS = 25
INK = "#17232c"
GOLD = "#ffcf86"


def frame(t):
    return int((Decimal(str(t))*FPS).to_integral_value(rounding=ROUND_HALF_UP))


def font(size):
    for path in ("/System/Library/Fonts/STHeiti Medium.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                 "C:/Windows/Fonts/msyh.ttc"):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise ValueError("需要中文字体 STHeiti、Noto Sans CJK 或微软雅黑")


def caption(canvas, text, y, size, color="white"):
    draw = ImageDraw.Draw(canvas)
    face = font(size)
    while draw.textlength(text, font=face) > canvas.width-64 and size > 16:
        size -= 2
        face = font(size)
    require(draw.textlength(text, font=face) <= canvas.width-64, "文字过长，请按台词账本拆段")
    draw.text((canvas.width//2,y),text,font=face,fill=color,anchor="mm")


def timeline(data, mode):
    plan, assets, direction, ledger, book, _, report = data
    rows = []
    for node in plan["nodes"]:
        base = Decimal(str(node["shots"][0]["start"]))
        cues = [(frame(base+Decimal(str(p["start"]))),frame(base+Decimal(str(p["end"]))),
                 line["speaker"]+"　"+p["text"]) for line in ledger["lines"]
                for p in line["parts"] if p["node"] == node["id"]]
        require(all(b>a for a,b,_ in cues), "台词短于可显示帧")
        for sh in node["shots"]:
            key = sh["_board"]
            a,b = frame(sh["start"]),frame(sh["end"])
            require(b>a, sh["id"]+" 不足一帧")
            ready = report["assets"][key] == "可复用"
            if mode == "client":
                require(key in book["public_assets"], key+" 未获外发许可")
            if mode in ("client","internal"):
                require(ready, key+" 分镜缺失、未审或已变更")
            path = assets[key].get("file") if ready else None
            if mode == "grid" and assets[key]["status"] in ("generated","self_checked"):
                path = assets[key].get("file")
            rows.append(dict(node=node["id"],shot=sh["id"],asset=key,start=a,end=b,
                             path=path,ready=ready,cues=cues,
                             actions=[s["action"] for s in direction["nodes"][node["id"]]["timeline"]
                                      if s["shot"] == sh["id"]]))
    return rows


def still(row, size, client):
    w,h = size
    img = Image.new("RGB",size,INK)
    if row["path"]:
        with Image.open(row["path"]) as src:
            pic = ImageOps.contain(ImageOps.exif_transpose(src).convert("RGB"),
                                   (w,h-156),Image.Resampling.LANCZOS)
            img.paste(pic,((w-pic.width)//2,(h-pic.height)//2))
    else:
        caption(img,"缺图 · 仅供内部核对节奏",h//2-100,48,GOLD)
        for i,action in enumerate(row["actions"][:4]):
            caption(img,action,h//2+i*62,36)
    if not client:
        caption(img,f"{row['node']}   /   {row['shot']}      {row['start']/FPS:g} – {row['end']/FPS:g} s",40,30,GOLD)
    return img


def sheets(rows, folder, size):
    folder.mkdir()
    for index,node in enumerate(dict.fromkeys(r["node"] for r in rows),1):
        group = [r for r in rows if r["node"] == node]
        for page in range(0,len(group),6):
            batch = group[page:page+6]
            sheet = Image.new("RGB",(1600,120+520*((len(batch)+1)//2)),"#f8f2e8")
            caption(sheet,node+"　构图初审 · 内部使用",56,38,INK)
            for i,r in enumerate(batch):
                pic = still(r,size,False)
                pic.thumbnail((760,470))
                x,y = 400+800*(i%2),120+520*(i//2)
                sheet.paste(pic,(x-pic.width//2,y))
                ImageDraw.Draw(sheet).text((x,y+487),r["shot"]+("　已审" if r["ready"] else "　待确认"),
                                           font=font(22),anchor="mm",fill=INK)
            sheet.save(folder/f"{index:03}-{page//6+1}.jpg",quality=92)


def render(rows, folder, size, mode):
    client = mode == "client"
    movie = folder/("客户分镜预演.mp4" if client else "内部节奏草案.mp4" if mode=="draft" else "导演分镜预演.mp4")
    with TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        entries = ["ffconcat version 1.0"]
        count = 0
        for r in rows:
            img = still(r,size,client)
            start,end = r["start"],r["end"]
            points = sorted({start,end} | {x for a,b,_ in r["cues"] for x in (a,b) if start<x<end})
            for a,b in zip(points,points[1:]):
                pic = img.copy()
                line = next((text for x,y,text in r["cues"] if x<=a<y),"")
                caption(pic, line or ("" if client else "分镜预演   /   无声"),size[1]-40,32)
                if client:
                    caption(pic,"分镜预演   /   非成片",40,26,GOLD)
                count += 1
                pic.save(tmp/f"{count}.png")
                entries.extend([f"file '{count}.png'",f"duration {(b-a)/FPS:.2f}"])
        entries.append(f"file '{count}.png'")
        (tmp/"frames.txt").write_text("\n".join(entries)+"\n")
        total = rows[-1]["end"]
        subprocess.run(["ffmpeg","-v","error","-nostdin","-f","concat","-i",str(tmp/"frames.txt"),
                        "-vf","fps=25","-frames:v",str(total),"-an","-c:v","libx264","-preset","veryfast",
                        "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],check=True)
        result = json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams",
                                                      "-of","json",str(movie)]))["streams"]
        require(len(result)==1 and int(result[0]["nb_read_frames"])==total and result[0]["avg_frame_rate"]=="25/1",
                "预演帧数或帧率不符")


def build(root, out, mode):
    require(not out.exists(),"请另存新版本")
    data = prepare(root, True)
    rows = timeline(data,mode)
    size = SIZE[data[2]["aspect"]]
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/"preview"
        stage.mkdir()
        if mode != "client":
            sheets(rows,stage/"分镜总览",size)
            report = dict(version=data[4]["version"],fps=FPS,mode=mode,
                          shots=[{k:r[k] for k in ("node","shot","asset","start","end","ready")} for r in rows],
                          inputs={k:v["signature"] for k,v in data[-1]["nodes"].items()})
            (stage/"预演时码.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        if mode != "grid":
            render(rows,stage,size,mode)
        current = prepare(root,True)
        require(data[-1]["signatures"] == current[-1]["signatures"] and rows == timeline(current,mode), "导出期间分镜发生变化")
        require(not out.exists(),"目标目录已存在")
        stage.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--mode",choices=["grid","draft","internal","client"],default="internal")
    args = parser.parse_args()
    try:
        build(args.project.resolve(),args.out.resolve(),args.mode)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
