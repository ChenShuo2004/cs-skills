# CS PPT 构建、质检与多格式导出手册

本手册记录 `$cs-ppt` 配套的三个命令行脚本：[`scripts/deck_qa.py`](../scripts/deck_qa.py)、[`scripts/export_deck.py`](../scripts/export_deck.py) 与 [`scripts/record_deck.py`](../scripts/record_deck.py)。

---

## 一、环境与依赖发现原则

脚本按需使用依赖，绝不自动联网下载浏览器或模型：

| 功能 | 所需运行环境 |
| --- | --- |
| **离线静态质检**（`deck_qa.py` 默认模式） | 仅需 Python 3.10+ 标准库 |
| **单文件离线 HTML 内联打包**（`export_deck.py --bundle-html`） | 仅需 Python 3.10+ 标准库 |
| **1920×1080 真实浏览器溢出检查**（`deck_qa.py --browser`） | Python `playwright` + 本机已安装的 Chrome / Edge / Chromium（或 Playwright Chromium） |
| **导出 PDF / 逐页 2x PNG / 宫格审阅图** | Python `playwright` + `Pillow`（拼合宫格图时使用） |
| **导出带备注 16:9 `.pptx`（`visual` / `hybrid`）** | 上述截图环境 + `python-pptx` |
| **自动演播录屏 MP4**（`record_deck.py`） | Python `playwright` + 本机 `ffmpeg` |

若当前 Python 环境未安装 `playwright`、`python-pptx` 或 `pillow`，可使用项目虚拟环境或 `uv run --with playwright --with python-pptx --with pillow python3 ...` 运行；本机已安装 Google Chrome / Microsoft Edge / Chromium 时脚本会自动探测复用，无需重新下载浏览器内核。

---

## 二、`deck_qa.py`：双层自动质检

### 1. 离线静态检查（秒级，零外部依赖）

```bash
python3 cs-ppt/scripts/deck_qa.py path/to/slides.html
```

自动核查项：
- 是否存在至少 1 页 `.slide`，且每页 `id` 唯一；
- 是否存在外网字体阻塞（如 `fonts.googleapis.com` / `fonts.gstatic.com`）；
- 本地相对路径引用的 `<img>`、`<video>`、`<audio>`、CSS `url(...)` 文件是否真实存在（`data:` 内联资源自动放行）；
- 每页可见正文长度与列表项密度是否超限（默认单页 > 450 字或列表项 > 12 条触发高密度预警）；
- 统计 `data-speak` 演讲者备注覆盖率（加 `--require-notes` 可将缺备注设为硬错误）。

### 2. 真实浏览器 1920×1080 视口几何质检

```bash
python3 cs-ppt/scripts/deck_qa.py path/to/slides.html --browser --json output/qa-report.json
```

自动核查项：
- 打开 `?export=1` 展开所有 Beat 终态；
- 逐页把 `.slide` 切为当前可见页，实测 `scrollWidth > clientWidth + 2` 或 `scrollHeight > clientHeight + 2` 横纵向溢出；
- 实测页内可见子元素包围盒是否越出 `1920×1080` 画布边界；
- 检查可见可读文本最小计算字号（`< 12px` 报错）；
- 捕获页面加载与翻页过程中的 `pageerror` 与 `console.error`。

退出码：`0` 通过，`1` 发现质检错误，`2` 参数或运行环境缺失。

---

## 三、`export_deck.py`：单文件打包与 PPTX / PDF / 审阅图导出

### 1. 打包单文件离线外发 HTML

将本地图片、SVG、音视频资源自动转为 `data:` Base64 内联，生成一个可直接在微信、飞书、邮件中发送、双击即开的独立 HTML 文件：

```bash
python3 cs-ppt/scripts/export_deck.py slides.html --bundle-html output/演示外发版.html
```

### 2. 导出 `.pptx` + `.pdf` + 逐页高清图 + 宫格审阅总览图

```bash
python3 cs-ppt/scripts/export_deck.py slides.html \
  --pptx output/汇报演示.pptx \
  --pdf output/汇报演示.pdf \
  --slides-dir output/slides \
  --contact-sheet output/contact-sheet.png
```

### 3. 两种 `.pptx` 模式选择（`--pptx-mode`）

- **`visual`（默认，推荐路演与外部交付）**：
  - 以 `1920×1080 @ 2x Retina`（即 `3840×2160` 像素）逐页渲染完整版面铺满 `16:9` 幻灯片，并将每页 `data-speak`（或 `--notes` 外部讲稿文件）自动写入 PowerPoint 的 `notes_slide` 演讲者备注栏。
  - 优势：任何 Windows / Mac 上的 WPS、PowerPoint、Keynote 打开都 **100% 保持原设计字体、阴影、渐变与对齐，绝不跑版**，同时演讲者视图可直接看提词。
- **`hybrid`（背景锁定 + 原生可编辑文本层，适合客户需自行改字改价）**：
  - 先提取每页可见叶子文本节点的精确坐标、字号、字重、颜色与对齐方式，再临时隐藏这些文本节点截取干净的 `2x` 视觉底图（保留卡片、边框、图表、背景肌理与配图），最后在 PowerPoint 对应坐标叠加**原生可编辑文本框**并写入演讲者备注。
  - 优势：保留高阶视觉底板的同时，收件人可在 PowerPoint / WPS 里直接点击修改标题、正文、价格与日期。

### 4. 外部讲稿注入（`--notes`）

默认从每个 `.slide` 的 `data-speak` 属性提取演讲词。若需从外部文件覆盖，支持传入：
- JSON 数组文件：`["第1页讲稿...", "第2页讲稿..."]`
- Markdown 文件：按二级/三级标题分段（如 `## P1 ...` / `### Slide 1 ...`）自动匹配对应页。

---

## 四、`record_deck.py`：自动演播录屏转 1080p MP4

当需要把互动 PPT 直接发到飞书群、微信群或手机端快速预览动效与节奏时，可自动按 Beat 推进并录制成干净的 1080p MP4：

```bash
python3 cs-ppt/scripts/record_deck.py slides.html \
  --output output/演示预览录屏.mp4 \
  --beat-sec 2.2 \
  --slide-sec 3.2
```

工作原理：
1. 以 `1920×1080` 打开 `slides.html?record=1`（自动隐藏底部操作栏与开场提示）；
2. 读取每页最大 `data-beat`（若 `.slide` 设置了 `data-duration="4.5"` 则优先按自定义秒数停留），依次发送翻拍/翻页指令走完全程；
3. 调用 `ffmpeg` 将录制流转为兼容性最好的 `H.264 (yuv420p)` MP4 文件并校验时长。
