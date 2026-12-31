# CS Skills 技能清单

盘点日期：2026-12-31。当前仓库共 **9 个注册技能**（来源：`tests/fixtures/skill-registry.json`）：**默认安装 `core` 核心包（8 个）**，按需安装 **`--pack extras`（1 个）**。

## 核心包 `core`（默认安装 · 8 个）

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 从目标选择路径、串联多个阶段（含执行复位准则） | [$cs-run](../cs-run/SKILL.md) | 匹配的工作流、产物与验证结果 |
| 写文章、复盘、X 帖子、改稿，或 60–90 秒个人 IP 口播 | [$cs-writer](../cs-writer/SKILL.md) | 保留真实事实与判断的成稿 / 可录口播稿与演绎标注 |
| 制作路演互动 PPT、档案手册与带备注 `.pptx`/`.pdf`/`.mp4` | [$cs-ppt](../cs-ppt/SKILL.md) | 视口质检通过的 16:9 互动页、单文件外发 HTML、带讲稿 `.pptx` 与 PDF |
| 下载视频链接并统一归档 | [$cs-video-download](../cs-video-download/SKILL.md) | 已验证视频与来源记录 |
| 通用海报、社媒组图、封面与风格化宣传图文包 | [$cs-poster](../cs-poster/SKILL.md) | 实际 PNG、设计配方、源文件及可选标题/正文/标签文案包，含 10 种可选封面构图，[21 款样板和 9 款底部标题](../cs-poster/references/cover-gallery.md) |
| 商业故事、个人 IP 剧情短片与强冲突微短剧的白皮书剧本架构与高潮爆点批注 | [$cs-film-director](../cs-film-director/SKILL.md) | 五段式白皮书剧本架构、爆点节奏图、人物底牌矩阵与高潮正文（默认零 AI 提示词，支持纯净演出版切换） |
| 通用 AIGC 定制视频、皮克斯 3D 角色设定、动态分镜预演、角色连续性与成片复审（人物传记 / 公域获客 / 企业年会） | [$cs-aigc-video](../cs-aigc-video/SKILL.md) | 通用内核 `core/`（含内置皮克斯 3D 风格模块）+ `packs/`（biography / leadgen / gala）、MAGI-2 9+1 提示词与 A4 PDF 三件套 |
| 验证、GitHub 精确提交/推送/PR 与应用部署收尾 | [$cs-ending-time](../cs-ending-time/SKILL.md) | 精确提交、远端 SHA、PR 或已授权部署状态核验 |

## 可选包 `extras`（`--pack extras` · 1 个）

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 用徐霄羽（硅谷徐博士）公开材料视角讨论创业、数据壁垒、融资与职业选择 | [$cs-sue-xu](../cs-sue-xu/SKILL.md) | 区分本人观点、机构策略与框架推断的判断结论、证据归因及下一步行动 |

## 已合并 / 降级 / 移除的旧入口

- **合并吸收**：`huichang-skill` → `cs-aigc-video/core/styles/huichang-pixar/`；`cs-github-push` → `cs-ending-time`；`cs-push` → `cs-poster`；`cs-personal-ip-script` → `cs-writer`；`cs-nh-skill` → `cs-aigc-video`。
- **降级为共享文档 / 规则**：`cs-narration-phrase-timeline` → [phrase-timeline-schema.md](phrase-timeline-schema.md)；`cs-recover-skill` → `cs-run/SKILL.md`「执行复位」与 `AGENTS.md`。
- **移出主库**：`cs-auto-videl`、`cs-checkpoint-version`、`cs-code-story-video`、`cs-code-video`、`cs-codex-image`、`cs-guoshen`、`cs-kai-cover`、`cs-web-promo-film`、`cs-talking-head-pack`、`cs-xiaohuang-skill`、`cs-digital-human-product-video-pipeline`、`cs-ralph-runner`、`cs-search-skill`、`cs-clean-code`、`cs-frontend-design`。

相近视频入口的边界见 `cs-run/SKILL.md`。模型依赖见 [模型说明](model-dependencies.md)，安装与分组命令见 [README](../README.md)。
