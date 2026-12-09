---
name: cs-ppt
description: "制作、重构或导出高审美演示文稿与互动 PPT：支持舞台级单文件互动 HTML（Beat 节拍揭示、演讲者提词器、缩略总览、激光笔、即改即存、自动播放）、博物馆杂志风双栖手册，以及一键打包离线外发 HTML、带演讲者备注的 16:9 .pptx（Retina 视觉锁定或背景+原生可编辑文本混合层）、零边距 PDF、宫格审阅图与 1080p 自动演播录屏 MP4。触发词包括 $cs-ppt、做 PPT、路演 Deck、汇报幻灯片、把材料做成 PPT、优化重构旧 PPT、HTML 转 PPTX。"
---

<!-- CS Skills · 陈硕 | https://github.com/ChenShuo2004/cs-skills -->

# CS 演示文稿与互动舞台系统（CS PPT）

把真实项目材料、调研结论、产品方案、业务培训或演讲逐字稿，做成**能直接上台控场、能单文件离线外发、能导出标准 `.pptx` / `.pdf` / `.mp4` 且通过视口溢出质检**的演示系统。

核心准则：**一页只立一个结论判断，版式服务信息张力，杜绝廉价 AI 模板感。**

## 先读什么

按当前任务按需读取，不必一次性加载全部参考：

- **版式网格、4 套配色处方、12 种高张力构图与反模板红线**：[`references/design-system.md`](references/design-system.md)
- **单文件打包、`.pptx`（视觉锁定 / 混合可编辑层）、`.pdf`、宫格审阅图、MP4 录屏与质检命令**：[`references/workflow-and-export.md`](references/workflow-and-export.md)
- **舞台互动母版（深色科技 / 发布会 / 路演叙事）**：[`assets/stage-template.html`](assets/stage-template.html)
- **档案手册母版（冷暖交替 / 咨询方案 / 内训 SOP / 报价执行表）**：[`assets/editorial-template.html`](assets/editorial-template.html)

与相近技能的分工：
- 需要先做外部竞品/市场核查：先由宿主 Agent 联网查证来源与日期，拿到可核验数据后再进 `$cs-ppt`。
- 需要 KAI 5:2 文章封面用 `$cs-kai-cover`；小黄品牌 IP 或文章配图用 `$cs-xiaohuang-skill`（若幻灯片内需要小黄/KAI 角色插图，调用对应品牌技能产出干净无字角色图后再入页排版）。
- 把已有真实产品网页拍成 30–60 秒浏览器运镜宣传片用 `$cs-web-promo-film`；纯代码解说动画视频用 `$cs-code-video`。

## 四种工作模式

根据用户输入与使用场景直接选定模式推进，缺关键事实（如核心报价、时间节点、未证实成果）时标明待补项，绝不编造数据：

1. **`stage` · Keynote 舞台互动版**（融资路演、产品发布、创始人分享、大会演讲）
   - 基于 [`assets/stage-template.html`](assets/stage-template.html) 改写风格变量与页面结构。
   - 启用 `data-beat` 逐拍揭示（按 `→` / `空格` 先推同页论点再翻页）、Canvas 动态氛围层（粒子、光流、轨道、3D 球体、分屏拖拽对比、数字滚动）、证明截图灯箱（Lightbox）与附件抽屉（Drawer）。
2. **`editorial` · 杂志档案与双栖交付版**（方案提案、团队执行手册、复盘汇报、客户可打印/归档材料）
   - 基于 [`assets/editorial-template.html`](assets/editorial-template.html) 组织冷暖节奏（如宣纸米白 ↔ 深岩灰交替）、衬线主标题 + 无衬线正文 + 等宽编号/数据列，适合高信息密度对比表、流程图与执行清单。
   - 默认同步产出网页演示版与 `.pptx` / `.pdf` 交付件。
3. **`cinematic` · 元叙事演播短片版**（品牌开场、社交媒体横屏演播、自我改写式创意 Deck）
   - 用强冲突开场（如传统枯燥幻灯片被当场划掉重写）串联视觉隐喻，配合 `?record=1` 自动录制成 1080p MP4。
4. **`upgrade` · 旧 PPT / 粗糙幻灯片全面重构**
   - 盘点原有 HTML / Markdown / PPT 内容，保留全部已核实事实、时间线与核心数字；
   - 重写无信息量的章节式标题为结论句，拆分满屏字墙，补齐演讲控台（提词器、总览、全屏、激光笔、即改即存、离线内联）并通过几何溢出质检。

## 标准生产流程

### 1. 结构收敛与讲稿同源（不写空洞大纲）

- 每页必须明确：**页面角色 + 唯一结论标题（Headline）+ 视觉构图类型 + 证据/数据锚点 + Beat 节拍数 + 演讲口播词（`data-speak`）**。
- 用户同时要独立讲稿时，输出与页面编号严格对应的 `speech-script.md`；修改日期、价格或指标时，HTML 页面、`data-speak` 与外部讲稿必须同步更新。

### 2. 舞台构建、版式锁与双屏控台契约

开写 HTML 前，必须先按 [`references/design-system.md`](references/design-system.md) 规划每页的 **`data-tone`（`dark | light | split | accent` 底色呼吸节奏，禁止连续超过 2 页同底色）** 与 **`data-layout`（`L01..L12` 锁定版式，相邻两页禁止同版式，严禁堆砌暗色圆角 SaaS 卡片）**。

所有 HTML 演示文稿统一使用固定 `1920×1080`（16:9）逻辑画布并由 `fitStage()` 等比缩放适配任意屏幕，禁止外网慢速字体链接（如 `fonts.googleapis.com`）阻塞首屏，统一使用本机高质量中英文字体栈，并内置以下标准能力：

- **翻页与节拍**：`→` / `↓` / `空格` / `Enter` 推进下一拍或下一页；`←` / `↑` 回退；`PageDown` / `PageUp` 整页跳转；支持触屏左右滑动与 `#slide-N` 深链。
- **演讲者双屏控台与现场工具**：
  - `P`：打开**双屏演讲者工作台**（独立窗口或分屏显示当前页 16:9、下一页 16:9 预览、大字讲稿与排练计时，通过 `BroadcastChannel` 与观众全屏窗口毫秒级实时同步）。
  - `N`：开关页内**浮层提词器**（支持 `[` / `]` 调节提词字号与计时重置）。
  - `1` / `2` / `3` / `4`：在受约束的预设主题锚点色（克莱因蓝 / 信号朱砂 / 瑞士翡翠 / 暖黑琥珀）间实时切换。
  - `O` / `G`：开关**全局缩略图总览网格**；`L`：**激光聚光灯**；`E`：**页内即时改字与单文件 HTML 下载**；`B`：黑屏控场；`F`：原生全屏；`?` / `H`：快捷键帮助面板。
  - **外发控制条与图片灯箱**：底部提供自动隐去的外发控制条（含 `▶ 自动播放`），页内实证截图支持点击灯箱放大。
- **确定性导出状态**：URL 带 `?export=1`（或 `body.export-mode`）时，自动展开全部 `.beat-el` 终态、关闭动画过渡、隐藏全部 HUD/浮层控件，保证 PDF 与 `.pptx` 截图 100% 干净完整；带 `?record=1`（或 `body.rec-mode`）时隐藏控制栏与开场提示，供纯净自动录屏。

### 3. 双层自动质检（交付前必跑）

每次生成或修改 HTML 后，运行 [`scripts/deck_qa.py`](scripts/deck_qa.py)：

```bash
# 1) 离线静态结构、断链、外网阻塞与密度检查（零第三方依赖）
python3 cs-ppt/scripts/deck_qa.py slides.html

# 2) 真实浏览器 1920x1080 视口溢出、裁切、小字与 JS 报错检查
python3 cs-ppt/scripts/deck_qa.py slides.html --browser --json qa-report.json
```

发现任何元素溢出画布（`overflow`）、图片断链、控制台报错或正文字号低于可读下限时，必须先修复版式或拆页，再进入导出。

### 4. 一键打包与多格式交付

按用户需要调用 [`scripts/export_deck.py`](scripts/export_deck.py) 或 [`scripts/record_deck.py`](scripts/record_deck.py)：

```bash
# 打包零依赖单文件外发 HTML（自动将本地图片/SVG/音频转为 Base64 内联）
python3 cs-ppt/scripts/export_deck.py slides.html --bundle-html deck-share.html

# 一键导出 2x Retina 锁定版 .pptx（含演讲者备注）+ 零边距 PDF + 宫格审阅图
python3 cs-ppt/scripts/export_deck.py slides.html \
  --pptx output/deck.pptx \
  --pdf output/deck.pdf \
  --slides-dir output/slides \
  --contact-sheet output/contact-sheet.png

# 需要收件人在 PowerPoint/WPS 中直接点击修改文字时，使用 hybrid 混合可编辑层模式
python3 cs-ppt/scripts/export_deck.py slides.html --pptx output/deck-editable.pptx --pptx-mode hybrid

# 自动按节拍推进并录制 1080p 演播预览视频（适合直发飞书/微信群预览）
python3 cs-ppt/scripts/record_deck.py slides.html --output output/deck-preview.mp4
```

## 反垃圾模板硬规则

1. **禁止“AI 味三件套”**：禁止紫蓝霓虹玻璃卡片堆砌、禁止每页机械三等分圆角框配 Emoji、禁止无信息量的“赋能/闭环/抓手/生态矩阵”空话标题。
2. **一页一焦点，数字有量级对比**：超过 6 个并列要点必须拆页或转为结构化对照表；核心指标放大为视觉锚点，辅以口径说明。
3. **不在生图模型里硬画满屏中文排版**：配图只承担氛围、实拍证据或品牌角色，所有标题、表格、价格与标签均由确定性 HTML/CSS 渲染。
4. **诚实汇报验收边界**：`deck_qa.py` 与宫格审阅图用于捕获溢出、断链和排版硬伤，不能替代人工审阅演讲节奏与业务口径；查看 `contact-sheet.png` 核对代表页后再最终交付。
