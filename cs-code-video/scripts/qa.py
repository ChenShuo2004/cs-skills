"""成片自检素材生成与视觉校验码核验（只依赖 Python 标准库 + ffmpeg/ffprobe）

用法：
  python3 scripts/qa.py out/final.mp4 [qa] [--strips 4.1,12.5] [--round 1]
  python3 scripts/qa.py --verify-log [qa] [--min-score 8]

生成：
  qa/sheet.png         每秒一帧的抽帧总览（480 宽，右上角叠印当轮随机 4 位视觉校验码）
  qa/sheet-phone.png   手机尺寸抽帧（360 宽），看字还清不清楚
  qa/strip-<t>.png     指定时间点起连续 12 帧，查快速动作/转场
  qa/cuts.txt          自动检测到的切镜时间点（默认给每个切镜点出一条 strip）
  qa/audio_wave.png    波形图 + 响度/峰值
  qa/review_log.md     追加一轮 8 项打分表模板（含待填的视觉校验码，每项 ≥8 分才能交付）

审片流程：
  1. 运行本脚本生成抽帧图与波形图；
  2. 实际打开 qa/sheet.png 读取右上角 4 位数字视觉校验码，连同 8 项真实打分写入 qa/review_log.md；
  3. 运行 `python3 scripts/qa.py --verify-log qa` 核验最新一轮校验码一致且 8 项均达标。
"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys

# 7 段数码管位图（3x5 网格，零字体依赖用 ffmpeg drawbox 绘制）
DIGIT_GRIDS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}

RUBRIC_ITEMS = (
    "开场（前 2 秒抓不抓人）",
    "手机可读（360 宽）",
    "动作（无匀速滑动/空拍）",
    "变化（每 2–4 秒有新东西）",
    "构图（主体够大、不空不挤）",
    "贴合（配色/字体/事实与 brief 一致）",
    "声画同步（重拍/音效/字幕落在动作上）",
    "辨识度（静音看懂隐喻、签名层与近期不撞款）",
)


def fr(x: str) -> float:
    a, b = x.split("/")
    return float(a) / float(b)


def run(args: list[str], **kw) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, **kw)


def build_code_drawbox_filters(code: str, cell: int = 4, margin: int = 10) -> str:
    """使用 ffmpeg drawbox 在画面右上角绘制黑底金字 4 位像素码（不依赖系统字体与 drawtext）。"""
    digit_w = 3 * cell
    gap = cell
    pad = cell * 2
    total_w = len(code) * digit_w + (len(code) - 1) * gap + pad * 2
    total_h = 5 * cell + pad * 2
    boxes = [f"drawbox=x=iw-{total_w + margin}:y={margin}:w={total_w}:h={total_h}:color=black@0.86:t=fill"]
    for idx, ch in enumerate(code):
        grid = DIGIT_GRIDS[ch]
        ox_offset = total_w + margin - pad - idx * (digit_w + gap)
        for r_idx, row in enumerate(grid):
            for c_idx, bit in enumerate(row):
                if bit == "1":
                    x_expr = f"iw-{ox_offset - c_idx * cell}"
                    y_val = margin + pad + r_idx * cell
                    boxes.append(f"drawbox=x={x_expr}:y={y_val}:w={cell}:h={cell}:color=#FFD166@0.98:t=fill")
    return ",".join(boxes)


def verify_review_log(out_dir: str, min_score: float = 8.0) -> int:
    token_path = os.path.join(out_dir, ".visual_token.json")
    log_path = os.path.join(out_dir, "review_log.md")
    if not os.path.exists(token_path) or not os.path.exists(log_path):
        print(f"QA 校验失败：缺少 {token_path} 或 {log_path}，请先运行 qa.py 生成抽帧。", file=sys.stderr)
        return 1

    token_data = json.loads(open(token_path, encoding="utf-8").read())
    expected_code = str(token_data.get("code", "")).strip()
    expected_round = str(token_data.get("round", "")).strip()

    content = open(log_path, encoding="utf-8").read()
    rounds = re.split(r"(?=^## 第\s+\S+\s+轮)", content, flags=re.M)
    rounds = [r for r in rounds if r.strip().startswith("## 第")]
    if not rounds:
        print("QA 校验失败：review_log.md 中未找到审片轮次记录。", file=sys.stderr)
        return 1

    latest = rounds[-1]
    m_round = re.match(r"^## 第\s+(\S+)\s+轮", latest.strip())
    actual_round = m_round.group(1) if m_round else ""
    if expected_round and actual_round != expected_round:
        print(f"QA 校验失败：最新轮次 ({actual_round}) 与最新抽帧轮次 ({expected_round}) 不一致。", file=sys.stderr)
        return 1

    m_code = re.search(r"视觉校验码\s*[：:]\s*([0-9]{4})\b", latest)
    if not m_code:
        print("QA 校验失败：未在最新轮次填写 4 位『视觉校验码：XXXX』（须实际查看 qa/sheet.png 右上角）。", file=sys.stderr)
        return 1
    if m_code.group(1) != expected_code:
        print(f"QA 校验失败：填写的视觉校验码 {m_code.group(1)} 与 sheet.png 实际校验码不匹配。", file=sys.stderr)
        return 1

    scores: list[tuple[str, float]] = []
    for line in latest.splitlines():
        if not line.strip().startswith("|"):
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 3 or parts[0] in ("项", "---") or set(parts[0]) <= {"-"}:
            continue
        try:
            score = float(re.findall(r"[0-9]+(?:\.[0-9]+)?", parts[1])[0])
        except IndexError:
            print(f"QA 校验失败：评分项『{parts[0]}』尚未填分。", file=sys.stderr)
            return 1
        if len(parts[2]) < 2:
            print(f"QA 校验失败：评分项『{parts[0]}』缺少具体依据说明。", file=sys.stderr)
            return 1
        scores.append((parts[0], score))

    if len(scores) < len(RUBRIC_ITEMS):
        print(f"QA 校验失败：最新轮次仅填写 {len(scores)} 项，需完整填写 {len(RUBRIC_ITEMS)} 项。", file=sys.stderr)
        return 1

    low = [(name, sc) for name, sc in scores if sc < min_score]
    if low:
        detail = "、".join(f"{n}={s:g}" for n, s in low)
        print(f"QA 未达交付线（要求 ≥{min_score:g}）：{detail}", file=sys.stderr)
        return 1

    print(json.dumps({
        "status": "passed",
        "round": actual_round,
        "visualCodeVerified": True,
        "checkedItems": len(scores),
        "minScore": min(s for _, s in scores),
    }, ensure_ascii=False))
    return 0


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return

    if sys.argv[1] == "--verify-log":
        out = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "qa"
        av = sys.argv
        opts = {av[i]: av[i + 1] for i in range(len(av) - 1) if av[i].startswith("--") and i + 1 < len(av)}
        min_sc = float(opts.get("--min-score", "8"))
        sys.exit(verify_review_log(out, min_sc))

    video = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "qa"
    av = sys.argv
    opts = {av[i]: av[i + 1] for i in range(len(av) - 1) if av[i].startswith("--") and i + 1 < len(av)}
    os.makedirs(out, exist_ok=True)

    info = json.loads(
        run([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
            "-of", "json", video,
        ], check=True).stdout
    )
    dur = float(info["format"]["duration"])
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])

    prev = open(f"{out}/review_log.md", encoding="utf-8").read() if os.path.exists(f"{out}/review_log.md") else ""
    rnd = opts.get("--round", str(prev.count("## 第") + 1))
    visual_code = f"{secrets.randbelow(9000) + 1000:04d}"
    code_filter = build_code_drawbox_filters(visual_code)

    step = max(1, round(dur / 30))  # 最多约 30 格
    cols = 6
    rows = max(1, -(-max(1, int(dur / step)) // cols))
    for name, w in (("sheet", 480), ("sheet-phone", 360)):
        vf = f"fps=1/{step},scale={w}:-1,tile={cols}x{rows}:padding=4:color=white"
        if name == "sheet":
            vf = f"{vf},{code_filter}"
        run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", vf, "-frames:v", "1", f"{out}/{name}.png"], check=True)

    with open(f"{out}/.visual_token.json", "w", encoding="utf-8") as tf:
        json.dump({"round": rnd, "code": visual_code, "video": os.path.basename(video)}, tf, ensure_ascii=False)

    log = run(["ffmpeg", "-hide_banner", "-i", video, "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"]).stderr
    cuts = [round(float(x), 2) for x in re.findall(r"pts_time:([0-9.]+)", log)]
    open(f"{out}/cuts.txt", "w", encoding="utf-8").write("\n".join(map(str, cuts)))
    strips = (
        [float(x) for x in opts["--strips"].split(",")]
        if "--strips" in opts
        else ([max(0.0, c - 0.2) for c in cuts[:6]] or [round(dur * k, 1) for k in (0.25, 0.5, 0.75)])
    )
    for t in strips:
        run([
            "ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", video,
            "-vf", "scale=320:-1,tile=12x1", "-frames:v", "1", f"{out}/strip-{t:.1f}.png",
        ], check=True)

    loud = "无音轨"
    if has_audio:
        r = run(["ffmpeg", "-hide_banner", "-i", video, "-af", "loudnorm=print_format=json", "-f", "null", "-"]).stderr
        if "{" in r and "}" in r:
            m = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
            loud = f"{m['input_i']} LUFS / 真峰值 {m['input_tp']} dBTP"
        run([
            "ffmpeg", "-v", "error", "-y", "-i", video,
            "-filter_complex", "showwavespic=s=1600x240:split_channels=0",
            "-frames:v", "1", f"{out}/audio_wave.png",
        ], check=True)

    rows_md = "\n".join(f"| {item} |  |  |" for item in RUBRIC_ITEMS)
    with open(f"{out}/review_log.md", "a", encoding="utf-8") as f:
        f.write(
            f"\n## 第 {rnd} 轮 · {os.path.basename(video)}\n\n"
            f"规格：{v['width']}×{v['height']} · {fr(v['r_frame_rate']):.0f}fps · {dur:.1f}s · 声音 {loud} · 切镜 {len(cuts)} 处\n"
            f"视觉校验码：（打开 qa/sheet.png 读取右上角 4 位数字填入此处）\n\n"
            f"| 项 | 分 | 依据 |\n"
            f"|---|---|---|\n"
            f"{rows_md}\n\n"
            f"最严重的 3 个问题（时间点 + 改法）：\n"
            f"1.\n2.\n3.\n"
        )
    visible_files = sorted(fn for fn in os.listdir(out) if not fn.startswith("."))
    print(f'规格 {v["width"]}x{v["height"]} {dur:.1f}s | 声音 {loud} | 切镜 {cuts[:10]}{"…" if len(cuts) > 10 else ""}')
    print("已生成：", ", ".join(visible_files))


if __name__ == "__main__":
    main()
