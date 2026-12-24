---
name: cs-run
description: "CS Skills 总入口：用户明确调用 cs-run、询问用哪个 Skill、需要跨领域执行或目标尚不能归类时使用。明确的单领域请求直接进入对应 Skill；从目标推进到已授权的可验证结果。"
---

<!-- CS Skills · 陈硕 | https://github.com/ChenShuo2004/cs-skills -->

# CS Run

识别用户要的产物和验收条件，选择匹配的能力并完成请求。已明确的领域直接进入下游 Skill；不用为普通任务额外生成 Goal Card。

仓库按三个安装分组维护：**`core`（14 个，默认安装）**、**`ip`（3 个，`--pack ip`）**、**`extras`（3 个，`--pack extras`）**，共 20 个注册技能。

## Active Routes

按领域选择唯一主路由（跨领域任务见下方交接规则）：

### 核心包 · 内容、演示与审查（`core`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 目标仍模糊、需要选路或跨领域多阶段串联 | `$cs-run` | 匹配的工作流、产物与验证结果（必要时给 Goal Card） |
| 写文案、标题、产品介绍、X 短/长帖、项目复盘、改稿，或 60–90 秒个人 IP 实战口播 | `$cs-writer` | 保留真实事实与判断的成稿 / 可录口播稿与独立演绎标注 |
| 制作、重构或导出路演 PPT、互动舞台 Deck、档案手册与带讲稿 `.pptx`/`.pdf`/`.mp4` | `$cs-ppt` | 16:9 互动 HTML、视口质检、单文件外发版、带备注 `.pptx`、`.pdf` 或演播录屏 |
| 稿件或成片发布风险预检、卡审分析与修改后复查 | `$cs-guoshen` | 分平台结论、原文/时码定位、来源缺口与最小修改清单 |
| 下载在线视频链接、Videdown 下载或统一归档视频 | `$cs-video-download` | 已验证的媒体文件与来源记录，默认 ~/Downloads/Videdown |

### 核心包 · 图像与海报（`core`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 使用 Codex 内置生图/编辑，或接入 Claude / 本地 MCP Agent | `$cs-codex-image` | 已验证 PNG 图片或可测试的本地图片 MCP 连接 |
| 通用海报、社媒组图、封面排版（可选 10 种构图），或按参考风格制作宣传图文包（含标题/正文/标签） | `$cs-poster` | 实际 PNG、设计配方、源文件及可选可复制发布文案包 |

### 核心包 · 剧本与视频渲染（`core`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 通用 AIGC 定制视频、动态分镜预演（Animatic）、跨镜角色记忆、成片审片与返修复核（含旧称 cs-nh-skill、年会 skill、年会方案 PDF；人物传记/致敬纪念、通用公域热点获客、企业年会私域成交，MAGI-2 9+1 提示词与 A4 审校手册） | `$cs-aigc-video` | 通用内核 `core/` + `packs/`（biography 履历核查与音轨对轨 / leadgen 9:16 公域获客 / gala 年会成交）、逐图过目闸门、A4 PDF 三件套与传记无标点 SRT |
| 用代码做动画、KAI 教程、Vibe 科普，以及内置暗夜星空知识片 / 像素解说预设（`presets/`） | `$cs-code-video` | 风格卡、分镜、样片与可重渲 `render(t)` 工程及 MP4 |
| 用最终口播与角色制作 16:9 代码叙事视频（独立 A/B-roll 与双比例封面） | `$cs-code-story-video` | Remotion 工程、真实音频时间轴、样片/全片与 3:4/4:3 封面 |
| 真人实拍竖屏口播按字波谷剪气口并做 9:16 Remotion 包装（人后大字 / 圆窗关系图） | `$cs-talking-head-pack` | 能量波谷精剪 EDL、`phrase-timeline.json`、9:16 Remotion 成片与封面 |
| 把真实网页拍成 30–60 秒产品演示宣传片 | `$cs-web-promo-film` | Playwright 长截图采集、Remotion 工程与 MP4 |

### 核心包 · 安全快照与交付收尾（`core`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 在大改或高风险变更前保存可恢复的本地回退点 | `$cs-checkpoint-version` | 本地 checkpoint 快照与恢复核对 |
| 验证、Git 精确提交、GitHub 推送/PR 与远端 SHA 核验，或网站/应用部署收尾 | `$cs-ending-time` | 精确提交、远端 SHA、PR 或已授权部署状态核验 |

### 可选包 · 个人品牌 IP（`--pack ip`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 用固定 KAI 角色做 5:2 X / Twitter 中文标题文章封面 | `$cs-kai-cover` | 无字 KAI 角色背景与确定性排版 PNG |
| 延展小黄 / “有温度”品牌 IP 资产，或给中文文章配图 | `$cs-xiaohuang-skill` | 2D/3D 角色资产、身份 QA、正文配图 shot list 与插画 |
| 设计有记忆点的会长皮克斯 3D 触感角色设定、三视图、换装与场景 | `$huichang-skill` | 主剪影设定图、三视图与统一风格档案 |

### 可选包 · 重度垂直管线与人物思维顾问（`--pack extras`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 抖音/TikTok 电商视频对标复刻、九宫格分镜、Seedance / Flow / Veo 生成包 | `$cs-auto-videl` | 分镜图、首帧、平台提示词、可选 API 提交与 QC |
| 用已确认产品包编排数字人产品介绍视频（预检、样片审批与最终 QA） | `$cs-digital-human-product-video-pipeline` | 预检结论、样片审批、ChatCut/Remotion 包装与成片 QA |
| 用徐霄羽（硅谷徐博士）公开材料蒸馏视角讨论创业、数据壁垒、团队、融资、全球化与职业选择 | `$cs-sue-xu` | 区分本人公开观点、机构策略与框架推断的判断结论、证据归因及下一步行动 |

## Retired Routes

以下入口已合并、降级或移出主库，不再作为独立 Skill：

- **已合并吸收**：`cs-github-push` → `$cs-ending-time`；`cs-chatcut` → `$cs-chatcut-video-blueprint`；`cs-push` → `$cs-poster`；`cs-personal-ip-script` → `$cs-writer`（个人 IP 口播模式）；`cs-knowledge-film` 与 `cs-pixel-explainer` → `$cs-code-video` 的 `presets/`。
- **已降级为文档 / 规则**：`cs-narration-phrase-timeline` → 仓库共享规范 `docs/phrase-timeline-schema.md`（由具体视频 Skill 或项目对齐脚本执行）；`cs-recover-skill` → 并入本文件下方“执行复位”。
- **已移除小众 / 薄通用入口**：`cs-ralph-runner`（强绑定外部 CLI）；常规**外部调研、前端页面实现、代码整理重构**由宿主 Agent 直接按“有来源核查、真实状态与浏览器检查、最小修改与针对性验证”原则执行，不再单独占 Skill 入口。
- **不支持范围**：无口播任意素材的通用自动混剪、理想汽车信息图、Open Design 无专用入口，不要误送到电商或数字人流程。

若用户未安装 `ip` 或 `extras` 可选包但需要对应技能，提示运行 `node scripts/install-skills.mjs --pack ip` 或 `--pack extras`（或用当前可用工具直接完成，不假装已调用）。

## 执行尺度与复位

- **明确小任务**：读取必要资料后直接执行，不填卡、不输出无关计划。
- **多阶段任务**：简短记录目标、输入、当前产物、验收与依赖，然后按依赖继续。
- **执行复位（原 `cs-recover-skill`）**：当用户说“别内耗 / 复位 / 直接推进”，或出现重复检查同一假设、为边缘细节拖延交付、顺手扩范围时，立刻收束：
  1. 只保留会改变下一步决定的未知项；**没有新假设不重跑同一检查**。
  2. 可逆的小成本改动先做再验；不可逆或高影响外部动作才停下确认。
  3. 关键事实已核验且满足需求即可交付，下一轮优化留给真实反馈。

只加载当前阶段的 Skill 和相关 reference；沿用当前模型与运行环境，不硬编码型号。涉及本地模型时先检查缓存与哈希，安装不触发模型自动下载。

## Multi-Step Handoff Rules

每一阶段选一个主要 Skill；阶段可以串联，不把“一个主要路由”解释为禁止完成跨域目标。

| 请求 | 执行规则 |
| --- | --- |
| 调研后写文章 / 做 PPT | 宿主 Agent 联网拿到有来源、带日期的证据与对比后，直接交给 `$cs-writer` 或 `$cs-ppt` 完成交付。 |
| 宣传图附带发布文案 | 直接用 `$cs-poster`（宣传图文包模式，可按 01–21 选样板，19–21 可搭配 B01–B09 底部标题）；需要强个人表达口吻时配合 `$cs-writer`。 |
| PPT 内嵌品牌角色插画 | 先由 `$cs-xiaohuang-skill` 或 `$cs-kai-cover`（需 `ip` 包）产出无字角色图，再由 `$cs-ppt` 确定性排版入页。 |
| 真实项目个人 IP 口播附分镜分图提示词 | `$cs-writer`（个人 IP 口播模式）成稿后，直接交接 `$cs-aigc-video`（`packs/leadgen`）补分镜、逐图与视频提示词；保留已定稿件。 |
| 已有剧本/人物履历做定制视频 | 直接用 `$cs-aigc-video`（按题材走 `packs/biography` / `packs/leadgen` / `packs/gala` 或通用底座），先模式 C 澄清；风格未明确先询问，不默认皮克斯。进入交付模式时默认产出 A4 图文画册 PDF 三件套（`.pdf` + 离线 `.html` + `.md` + 缩略验收图），不自动生成视频。 |
| 指定会长皮克斯 3D 角色再拍定制视频 | 先由 `$huichang-skill`（需 `ip` 包）产出角色主剪影/三视图母版并确认，再交接 `$cs-aigc-video` 保留已确认画风继续分镜、提示词与 PDF 手册交付。 |
| 真人口播原片精剪竖屏包装并过审预检 | `$cs-talking-head-pack` 完成后，由 `$cs-guoshen` 对成片与字幕做目标平台风险预检。 |
| 先保存再大改 | `$cs-checkpoint-version` 验证快照后，继续约定的实现。 |
| 改完后提交 / 推送 / 部署 | 本地验证通过后，由 `$cs-ending-time` 按会话已有授权执行提交、推送核验或部署。 |
| 制作后检查发布风险 | 完成实际稿件或成片后用 `$cs-guoshen`；只有稿件不声称画面已检查，发布仍按用户授权。 |
| 数字人产品视频 | 完成 product-pack 与样片；用户确认样片后才进入 batch（`$cs-digital-human-product-video-pipeline`）。 |

授权按完整会话理解，同一请求可包含多个动作，不因切换 Skill 再次询问。只说“优化”不扩展为公开发布；只说“计划”不扩展为执行。

## 相近视频入口

- 通用 AIGC 定制视频（人物传记 / 公域获客 / 年会）：`$cs-aigc-video`。 风格未明确先问；路由年会时保留已确认风格，读取目标实际提示词后修订，不能自动套用皮克斯/毛毡。
- 真人实拍竖屏口播按字波谷剪气口 + 人后大字/圆窗关系图：`$cs-talking-head-pack`。
- 真实网页产品演示宣传片：`$cs-web-promo-film`。
- 代码动画、KAI 教程、Vibe 科普，以及暗夜星空/像素固定系列预设：`$cs-code-video`（含 `presets/`）。
- 最终原声 + 角色 A/B-roll 的 16:9 Remotion 叙事片：`$cs-code-story-video`。
- 电商复刻、数字人产品视频：`$cs-auto-videl` / `$cs-digital-human-product-video-pipeline`（`--pack extras`）。
