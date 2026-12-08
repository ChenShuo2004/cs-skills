# CS Skills 技能清单

盘点日期：2026-12-08。main 共 28 个任务技能与 1 个辅助技能（最新完整发布包 v0.7.0 为 22 个任务技能），来源为 tests/fixtures/skill-registry.json。

| 目标 | Skill | 产物 |
| --- | --- | --- |
| 从目标选择路径、串联多个阶段 | [$cs-run](../cs-run/SKILL.md) | 匹配的工作流、产物与验证结果 |
| 预检稿件/成片发布风险、卡审与修改后复查 | [$cs-guoshen](../cs-guoshen/SKILL.md) | 有依据的分平台报告与最小修改清单 |
| 下载视频链接并统一归档 | [$cs-video-download](../cs-video-download/SKILL.md) | 已验证视频与来源记录 |
| 写文章、项目复盘、X 帖子或改稿 | [$cs-writer](../cs-writer/SKILL.md) | 保留真实事实和个人判断的成稿 |
| 调研产品、技术、市场与竞品 | [$cs-search-skill](../cs-search-skill/SKILL.md) | 有来源的比较与决策简报 |
| 使用 Codex 内置生图，或接入 Claude | [$cs-codex-image](../cs-codex-image/SKILL.md) | PNG、参考图编辑与本地 MCP 连接 |
| 设计有记忆点的皮克斯 3D 角色与场景 | [$huichang-skill](../huichang-skill/SKILL.md) | 剪影、标志特征、性格表情与三视图/场景图 |
| 根据文案、素材与参考图设计海报、组图和封面 | [$cs-poster](../cs-poster/SKILL.md) | 实际 PNG、设计配方与源文件或生成提示词 |
| 按参考风格制作完整宣传图文包 | [$cs-push](../cs-push/SKILL.md) | 宣传图片、标题、正文、标签与生成提示词 |
| 做 KAI 固定角色的文章封面 | [$cs-kai-cover](../cs-kai-cover/SKILL.md) | 标题清晰的 5:2 PNG 与无字背景 |
| 延展小黄 IP、给中文文章配图 | [$cs-xiaohuang-skill](../cs-xiaohuang-skill/SKILL.md) | 角色资产、配图规划与正文插画 |
| 把真实项目写成个人 IP 口播 | [$cs-personal-ip-script](../cs-personal-ip-script/SKILL.md) | 可录稿、独立演绎标注与事实待补项 |
| 写自媒体剧本、分镜和逐图提示词 | [$cs-chatcut-video-blueprint](../cs-chatcut-video-blueprint/SKILL.md) | 完整制作文本包或点名补充项 |
| 了解 ChatCut 安装与制作操作 | [$cs-chatcut](../cs-chatcut/SKILL.md) | 策划、上手指南与编辑工作台交接 |
| 做电商视频对标、九宫格和生成包 | [$cs-auto-videl](../cs-auto-videl/SKILL.md) | 分镜图、首帧与平台生成提示词 |
| 用最终口播做角色 A/B-roll 叙事片 | [$cs-code-story-video](../cs-code-story-video/SKILL.md) | Remotion 工程、样片、全片与双比例封面 |
| 制作代码动画、KAI 教程或 Vibe 科普 | [$cs-code-video](../cs-code-video/SKILL.md) | 风格卡、分镜、样片与可重渲视频 |
| 把真实网页拍成产品演示宣传片 | [$cs-web-promo-film](../cs-web-promo-film/SKILL.md) | 页面采集、Remotion 工程与 MP4 |
| 制作固定暗夜星空知识解说系列 | [$cs-knowledge-film](../cs-knowledge-film/SKILL.md) | 场景 spec、配音、双语字幕与 MP4 |
| 制作固定像素解说系列 | [$cs-pixel-explainer](../cs-pixel-explainer/SKILL.md) | 像素动画、实际配音、SRT 与 MP4 |
| 做数字人产品介绍视频 | [$cs-digital-human-product-video-pipeline](../cs-digital-human-product-video-pipeline/SKILL.md) | 环境预检、可审批样片与成片 QA |
| 将最终录音与实际朗读稿对齐 | [$cs-narration-phrase-timeline](../cs-narration-phrase-timeline/SKILL.md) | 词级边界、短语时间表与覆盖率 |
| 设计、实现或迭代产品页面 | [$cs-frontend-design](../cs-frontend-design/SKILL.md) | 页面实现、交互与浏览器检查 |
| 定位问题、整理代码与同步文档 | [$cs-clean-code](../cs-clean-code/SKILL.md) | 范围明确的修改与必要验证 |
| 把 Markdown 需求交给 Ralph 执行 | [$cs-ralph-runner](../cs-ralph-runner/SKILL.md) | PRD、overview、构建结果与日志 |
| 大改前保存可恢复版本 | [$cs-checkpoint-version](../cs-checkpoint-version/SKILL.md) | 本地 checkpoint 与恢复核对 |
| 提交、推送、开 PR 或核验 GitHub | [$cs-github-push](../cs-github-push/SKILL.md) | 精确提交、远端 SHA 与按需 PR |
| 完成验证、发布或应用部署收尾 | [$cs-ending-time](../cs-ending-time/SKILL.md) | 验证记录与已授权的实际交付 |

辅助入口：`cs-recover-skill` 用于执行复位，默认不安装；在安装包中保留，按名称显式安装。

相近视频入口的边界见 cs-run/SKILL.md 的“相近视频入口”。模型依赖见 [模型说明](model-dependencies.md)，安装与更新见 [README](../README.md)。

内置生图与客户端接入使用 `cs-codex-image`，不自动改用 API；KAI / 小黄规范仍由品牌 Skill 决定。安装 Skill 不自动安装 MCP，实际连接需运行该 Skill 的安装器。
