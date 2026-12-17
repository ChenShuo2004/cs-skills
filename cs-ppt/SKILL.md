---
name: cs-ppt
description: "制作、重构或导出世界级高审美演示文稿与互动 PPT（CS PPT v3）：内置麦肯锡 Action Title 叙事骨架与 SVG 数据可视化库、旧 .pptx 一键解构体检（unpack_pptx.py）、舞台级单文件互动 HTML（Beat 节拍揭示、双屏演讲者提词器、缩略总览、激光笔、即改即存）、纯原生可编辑 16:9 .pptx 构建器（build_native_pptx.py，含原生表格/图表/KPI/备注），以及 2x Retina/Hybrid .pptx、零边距 PDF、宫格审阅图、1080p MP4 与强制 Visual-First QA 视觉审图闭环。触发词包括 $cs-ppt、做 PPT、路演 Deck、汇报幻灯片、把材料做成 PPT、优化重构旧 PPT、HTML 转 PPTX、原生可编辑 PPTX。"
---

<!-- CS Skills · 陈硕 | https://github.com/ChenShuo2004/cs-skills -->

# CS 演示文稿与互动舞台系统（CS PPT）

把真实项目材料、调研结论、产品方案、业务培训或演讲逐字稿，做成**能直接上台控场、能单文件离线外发、能导出标准 `.pptx` / `.pdf` / `.mp4` 且通过视口溢出质检**的演示系统。

核心准则：**一页只立一个结论判断，版式服务信息张力，杜绝廉价 AI 模板感。**

## 先读什么

按当前任务按需读取，不必一次性加载全部参考：

- **咨询级叙事骨架、Action Title 结论句与 8 种零依赖 SVG 数据图表库**：[`references/storyline-and-charts.md`](references/storyline-and-charts.md)
- **版式网格、4 套配色处方、12 种高张力构图与反模板红线**：[`references/design-system.md`](references/design-system.md)
- **单文件打包、三轨导出（HTML / Retina & Hybrid PPTX / 纯原生可编辑 PPTX）、PDF、宫格审阅图、MP4 录屏与 Visual QA 命令**：[`references/workflow-and-export.md`](references/workflow-and-export.md)
- **现代旗舰母版（默认首选 · Apple Keynote × Linear 通透雪瓷白/极夜深空黑/极光微光 Bento）**：[`assets/flagship-template.html`](assets/flagship-template.html)
- **舞台互动母版（瑞士网格 / 4 主题锚点色切换）**：[`assets/stage-template.html`](assets/stage-template.html)
- **档案手册母版（冷暖交替 / 咨询方案 / 内训 SOP / 报价执行表）**：[`assets/editorial-template.html`](assets/editorial-template.html)

与相近技能的分工：
- 需要先做外部竞品/市场核查：先由宿主 Agent 联网查证来源与日期，拿到可核验数据后再进 `$cs-ppt`。
- 需要 KAI 5:2 文章封面用 `$cs-kai-cover`；小黄品牌 IP 或文章配图用 `$cs-xiaohuang-skill`（若幻灯片内需要小黄/KAI 角色插图，调用对应品牌技能产出干净无字角色图后再入页排版）。
- 把已有真实产品网页拍成 30–60 秒浏览器运镜宣传片用 `$cs-web-promo-film`；纯代码解说动画视频用 `$cs-code-video`。

## 四种工作模式

根据用户输入与使用场景直接选定模式推进，缺关键事实（如核心报价、时间节点、未证实成果）时标明待补项，绝不编造数据：

1. **`cinema` · Cinema Keynote 电影感视觉大片版（默认首选 · 发布会 / 融资路演 / 品牌与高管演讲）**
   - **先出图，再落字**：为封面、范式对比、核心产品/方案矩阵、收束宣言等关键页，优先调用图像工具生成 **16:9 电影棚拍级、零文字、预留明确排版负空间** 的定制 3D/建筑/实物光影主视觉大图，全出血铺底；
   - **极度克制少字与大留白**：每页只留 1 句刀锋般的核心结论大字 + 极少精准锚点（单页画面文字原则上 `≤ 120` 字，所有展开解说写入 `data-speak` 演讲者备注），**彻底禁绝圆角网页卡片、胶囊小按钮、后台 Dashboard 布局与廉价蓝紫渐变字**；
   - **纯净黑白呼吸节奏**：全出血暗调电影视觉页与纯净极白（`#FFFFFF`）苹果级巨数字/极细发丝数据页交替推进，导出时通过 `--bundle-html` 自动将所有高清主视觉大图内联为单文件离线 HTML。
2. **`stage` · 舞台互动版**（需要大量动态交互、多主题切换与复杂图表时，基于 [`assets/flagship-template.html`](assets/flagship-template.html) 或 [`assets/stage-template.html`](assets/stage-template.html) 构建）
3. **`editorial` · 杂志档案与双栖交付版**（方案提案、团队执行手册、复盘汇报、客户可打印/归档材料，基于 [`assets/editorial-template.html`](assets/editorial-template.html) 或 `build_native_pptx.py` 原生可编辑 `.pptx`）
4. **`upgrade` · 旧 PPT / `.pptx` 全面解构重构**
   - 收到 `.pptx` 文件时，**第一步先跑 [`scripts/unpack_pptx.py`](scripts/unpack_pptx.py)**（零第三方依赖）提取逐页文案、表格、演讲者备注、嵌入图片与字墙/缺标题体检报告，再保留全部已核实事实、时间线与核心数字；
   - 重写无信息量的章节式标题为麦肯锡 Action Title 结论句，拆分满屏字墙，重排视觉主图与留白节奏，补齐演讲控台并通过 Visual-First QA 闭环。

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

### 3. Visual-First QA 视觉审图闭环（交付前强制必跑）

任何 HTML 或 `.pptx` 交付前，必须走完 **「代码自检 → 渲染看图 → 修复重验」** 三步闭环，禁止只看代码编译通过就直接交付：

```bash
# 1) 若是重构旧 .pptx，先一键解构体检（提取文字/表格/备注/图片 + 标出字墙页）
python3 cs-ppt/scripts/unpack_pptx.py old.pptx --md audit.md --json audit.json --media-dir media/

# 2) 离线静态结构、断链、外网阻塞、底色节奏与版式多样性检查（零第三方依赖）
python3 cs-ppt/scripts/deck_qa.py slides.html

# 3) 真实浏览器 1920x1080 视口溢出、裁切、小字与 JS 报错检查
python3 cs-ppt/scripts/deck_qa.py slides.html --browser --json qa-report.json
```

导出 `contact-sheet.png`（及关键高密度单页 PNG）后，**必须亲眼用 `read_file` 审查缩略图与关键页**，核查 5 项视觉硬指标：文字是否重叠/出框、主标题是否丑陋折成 3 行、对比度是否达标、中段是否悬浮留出大片死黑、图片画框是否被异常裁切。发现任一瑕疵必须先修代码并重出验证，再向用户交付。

### 4. 三轨一键交付（HTML 互动舞台 + Retina/Hybrid PPTX + 纯原生可编辑 PPTX）

按用户需要调用 [`scripts/export_deck.py`](scripts/export_deck.py)、[`scripts/build_native_pptx.py`](scripts/build_native_pptx.py) 或 [`scripts/record_deck.py`](scripts/record_deck.py)：

```bash
# 轨道 1：打包零依赖单文件外发 HTML（自动将本地图片/SVG/音频转为 Base64 内联）
python3 cs-ppt/scripts/export_deck.py slides.html --bundle-html deck-share.html

# 轨道 2：导出 2x Retina 锁定版 .pptx（含演讲者备注）+ 零边距 PDF + 宫格审阅图
python3 cs-ppt/scripts/export_deck.py slides.html \
  --pptx output/deck.pptx \
  --pdf output/deck.pdf \
  --slides-dir output/slides \
  --contact-sheet output/contact-sheet.png

# 轨道 2b：混合可编辑层 .pptx（背景视觉锁定 + 原生可编辑文字覆盖）
python3 cs-ppt/scripts/export_deck.py slides.html --pptx output/deck-hybrid.pptx --pptx-mode hybrid

# 轨道 3：从声明式 deck-spec.json 构建纯原生可编辑 16:9 .pptx（原生表格/图表/KPI/备注，适合大厂/客户深度二次编辑）
python3 cs-ppt/scripts/build_native_pptx.py deck-spec.json -o output/deck-native.pptx

# 自动按节拍推进并录制 1080p 演播预览视频（适合直发飞书/微信群预览）
python3 cs-ppt/scripts/record_deck.py slides.html --output output/deck-preview.mp4
```

## 反垃圾模板硬规则

1. **禁止“AI 味三件套”**：禁止紫蓝霓虹玻璃卡片堆砌、禁止每页机械三等分圆角框配 Emoji、禁止无信息量的“赋能/闭环/抓手/生态矩阵”空话标题。
2. **一页一焦点，数字有量级对比**：超过 6 个并列要点必须拆页或转为结构化对照表；核心指标放大为视觉锚点，辅以口径说明。
3. **不在生图模型里硬画满屏中文排版**：配图只承担氛围、实拍证据或品牌角色，所有标题、表格、价格与标签均由确定性 HTML/CSS 渲染。
4. **诚实汇报验收边界**：`deck_qa.py` 与宫格审阅图用于捕获溢出、断链和排版硬伤，不能替代人工审阅演讲节奏与业务口径；查看 `contact-sheet.png` 核对代表页后再最终交付。
