# CS Skills 技能清单

盘点日期：2026-12-11。当前仓库经精简与分组重构后共 **21 个注册技能**（来源：`tests/fixtures/skill-registry.json`）：**默认安装 `core` 核心包（14 个）**，按需安装 **`--pack ip`（3 个）** 与 **`--pack extras`（4 个）**。历史完整发布包 `v0.7.0` 仍保持 22 个任务技能。

## 核心包 `core`（默认安装 · 14 个）

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 从目标选择路径、串联多个阶段（含执行复位准则） | [$cs-run](../cs-run/SKILL.md) | 匹配的工作流、产物与验证结果 |
| 写文章、复盘、X 帖子、改稿，或 60–90 秒个人 IP 口播 | [$cs-writer](../cs-writer/SKILL.md) | 保留真实事实与判断的成稿 / 可录口播稿与演绎标注 |
| 制作路演互动 PPT、档案手册与带备注 `.pptx`/`.pdf`/`.mp4` | [$cs-ppt](../cs-ppt/SKILL.md) | 视口质检通过的 16:9 互动页、单文件外发 HTML、带讲稿 `.pptx` 与 PDF |
| 预检稿件/成片发布风险、卡审与修改后复查 | [$cs-guoshen](../cs-guoshen/SKILL.md) | 有依据的分平台报告与最小修改清单 |
| 下载视频链接并统一归档 | [$cs-video-download](../cs-video-download/SKILL.md) | 已验证视频与来源记录 |
| 使用 Codex 内置生图，或接入 Claude 本地 MCP | [$cs-codex-image](../cs-codex-image/SKILL.md) | PNG、参考图编辑与本地 MCP 连接 |
| 通用海报、社媒组图、封面与风格化宣传图文包 | [$cs-poster](../cs-poster/SKILL.md) | 实际 PNG、设计配方、源文件及可选标题/正文/标签文案包，含 10 种可选封面构图 |
| 通用 AIGC 定制视频（人物传记 / 公域获客 / 企业年会） | [$cs-aigc-video](../cs-aigc-video/SKILL.md) | 通用内核 `core/` + `packs/`（biography 履历核查与音轨对轨 / leadgen 公域获客 / gala 年会成交）、MAGI-2 9+1 提示词与 A4 PDF 三件套 |
| 代码动画、KAI 教程、Vibe 科普与暗夜/像素系列预设 | [$cs-code-video](../cs-code-video/SKILL.md) | 风格卡、分镜、样片、可重渲视频与 `presets/` 预设渲染 |
| 用最终口播做角色 A/B-roll 叙事片 | [$cs-code-story-video](../cs-code-story-video/SKILL.md) | Remotion 工程、样片、全片与双比例封面 |
| 真人竖屏口播按字剪气口与人后大字/圆窗关系图包装 | [$cs-talking-head-pack](../cs-talking-head-pack/SKILL.md) | 能量波谷精剪 EDL、`phrase-timeline.json`、9:16 Remotion 成片与封面 |
| 把真实网页拍成产品演示宣传片 | [$cs-web-promo-film](../cs-web-promo-film/SKILL.md) | 页面采集、Remotion 工程与 MP4 |
| 大改前保存可恢复本地版本回退点 | [$cs-checkpoint-version](../cs-checkpoint-version/SKILL.md) | 本地 checkpoint 与恢复核对 |
| 验证、GitHub 精确提交/推送/PR 与应用部署收尾 | [$cs-ending-time](../cs-ending-time/SKILL.md) | 精确提交、远端 SHA、PR 或已授权部署状态核验 |

## 可选包 `ip`（`--pack ip` · 3 个）

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 做 KAI 固定角色的文章封面 | [$cs-kai-cover](../cs-kai-cover/SKILL.md) | 标题清晰的 5:2 PNG 与无字背景 |
| 延展小黄 IP、给中文文章配图 | [$cs-xiaohuang-skill](../cs-xiaohuang-skill/SKILL.md) | 角色资产、配图规划与正文插画 |
| 设计会长皮克斯 3D 触感角色设定、三视图与场景 | [$huichang-skill](../huichang-skill/SKILL.md) | 主剪影设定图、三视图与统一风格档案 |

## 可选包 `extras`（`--pack extras` · 4 个）

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 做电商视频对标、九宫格和生成包 | [$cs-auto-videl](../cs-auto-videl/SKILL.md) | 分镜图、首帧与平台生成提示词 |
| 做数字人产品介绍视频 | [$cs-digital-human-product-video-pipeline](../cs-digital-human-product-video-pipeline/SKILL.md) | 环境预检、可审批样片与成片 QA |
| 做企业年会获客/定制视频提示词与 A4 审校手册 | [$cs-nh-skill](../cs-nh-skill/SKILL.md) | 客户来稿诊断/提问与需求确认表（PDF 含客户疑问页）、`gala-pack.json`、独立台词全文清单与漏句/错序校验、角色/空景/人物入景图生产与审图、全能参考自然衔接、SOP 质检与 A4 PDF 三件套及 `.docx`（[流程图](../cs-nh-skill/assets/production-workflow-v2.png)） |
| 用徐霄羽（硅谷徐博士）公开材料视角讨论创业、数据壁垒、融资与职业选择 | [$cs-sue-xu](../cs-sue-xu/SKILL.md) | 区分本人观点、机构策略与框架推断的判断结论、证据归因及下一步行动 |

## 已合并 / 降级 / 移除的旧入口（共 12 个）

- **合并吸收（6）**：`cs-github-push` → `cs-ending-time`；`cs-chatcut` → `cs-chatcut-video-blueprint`；`cs-push` → `cs-poster`；`cs-personal-ip-script` → `cs-writer`；`cs-knowledge-film` → `cs-code-video/presets/knowledge-film/`；`cs-pixel-explainer` → `cs-code-video/presets/pixel-explainer/`。
- **降级为共享文档 / 规则（2）**：`cs-narration-phrase-timeline` → [phrase-timeline-schema.md](phrase-timeline-schema.md)；`cs-recover-skill` → `cs-run/SKILL.md`「执行复位」与 `AGENTS.md`。
- **移出主库（4）**：`cs-ralph-runner`、`cs-search-skill`、`cs-clean-code`、`cs-frontend-design`（常规调研、前端与代码整理直接由宿主 Agent 按证据核查与最小验证原则执行）。

相近视频入口的边界见 `cs-run/SKILL.md`。模型依赖见 [模型说明](model-dependencies.md)，安装与分组命令见 [README](../README.md)。
