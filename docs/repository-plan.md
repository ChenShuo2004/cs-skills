# CS Skills Roadmap

## 当前状态

主分支以[技能注册表](../tests/fixtures/skill-registry.json)为准。当前版本为 `0.8.0`，共 9 个注册技能。默认安装 `core` 的 8 个技能，`--pack extras` 仅安装人物顾问，`--pack all` 安装全部 9 个。

## Active Skills

| 分组 | 技能 | 主要职责 |
| --- | --- | --- |
| core | `cs-run` | 在目标未明确或需要跨领域协作时选择工作流 |
| core | `cs-writer` | 写作、改稿和个人 IP 口播 |
| core | `cs-ppt` | 互动演示、质检与导出 |
| core | `cs-video-download` | 下载、归档与媒体校验 |
| core | `cs-poster` | 海报、封面和宣传图文包 |
| core | `cs-film-director` | 商业故事与个人 IP 剧情短片的白皮书剧本架构与高潮爆点批注 |
| core | `cs-aigc-video` | 角色设定、分镜、提示词、预演和审片 |
| core | `cs-ending-time` | 验证、精确提交、远端核验与已授权部署 |
| extras | `cs-sue-xu` | 基于公开资料的创业判断与证据归因 |

明确的专项请求直接交给对应技能。旧版 `ip` 分组已移除，原 `huichang-skill` 的参考图、文档和脚本已并入 [3D 角色设定模块](../cs-aigc-video/core/styles/huichang-pixar/README.md)。其他入口的变更见[技能清单](skill-inventory.md)和[更新日志](../CHANGELOG.md)。

## 仓库定位

这个仓库只保留真实项目中反复使用、目标稳定、可以验证的工作流。

每个 skill 都必须回答：

1. 目标是什么？
2. 输入是什么？
3. 输出是什么？
4. 核心流程是什么？
5. 怎么验证完成？

## 发布标准

每个 active skill 发布前必须满足：

1. `SKILL.md` 有合法 frontmatter。
2. `description` 能明确触发场景。
3. `agents/openai.yaml` 存在，默认 prompt 包含 `$skill-name`。
4. 不包含本机绝对路径、账号、访问密钥或私有资料。
5. 复杂规则放进 `references/`，保持 `SKILL.md` 可读。
6. 能说明目标、输入、输出、流程、边界和验证方式。
7. `node scripts/validate-skills.mjs` 通过；有脚本回归的 skill 同时通过 `node scripts/run-regression.mjs`。
8. 发布版本使用全新会话完成 `docs/evals/<version>.md` 中的人工验收。

## 维护重点

- 每次增删入口时同步安装分组、模型依赖、路由、文档和测试。用 `./scripts/test-install.sh` 与 `node --test tests/install-skills.test.mjs` 验证两种安装方式。
- 角色视图检查按资产版本记录计划方向和实测方向。缺记录、版本不匹配或审核失败时，禁止把角色及其下游分镜作为已审核素材使用。
- [路由案例](../tests/fixtures/routing-cases.json)覆盖每个入口。实际对话中的选路和交付质量按[人工验收说明](evals/README.md)单独记录。

## 历史演进

以下记录按当时版本保留，历史技能和数量不代表当前安装内容。

### 2026-12-09 精简重构说明

- 合并吸收 6 个：`cs-github-push` → `cs-ending-time`；`cs-chatcut` → `cs-chatcut-video-blueprint`；`cs-push` → `cs-poster`；`cs-personal-ip-script` → `cs-writer`；`cs-knowledge-film` / `cs-pixel-explainer` → `cs-code-video/presets/`。
- 降级 2 个：`cs-narration-phrase-timeline` → `docs/phrase-timeline-schema.md`；`cs-recover-skill` → `cs-run/SKILL.md` 与 `AGENTS.md`。
- 移出主库 4 个：`cs-ralph-runner`、`cs-search-skill`、`cs-clean-code`、`cs-frontend-design`（由宿主 Agent 直接按证据与最小验证原则执行）。

### v0.3.0：稳定性与可回归质量体系

- 所有 active Skill 通过统一静态契约检查。
- 四条核心链路通过自动场景契约，并在发布前使用新会话完成人工验收。
- `cs-run` 显式优先；Git、PR、预览部署和生产部署均采用逐项明确授权。
- 生产部署锁脚本与并发测试延后到下一版本；保留现有生产安全规则。

### v0.4.0：高频 Skill 执行合同

- `$cs-frontend-design` 固化 Build、Iterate、Review 三种模式；每次界面实现提供 Page Spec、State Matrix 与可复查的验证证据。
- `$cs-clean-code` 固化 Cleanup Diagnostic Card、风险范围闸门及 Requirement → Implementation → Verification 映射，避免“看起来更干净”却无法证明业务正确。
- `$cs-run` 固化冲突请求的优先级和多步骤交接；交付动作始终落在主任务完成后的单独授权步骤。
- 为三项能力新增自动契约和路由案例；发布前真人验收覆盖其实际输出质量。

### v0.5.0：数字人产品视频流水线

- 新增 `$cs-digital-human-product-video-pipeline`，把产品事实、口播、配音、数字人、产品场景、ChatCut、Remotion 和最终验收统一为可恢复的七阶段流程。
- 用 product-pack.json、passed/degraded/blocked 预检、sample-then-batch 审批和 QA 报告保证生产可追溯，不猜测本地接口或凭据。
- 只将明确的数字人产品介绍视频作为窄范围例外，通用自动剪辑仍保持退休。

### v0.6.0：按当前模型能力简化执行

- 全部 15 个入口按实际决策价值整理，移除通用教程与重复确认。
- 保留专用资产、脚本、数据合同和真实验收；长细节按阶段读取。
- 修正 Ralph no-commit/dry-run 语义、按需工具预检与恢复。
- 增加递归资源验证和可观察行为案例；详见 docs/evals/v0.6.0.md。

### v0.7.0 本地与远端统一交付

保留远端 main 已有能力，补齐本地新增技能；统一注册表、路由、依赖、安装包与中英文 README。

- `cs-auto-videl`
- `cs-chatcut-video-blueprint`
- `cs-code-story-video`
- `cs-checkpoint-version`
- `cs-clean-code`
- `cs-digital-human-product-video-pipeline`
- `cs-ending-time`
- `cs-frontend-design`
- `cs-kai-cover`
- `cs-narration-phrase-timeline`
- `cs-personal-ip-script`
- `cs-ralph-runner`
- `cs-run`
- `cs-search-skill`
- `cs-writer`
- `cs-xiaohuang-skill`
- `cs-chatcut`
- `cs-code-video`
- `cs-github-push`
- `cs-knowledge-film`
- `cs-pixel-explainer`
- `cs-recover-skill`（辅助，默认不安装）
- `cs-web-promo-film`

新增跨平台 Node 安装器：内容相同跳过，显式更新先备份，安装后 SHA-256 核对。Release 包附逐文件清单与包哈希；本地同步与远端 SHA 分别验收。

### 历史新增 · Codex 内置生图

`cs-codex-image` 包含可移植 MCP 运行时、备份合并配置的安装器、只读连接检查与显式真实出图测试。main 更新为 24 个任务技能 + 1 个辅助技能；现有 v0.7.0 Release 包保持原发布内容。

### 历史新增 · 视频下载与归档

`cs-video-download` 使用现有下载工具，遇到抖音 403 时转向浏览器已加载的媒体地址。脚本统一归档、复用已验证文件、清理失败下载，并完整解码检查。依赖 Python、curl 和 FFmpeg，无模型权重依赖。

### 历史新增 · 发布前风险预检

`cs-guoshen` 保留 guoshen 的证据提取与规则框架，新增稿件/视频/已有证据统一编排和修改后复查。原作者 MIT 版权及规则日期保留；只生成候选的脚本不充当审核裁决，不默认公开案例。

### 历史新增 · 演示文稿与互动舞台系统（cs-ppt）

`cs-ppt` 提供舞台互动版（`stage-template.html`）与博物馆档案手册版（`editorial-template.html`）双母版，内置演讲者提词器、缩略总览、激光笔、即改即存与离线字体栈，配套 `deck_qa.py`（静态契约 + 1920×1080 真实视口几何溢出检查）、`export_deck.py`（单文件 Base64 HTML、Retina 视觉锁定或背景+原生可编辑文本混合层 `.pptx`、零边距 PDF、宫格审阅图）与 `record_deck.py`（1080p 自动演播录屏 MP4）。

### 历史新增 · 真人口播气口精剪与竖屏包装（cs-talking-head-pack）及视频 QA 增强

`cs-talking-head-pack` 以 MIT 纯自研实现声明式四符号断句稿能量波谷精剪（输出帧精确 EDL、`-13 LUFS` 音频与 Schema v2 `phrase-timeline.json`）、macOS Vision 人物前景分割头顶高度测量人后大字排版、主讲人人脸防抖圆窗 + 对焦关系图，以及五阶段证据闸门（抽帧 4 位视觉校验码、HDR→SDR 预检、FFT 互相关音画偏移自愈与合成微音效）。同步升级 `cs-personal-ip-script` / `cs-chatcut-video-blueprint` 四轨开头包与完播四诊，以及 `cs-code-video` / `cs-code-story-video` 视觉校验码与音画同步校准。main 更新为 27 个任务技能与 1 个辅助技能；旧 Release 包保持原发布内容。

### 历史新增 · 通用 AIGC 视频生产引擎（cs-aigc-video）

`cs-aigc-video` 归入 `core` 包（同步下线旧版 `cs-chatcut-video-blueprint`）。采用「通用内核 `core/` + 可扩展题材包 `packs/`」架构：内核复用 `client_qa.py`、台词/旁白账本、角色→空景→`@场景地图`→人物入景逐图过目闸门、MAGI-2（`本机单节点 4–30s`）9+1 模块提示词与 A4 PDF 三件套；内置 `packs/biography`（人物传记/致敬纪念，含事实核查表、音轨字幕对轨表与 `bio_srt_cleaner.py`）、`packs/leadgen`（通用公域热点获客，从年会解耦）与 `packs/gala`（企业年会私域成交）。

### 历史新增 · 企业年会视频提示词生产系统（cs-aigc-video）


#### 年会台词全文防遗漏

`cs-aigc-video` 写提示词前先完成连续剧本和独立 `speech-ledger.json`，保留原句后逐句分配节点；跨段拼接还原全文，不用摘要代替对白。SOP 校验与 PDF 导出支持 `--speech-ledger`，核对全文、角色、声道、节点时码与顺序，拦截空正文、占位文字、人声重叠和明显超速；未提供清单时明确全文覆盖未核验。画布交接分别回读提示词和平台对白字段，自动检查不代替人工内容审定。

### 历史新增 · 徐霄羽公开材料人物思维顾问（cs-sue-xu）

`cs-sue-xu` 归入可选包 `extras`（`14 core + 3 ip + 3 extras = 20`）。基于徐霄羽（Sue Xu / 硅谷徐博士）公开访谈与发文蒸馏出 C1–C4 核心机制（可积累优势、需求与交付、人与信任网络、动机与匹配）与 H1–H8 情境启发式，附完整证据账本、决策备忘录模板与防漂移评估集，严格区分本人公开观点、基金策略、采访摘要与框架推断。
