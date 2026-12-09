#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""CS PPT 双层质检工具：离线静态契约检查（纯标准库）+ 1920x1080 真实浏览器视口几何溢出检查。"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlparse

CSS_URL_RE = re.compile(r"url\(\s*['\"]?([^'\")\s]+)['\"]?\s*\)")
SKIP_SCHEMES = ("http://", "https://", "data:", "blob:", "mailto:", "javascript:", "#")
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
}


def maybe_reexec_with_offline_uv(script_path: Path, argv: list[str]) -> int | None:
    if os.environ.get("CS_PPT_UV_REEXEC") == "1":
        return None
    uv_bin = shutil.which("uv")
    if not uv_bin:
        return None
    probe = subprocess.run(
        [uv_bin, "run", "--offline", "--script", str(script_path), "--help"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if probe.returncode != 0:
        return None
    env = {**os.environ, "CS_PPT_UV_REEXEC": "1"}
    proc = subprocess.run([uv_bin, "run", "--offline", "--script", str(script_path), *argv], env=env, check=False)
    return proc.returncode


def find_local_browser() -> str | None:
    env_bin = os.environ.get("CS_PPT_BROWSER")
    if env_bin and Path(env_bin).exists():
        return env_bin
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("PROGRAMFILES", "")
    for base in filter(None, [local_app, prog_files]):
        candidates.append(str(Path(base) / "Google/Chrome/Application/chrome.exe"))
        candidates.append(str(Path(base) / "Microsoft/Edge/Application/msedge.exe"))
    for binary in ("google-chrome", "chromium", "chromium-browser", "msedge"):
        which_path = shutil.which(binary)
        if which_path:
            candidates.append(which_path)
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def is_local_asset_ref(ref: str) -> bool:
    val = ref.strip()
    if not val or val.startswith(SKIP_SCHEMES) or "${" in val or "{{" in val:
        return False
    parsed = urlparse(val)
    return parsed.scheme == ""


class SlideStaticParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.slides: list[dict] = []
        self.asset_refs: list[str] = []
        self.external_fonts: list[str] = []
        self._slide_stack: list[tuple[str, int, dict]] = []
        self._depth = 0
        self._ignore_text_depth = 0
        self._heading_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        is_void = tag_l in VOID_TAGS
        if not is_void:
            self._depth += 1
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())

        if tag_l in {"script", "style"} and not is_void:
            self._ignore_text_depth += 1

        if tag_l == "link":
            href = attr_map.get("href", "")
            if "fonts.googleapis.com" in href or "fonts.gstatic.com" in href:
                self.external_fonts.append(href)

        for attr_name in ("src", "poster"):
            val = attr_map.get(attr_name, "")
            if is_local_asset_ref(val):
                self.asset_refs.append(val)

        style_inline = attr_map.get("style", "")
        for match in CSS_URL_RE.findall(style_inline):
            if is_local_asset_ref(match):
                self.asset_refs.append(match)

        if "slide" in classes and not self._slide_stack and not is_void:
            slide_info = {
                "index": len(self.slides) + 1,
                "id": attr_map.get("id", ""),
                "data_title": attr_map.get("data-title", "").strip(),
                "tone": attr_map.get("data-tone", "").strip(),
                "layout": attr_map.get("data-layout", "").strip(),
                "speak": attr_map.get("data-speak", "").strip(),
                "headings": [],
                "text_parts": [],
                "li_count": 0,
                "beats": 0,
            }
            self.slides.append(slide_info)
            self._slide_stack.append((tag_l, self._depth, slide_info))
        elif self._slide_stack:
            cur_slide = self._slide_stack[-1][2]
            if tag_l == "li":
                cur_slide["li_count"] += 1
            if "beat-el" in classes:
                try:
                    beat_num = int(attr_map.get("data-beat", "1"))
                except ValueError:
                    beat_num = 1
                cur_slide["beats"] = max(cur_slide["beats"], beat_num)
            if tag_l in {"h1", "h2", "h3"} and not is_void:
                self._heading_depth += 1
                cur_slide["_cur_heading"] = []

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in VOID_TAGS:
            return
        if tag_l in {"script", "style"} and self._ignore_text_depth > 0:
            self._ignore_text_depth -= 1

        if self._slide_stack:
            cur_slide = self._slide_stack[-1][2]
            if tag_l in {"h1", "h2", "h3"} and self._heading_depth > 0:
                self._heading_depth -= 1
                heading_text = "".join(cur_slide.pop("_cur_heading", [])).strip()
                if heading_text:
                    cur_slide["headings"].append(heading_text)
            open_tag, open_depth, _ = self._slide_stack[-1]
            if tag_l == open_tag and self._depth == open_depth:
                self._slide_stack.pop()

        self._depth = max(0, self._depth - 1)

    def handle_data(self, data: str) -> None:
        if self._ignore_text_depth > 0:
            return
        if self._slide_stack:
            cur_slide = self._slide_stack[-1][2]
            cleaned = re.sub(r"\s+", " ", data)
            if cleaned.strip():
                cur_slide["text_parts"].append(cleaned.strip())
            if self._heading_depth > 0 and "_cur_heading" in cur_slide:
                cur_slide["_cur_heading"].append(cleaned)


def inspect_static(
    html_path: Path,
    *,
    max_chars: int = 450,
    max_items: int = 12,
    require_notes: bool = False,
) -> dict:
    html_path = html_path.resolve()
    raw = html_path.read_text(encoding="utf-8")
    parser = SlideStaticParser()
    parser.feed(raw)

    # Also check CSS url(...) inside <style> blocks
    for style_block in re.findall(r"<style\b[^>]*>([\s\S]*?)</style>", raw, flags=re.IGNORECASE):
        for ref in CSS_URL_RE.findall(style_block):
            if is_local_asset_ref(ref):
                parser.asset_refs.append(ref)

    errors: list[str] = []
    warnings: list[str] = []

    if not parser.slides:
        errors.append("未检测到任何 .slide 幻灯片节点")

    seen_ids: set[str] = set()
    notes_count = 0
    slide_summaries: list[dict] = []

    for s in parser.slides:
        idx = s["index"]
        sid = s["id"]
        if sid:
            if sid in seen_ids:
                errors.append(f"第 {idx} 页存在重复 id: #{sid}")
            seen_ids.add(sid)
        else:
            warnings.append(f"第 {idx} 页缺少独立 id（建议 #slide-{idx}）")

        full_text = " ".join(s["text_parts"])
        char_count = len(re.sub(r"\s+", "", full_text))
        title = s["data_title"] or (s["headings"][0] if s["headings"] else "")
        if not title:
            warnings.append(f"第 {idx} 页缺少标题（无 h1/h2/h3 或 data-title）")

        if char_count > max_chars:
            warnings.append(f"第 {idx} 页文字密度偏高（{char_count} 字 > {max_chars} 字），建议拆页或转对照表")
        if s["li_count"] > max_items:
            warnings.append(f"第 {idx} 页列表项过多（{s['li_count']} 条 > {max_items} 条）")

        if s["speak"]:
            notes_count += 1
        elif require_notes:
            errors.append(f"第 {idx} 页缺少 data-speak 演讲者备注")

        slide_summaries.append(
            {
                "index": idx,
                "id": sid,
                "title": title,
                "tone": s["tone"],
                "layout": s["layout"],
                "chars": char_count,
                "list_items": s["li_count"],
                "beats": s["beats"],
                "has_notes": bool(s["speak"]),
            }
        )

    # Rhythm & Layout Lock checks when tone/layout attributes are present
    tones = [s["tone"] for s in parser.slides if s["tone"]]
    if len(tones) == len(parser.slides) and len(tones) >= 3:
        streak = 1
        for i in range(1, len(tones)):
            streak = streak + 1 if tones[i] == tones[i - 1] else 1
            if streak >= 3:
                warnings.append(
                    f"第 {i + 1} 页连续 {streak} 页使用相同底色 ({tones[i]})，建议穿插浅色/深色/破局色页打破视觉疲劳"
                )
    layouts = [s["layout"] for s in parser.slides if s["layout"]]
    if len(layouts) == len(parser.slides) and len(layouts) >= 2:
        for i in range(1, len(layouts)):
            if layouts[i] == layouts[i - 1]:
                warnings.append(f"第 {i} 页与第 {i + 1} 页连续重复使用同一版式 ({layouts[i]})")

    if parser.external_fonts:
        warnings.append(
            f"检测到外网字体链接（离线或导出可能阻塞）：{sorted(set(parser.external_fonts))[0]}"
        )

    base_dir = html_path.parent
    for ref in sorted(set(parser.asset_refs)):
        clean_ref = unquote(ref.split("?")[0].split("#")[0])
        if not clean_ref:
            continue
        resolved = (base_dir / clean_ref).resolve()
        if not resolved.exists():
            errors.append(f"本地资源不存在：{ref}")

    return {
        "file": str(html_path),
        "mode": "static",
        "slide_count": len(parser.slides),
        "notes_coverage": f"{notes_count}/{len(parser.slides)}",
        "errors": errors,
        "warnings": warnings,
        "slides": slide_summaries,
    }


def inspect_browser(html_path: Path, report: dict, *, width: int = 1920, height: int = 1080) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("运行 --browser 需要安装 playwright：pip install playwright") from exc

    html_uri = f"{html_path.resolve().as_uri()}?export=1"
    console_errors: list[str] = []

    launch_kwargs: dict = {"headless": True}
    browser_bin = find_local_browser()
    if browser_bin:
        launch_kwargs["executable_path"] = browser_bin

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
        page = context.new_page()
        page.on("pageerror", lambda err: console_errors.append(f"PageError: {err}"))
        page.on(
            "console",
            lambda msg: console_errors.append(f"ConsoleError: {msg.text}") if msg.type == "error" else None,
        )
        page.goto(html_uri, wait_until="load")
        page.evaluate("document.body.classList.add('export-mode')")
        page.wait_for_timeout(180)

        slide_count = page.locator(".slide").count()
        for idx in range(slide_count):
            metrics = page.evaluate(
                """(i) => {
                  const slides = Array.from(document.querySelectorAll('.slide'));
                  const target = slides[i];
                  if (!target) return null;
                  if (window.__csDeck && typeof window.__csDeck.goTo === 'function') {
                    const mb = typeof window.__csDeck.maxBeat === 'function' ? window.__csDeck.maxBeat(i) : 99;
                    window.__csDeck.goTo(i, mb, true);
                  } else {
                    slides.forEach((s, k) => {
                      s.classList.toggle('active', k === i);
                      s.classList.toggle('visible', k === i);
                    });
                  }
                  const stage = document.getElementById('stage') || document.querySelector('.deck-stage');
                  const prevTransform = stage ? stage.style.transform : '';
                  if (stage) stage.style.transform = 'scale(1)';
                  target.querySelectorAll('.beat-el').forEach((el) => el.classList.add('revealed'));
                  target.scrollIntoView({ block: 'start' });

                  const rect = target.getBoundingClientRect();
                  const sw = target.scrollWidth;
                  const cw = target.clientWidth;
                  const sh = target.scrollHeight;
                  const ch = target.clientHeight;

                  let clipped = 0;
                  let minFont = 999;
                  for (const el of target.querySelectorAll('*')) {
                    const st = getComputedStyle(el);
                    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) continue;
                    const r = el.getBoundingClientRect();
                    if (r.width <= 0 || r.height <= 0) continue;
                    if (
                      r.right > rect.right + 6 ||
                      r.bottom > rect.bottom + 6 ||
                      r.left < rect.left - 6 ||
                      r.top < rect.top - 6
                    ) {
                      clipped += 1;
                    }
                    const directText = Array.from(el.childNodes)
                      .filter((n) => n.nodeType === Node.TEXT_NODE)
                      .map((n) => n.textContent.trim())
                      .join('');
                    if (directText.length > 0) {
                      const fs = parseFloat(st.fontSize || '999');
                      if (fs < minFont) minFont = fs;
                    }
                  }
                  if (stage) stage.style.transform = prevTransform;
                  return { sw, cw, sh, ch, clipped, minFont: minFont === 999 ? null : minFont };
                }""",
                idx,
            )
            if not metrics:
                continue
            page_no = idx + 1
            if metrics["sw"] > metrics["cw"] + 2 or metrics["sh"] > metrics["ch"] + 2:
                report["errors"].append(
                    f"第 {page_no} 页发生画布滚动溢出（scroll={metrics['sw']}x{metrics['sh']}, client={metrics['cw']}x{metrics['ch']}）"
                )
            if metrics["clipped"] > 0:
                report["errors"].append(f"第 {page_no} 页有 {metrics['clipped']} 个可见子元素超出画布边界")
            if metrics["minFont"] is not None and metrics["minFont"] < 11.5:
                report["warnings"].append(f"第 {page_no} 页存在过小字号（{metrics['minFont']:.1f}px < 12px）")
            if idx < len(report["slides"]):
                report["slides"][idx]["geometry"] = metrics

        browser.close()

    for err in console_errors:
        report["errors"].append(err)
    report["mode"] = "static+browser"
    return report


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", help="待检查的 HTML 演示文件路径")
    ap.add_argument("--browser", action="store_true", help="启动无头浏览器执行 1920x1080 真实几何溢出质检")
    ap.add_argument("--require-notes", action="store_true", help="要求每页必须包含 data-speak 演讲备注")
    ap.add_argument("--max-chars", type=int, default=450, help="单页建议最大字数阈值（默认 450）")
    ap.add_argument("--max-items", type=int, default=12, help="单页建议最大列表项数（默认 12）")
    ap.add_argument("--json", dest="json_out", help="将完整质检 JSON 报告写入文件")
    args = ap.parse_args(raw_argv)

    html_path = Path(args.html)
    if not html_path.is_file():
        print(f"找不到 HTML 文件：{html_path}", file=sys.stderr)
        return 2

    if args.browser:
        try:
            import playwright  # noqa: F401
        except ImportError:
            reexec_code = maybe_reexec_with_offline_uv(Path(__file__).resolve(), raw_argv)
            if reexec_code is not None:
                return reexec_code

    try:
        report = inspect_static(
            html_path,
            max_chars=args.max_chars,
            max_items=args.max_items,
            require_notes=args.require_notes,
        )
        if args.browser and report["slide_count"] > 0:
            report = inspect_browser(html_path, report)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.json_out:
        out_file = Path(args.json_out)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
