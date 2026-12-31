---
name: cs-run
description: "CS Skills 总入口：用户明确调用 cs-run、询问用哪个 Skill、需要跨领域执行或目标尚不能归类时使用。明确的单领域请求直接进入对应 Skill；从目标推进到已授权的可验证结果。"
---

<!-- CS Skills · 陈硕 | https://github.com/ChenShuo2004/cs-skills -->

# CS Run

识别用户要的产物和验收条件，选择匹配的能力并完成请求。已明确的领域直接进入下游 Skill；不用为普通任务额外生成 Goal Card。

仓库按两个安装分组维护：**`core`（8 个，默认安装）**、**`extras`（1 个，`--pack extras`）**，共 9 个注册技能。

## Active Routes

按领域选择唯一主路由（跨领域任务见下方交接规则）：

### 核心包 · 内容、演示与工具（`core`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 目标仍模糊、需要选路或跨领域多阶段串联 | `$cs-run` | 匹配的工作流、产物与验证结果（必要时给 Goal Card） |
| 写文案、标题、产品介绍、X 短/长帖、项目复盘、改稿，或 60–90 秒个人 IP 实战口播 | `$cs-writer` | 保留真实事实与判断的成稿 / 可录口播稿与独立演绎标注 |
| 制作、重构或导出路演 PPT、互动舞台 Deck、档案手册与带讲稿 `.pptx`/`.pdf`/`.mp4` | `$cs-ppt` | 16:9 互动 HTML、视口质检、单文件外发版、带备注 `.pptx`、`.pdf` 或演播录屏 |
| 下载在线视频链接、Videdown 下载或统一归档视频 | `$cs-video-download` | 已验证的媒体文件与来源记录，默认 ~/Downloads/Videdown |
| 通用海报、社媒组图、封面排版（可选 10 种构图），或按参考风格制作宣传图文包（含标题/正文/标签） | `$cs-poster` | 实际 PNG、设计配方、源文件及可选可复制发布文案包 |
| 商业故事、个人 IP 剧情短片或强冲突微短剧的剧本架构、高潮正文与行内【爆点批注】（纯剧作，不写 AI 提示词） | `$cs-film-director` | 五段式白皮书剧本架构、爆点节奏图、人物底牌矩阵、高潮剧本正文（支持纯净演出版切换） |
| 通用 AIGC 定制视频、动态分镜预演（Animatic）、跨镜角色记忆、皮克斯 3D 角色设定图、成片审片与返修复核（含人物传记/致敬纪念、通用公域热点获客、企业年会私域成交，MAGI-2 9+1 提示词与 A4 审校手册） | `$cs-aigc-video` | 通用内核 `core/`（含原 `huichang-skill` 皮克斯 3D 设定模块）+ `packs/`（biography / leadgen / gala）、逐图过目闸门、A4 PDF 三件套与传记无标点 SRT |
| 验证、Git 精确提交、GitHub 推送/PR 与远端 SHA 核验，或网站/应用部署收尾 | `$cs-ending-time` | 精确提交、远端 SHA、PR 或已授权部署状态核验 |

### 可选包 · 人物思维顾问（`--pack extras`）

| 用户目标 | 主路由 | 典型交付 |
| --- | --- | --- |
| 用徐霄羽（硅谷徐博士）公开材料蒸馏视角讨论创业、数据壁垒、团队、融资、全球化与职业选择 | `$cs-sue-xu` | 区分本人公开观点、机构策略与框架推断的判断结论、证据归因及下一步行动 |

## Retired Routes

以下入口已合并、降级或移出主库，不再作为独立 Skill：

- **已合并吸收**：`huichang-skill` → 并入 `$cs-aigc-video`（`core/styles/huichang-pixar/`）；`cs-github-push` → `$cs-ending-time`；`cs-push` → `$cs-poster`；`cs-personal-ip-script` → `$cs-writer`（个人 IP 口播模式）。
- **已移出主库**：`cs-auto-videl`、`cs-checkpoint-version`、`cs-code-story-video`、`cs-code-video`、`cs-codex-image`、`cs-guoshen`、`cs-kai-cover`、`cs-web-promo-film`、`cs-talking-head-pack`、`cs-xiaohuang-skill`、`cs-digital-human-product-video-pipeline`、`cs-ralph-runner`。
- **已降级为文档 / 规则**：`cs-narration-phrase-timeline` → 仓库共享规范 `docs/phrase-timeline-schema.md`；`cs-recover-skill` → 并入本文件下方“执行复位”。
- **不支持范围**：无口播任意素材的通用自动混剪、理想汽车信息图、Open Design 无专用入口，不要误送到电商流程。

若用户未安装 `extras` 可选包但需要对应技能，提示运行 `node scripts/install-skills.mjs --pack extras`（或用当前可用工具直接完成，不假装已调用）。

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
| 真实项目个人 IP 口播附分镜分图提示词 | `$cs-writer`（个人 IP 口播模式）成稿后，直接交接 `$cs-aigc-video`（`packs/leadgen`）补分镜、逐图与视频提示词；保留已定稿件。 |
| 已有剧本/人物履历做定制视频（含皮克斯 3D 角色设定） | 直接用 `$cs-aigc-video`（按题材走 `packs/biography` / `packs/leadgen` / `packs/gala` 或通用底座，皮克斯 3D 角色设定直接读取内置 `core/styles/huichang-pixar/`），先模式 C 澄清；风格未明确先询问，不默认皮克斯。进入交付模式时默认产出 A4 图文画册 PDF 三件套，不自动生成视频。 |
| 改完后提交 / 推送 / 部署 | 本地验证通过后，由 `$cs-ending-time` 按会话已有授权执行提交、推送核验或部署。 |

授权按完整会话理解，同一请求可包含多个动作，不因切换 Skill 再次询问。只说“优化”不扩展为公开发布；只说“计划”不扩展为执行。

## 相近视频入口

- 通用 AIGC 定制视频（人物传记 / 公域获客 / 年会 / 皮克斯 3D 角色设定）：`$cs-aigc-video`。风格未明确先问；路由年会时保留已确认风格，读取目标实际提示词后修订，不能自动套用皮克斯/毛毡。
