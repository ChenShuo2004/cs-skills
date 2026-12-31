# 更新日志

## 2026-12-31

- 新增 `cs-film-director`（`core` 核心包，仓库共 **9 个注册技能**：`core` 8 个 + `extras` 1 个）：聚焦商业故事、个人 IP 剧情短片与强冲突微短剧的白皮书式剧本架构与高潮剧本写作，内置五段式架构模板、行内【爆点批注】规范、4 大商业/IP 剧情母题与精准改稿纪律；默认纯剧作交付，不输出 AI 提示词或拍摄参数。同步更新注册表、路由、模型依赖、双语 README 与文档清单。

## 2026-12-29

- `cs-aigc-video` 增加 S6 暖阳 CCD 漫画写真，角色设定与换装提示词统一三视图角度要求。资产清单新增 `view_review`，旧清单需对照原图补录当前版本的视图复核结果。
- Node 与 Bash 安装器统一拒绝已移除的 `--pack ip`。核心包内置原角色设定模块，可用 `--pack extras` 单独安装人物顾问。校验脚本检查技能入口中的失效路由。

## 2026-12-25

- 精简主库至 **8 个注册技能**（`core` 7 个 + `extras` 1 个）：
  - 将 `huichang-skill`（皮克斯 3D 触感角色设定、锚点图与 `build_prompt.py`）完整融合进 `cs-aigc-video/core/styles/huichang-pixar/`，并移除独立的 `huichang-skill`。
  - 移出 `cs-auto-videl`、`cs-checkpoint-version`、`cs-code-story-video`、`cs-code-video`、`cs-codex-image`、`cs-guoshen`、`cs-kai-cover`、`cs-web-promo-film`、`cs-talking-head-pack`、`cs-xiaohuang-skill`、`cs-digital-human-product-video-pipeline`，同步更新注册表、路由、模型依赖、文档与测试脚本。

## 2026-12-24

- cs-poster 新增 18 款标题排版、3 款带角标的人物封面和 9 款底部标题，修复透视排字裁切。

- cs-poster 宣传封面统一标题字形与颜色，按画面自由排版。新增透明标题层脚本，支持三种水平对齐和可选透视。

## v0.7.0 · 2026-10-06

- 统一本地与 GitHub main 的技能集合：22 个任务技能与 1 个执行辅助技能，保留两边已有的内容、视频与工程能力。
- 用 cs-run 串联 README 优化：cs-writer 整理产品入口与示例，cs-clean-code 核对实际目录、依赖与安装，cs-github-push / cs-ending-time 完成交付。
- 增加跨平台 Node 安装器：内容一致直接跳过，显式更新先备份，再逐文件 SHA-256 核对；支持 Windows 目录占用时备份后更新文件。
- 修复 Git Bash 将软链接静默复制的问题：要求真实链接，缺权限时明确提示使用 Node 安装器。
- 完整安装包包含技能、资产、工具、模型清单与中英文说明；附逐文件哈希和安装包 SHA-256。模型权重与私人工作区不打包。
- 统一路由、注册表、模型依赖与行为案例，修复独立安装的跨技能资源引用和固定电脑路径。

## 未发布

- cs-aigc-video 新增跨镜角色状态回放、成片取证、返修问题继承与交付版本检查。

### AIGC 视频统一工作流

- 将 cs-nh-skill 并入默认安装的 cs-aigc-video。年会获客走 leadgen，预告与手册走 gala。脚本迁至 core/scripts，沿用原本机配置。
- 增加编剧、导演、美术、分镜、资产依赖、MAGI-2 提示词编译与风险预检、项目审核和手册打包。本机单节点按 4–30 秒规划。

### 2026-12-18：AIGC 风格确认与年会提示词审读

- `cs-aigc-video` 与 `cs-nh-skill` 在风格未明确时先询问，取消默认皮克斯和零崩脸保证；年会路由传递已确认风格并读取实际提示词，审查角色、空景、视频及中英文材质冲突。
- 区分成熟数字 3D 与手工毛毡定格，S1 保留历史代号但去掉混合 Pixar/Laika 的提示词；两个建档脚本的 `init` 现在必须显式传入 `--style`，模板、传记/年会题材包与入口同步调整。

### 2026-12-17：全面升级 `cs-ppt` 至 v3（三轨交付 + 旧 PPTX 解构 + Visual-First QA）

- 新增 `cs-ppt/scripts/unpack_pptx.py`（纯 Python 标准库）：一键解构任意旧 `.pptx` 的逐页标题、正文、表格、演讲者备注与嵌入图片，输出字墙/缺标题/缺备注体检报告，打通 `upgrade` 重构闭环。
- 新增 `cs-ppt/scripts/build_native_pptx.py`：从声明式 `deck-spec.json` 构建纯原生可编辑 16:9 `.pptx`（支持 4 套瑞士主题、原生形状/表格/柱状图/KPI/演讲者备注），形成「互动 HTML 舞台 + Retina/Hybrid PPTX + 纯原生可编辑 PPTX」三轨交付。
- 新增 `cs-ppt/references/storyline-and-charts.md`：沉淀麦肯锡 Action Title 结论句规范、4 套黄金叙事骨架与 8 种零依赖 SVG 数据可视化组件，并在 `SKILL.md` 固化 Visual-First QA 强制审图闭环。

### 2026-12-17：新增通用 AIGC 视频生产引擎 `cs-aigc-video`，下线 `cs-chatcut-video-blueprint`

- 新增 `cs-aigc-video`（归入 `core` 包）：采用「通用工业内核 `core/` + 可扩展题材包 `packs/`」架构，统一沉淀客户来稿澄清、台词/旁白账本、角色→空景→`@场景地图`→人物入景逐图过目闸门、MAGI-2（`0–45s`）9+1 动态节点提示词与 A4 PDF 三件套交付。
- 内置三大标准题材包：`packs/biography`（人物传记/致敬纪念：真实履历事实核查表、多年代体态与历史合影 3D 站位锁死、音轨字幕精确对轨执行表与 `bio_srt_cleaner.py` 无标点/时间偏移清洗工具）、`packs/leadgen`（通用公域热点获客短视频，从年会业务解耦）、`packs/gala`（企业年会私域成交）。
- 删除旧版 `cs-chatcut-video-blueprint` 并同步更新注册表、路由测试、契约与文档。

### 2026-12-13：年会台词全文防遗漏校验

- 新增连续剧本 → 独立台词清单 → 节点分配 → 全文覆盖核对 → 画布对白独立回读流程，防止漏句、截续词和以摘要替代台词。
- SOP 与 PDF 导出支持 `--speech-ledger`，核对全文拼接、角色、节点、时码、顺序及重复；缺清单时明确 `not_checked`。拦截空正文、占位文本、多人混写、重叠发声与明显超速。
- 时长反推超限时返回失败和实际所需时长，不再推荐强制压成 45 秒；同步示例、台词清单与回归。

### 2026-12-13：年会 Skill 新增场景俯瞰圆形动线启动图与混合移动流程

- 新增 `cs-nh-skill/scripts/blocking_map.py`：支持 `init / render / split-grid`，采用“AI 生成干净 90° 俯瞰空景底图 + 本机脚本精准叠加实心圆起点、虚线圆途经/落点、平滑路线箭头与机位视锥”两步法，一次产出审稿版（带图例嵌 PDF）与画布纯净视频参考版（无底栏汉字），并支持审过后将 `1×3`/`2×2` 连环移动格裁切去缝。
- 升级 `gala_prompt_builder.py`：支持 `blocking_maps` 编译（含两步法与一步生图备选）及 `shots` 的混合移动模式（`static / sheet / sequence`）。
- 升级 `validate_gala_sop.py`：自动拦截挂载俯瞰圆形动线启动图却漏写防俯视图/圆点/箭头污染禁令的脚本，拦截直接上传未裁切移动连环格，并提醒单段默认移动参考张数（起+落 2 张，复杂转折最多 3 张）。
- 支持通过 `--video-model` / `$CS_NH_VIDEO_MODEL` / 本机私有配置 `~/.config/cs-nh-skill/local-prefs.json` 覆盖视频模型（支持 `MAGI-2`：4–30s、21:9 等画幅、单段 `refImages ≤ 10` 硬校验，公开仓库默认保持通用 Seedance 2.0 兼容）。
- 同步更新 `scene-production.md`、`pdf-delivery-standard.md`、`SKILL.md`、`selftest.py`（新增第 8 组回归测试）与路由案例。

### 2026-12-12：年会 Skill 的 PDF 增加客户疑问与需求确认页

- `export_pdf_bible.py` 新增 PART 00（紧跟封面）：待确认问题（★ 阻塞项）、客户疑问与答复、制作规则确认卡、需求变更记录与客户签字栏；同步输出到 Markdown。
- 新增 `client_qa.py` 校验：状态合法、有答复不得标待回答、已确认需确认人、价格/轮次/周期类答复必须注明依据；支持 `--rules` 读取本机私有业务规则，缺失时降级为“以报价单为准（待补）”，规则口径未统一时告警。
- 新增 `business-flow.md`：按团队年会 SOP 整理七步流程、三条红线、成交前四问与投产确认清单；报价与返工单价只放本机私有文件，不入公开仓库。

### 2026-12-12：年会 Skill 增加客户来稿澄清、场景图生产与自然衔接

- 新增模式 C：先审读客户剧本、集中提问再改编，按客户回复维护需求确认单与变更表；不替客户确认、不擅定修改次数或收费。
- 明确角色定妆 → 空景母版 → 人物入景分镜图 → 逐图审定 → 入画布流程，新增图片依赖、版本与审核状态规范，附新版生产流程图。
- 取消首尾帧模式与尾帧截图接力，使用全能参考和动作、视线、运镜、声音衔接；保留按批授权出图与人工触发视频生成边界。
- 提示词编译器支持 `shots`；更新 SOP 校验器、回归、示例、PDF 模板与中英文入口文档。

### 2026-12-11：收录徐霄羽人物思维顾问（`cs-sue-xu`）与升级年会 A4 PDF 审校手册三件套

- 将 `$cs-sue-xu`（徐霄羽 / 硅谷徐博士公开材料人物思维顾问，v2.0.0）纳入主仓可选分组 `--pack extras`（`14 core + 3 ip + 4 extras = 21` 个注册技能），随包提供 C1–C4 核心机制、H1–H8 情境启发式、公开证据账本、决策模板与防漂移评估集，严格区分本人公开观点、机构策略与框架推断。
- 升级 `$cs-nh-skill`：新增双方案通用 A4 审校与制作手册 PDF 三件套规范（`references/pdf-delivery-standard.md`）与生成器（`scripts/export_pdf_bible.py`），支持 `editorial-warm` / `luxury-noir` 双主题、正则防漏改自检、离线内联图片 HTML、A4 PDF 与全页缩略验收图，强化全程人工逐关确认与严禁自动生产视频铁律，并扩展 `selftest.py` 回归覆盖。
- 同步技能注册表、`$cs-run` 路由、模型注册表与依赖说明、中英文 README、技能清单、路线图、路由行为案例与安装分组测试。

### 2026-12-10：收录企业年会视频提示词生产系统（`cs-nh-skill`）

- 将本机孵化的 `$cs-nh-skill` 正式纳入主仓可选分组 `--pack extras`（`14 core + 3 ip + 3 extras = 20` 个注册技能），覆盖公域热点获客短视频提示词包（方案 A）、私域逼单 15s 预告 Demo（方案 B1）与 60s/90s/135s 全流程定制成交 Seedance 2.0 `OUTPUT` 制作手册（方案 B2）。
- 保留按需生图铁律（默认零积分消耗，仅在用户明确要求出图时调用宿主图像工具或联动 `$huichang-skill`）及 S1–S5 五套视觉画风矩阵、6 大行业角色母版与样例文档。
- 纳入零依赖 Python 3 工具链（`gala_prompt_builder.py`、`validate_gala_sop.py`、`export_docx.py`）并接入 `selftest.py` 到 `scripts/run-regression.mjs`；同步技能注册表、`$cs-run` 路由、模型依赖、中英文 README、技能清单、路线图与安装分组测试。

### 2026-12-09：宣传图文包增加封面构图方法

- 在 `cs-poster` 的宣传图文包模式（原 `cs-push`）中整合 Oh My Cover Design 的 10 种构图方法、人物与道具互动描述、前中后景和参考图用途映射，按需加载。
- 明确已有参考直接沿用、人物可选、输入编号按实际素材映射；保留实际出图、发布标题、正文和标签交付，不继承强制逐项提问或只输出提示词的流程。
- 记录上游提交和适配边界，同步入口文档与行为验收案例；保留当前 19 个注册技能及分组结构，不新增入口、生成服务或依赖。

### 2026-12-09：仓库全面精简与分组安装重构（`30+1` → `14 core + 3 ip + 2 extras = 19`）

- 整合远端 `origin/main` 的 `$huichang-skill`、`$cs-poster` 与 `$cs-push`，并将全库从 31 个顶层入口收拢为 **19 个注册技能**，默认安装从 30 个降至 **14 个硬核通用 `core` 技能（-53%）**。
- **合并吸收（6）**：`cs-github-push` → `$cs-ending-time`；`cs-chatcut`（含 `zero-to-one-guide.html` 与 `planning-templates.md`）→ `$cs-chatcut-video-blueprint`；`cs-push`（含 `promo-delivery-template.md`）→ `$cs-poster`；`cs-personal-ip-script`（含 `opening-and-retention.md`）→ `$cs-writer`；`cs-knowledge-film` 与 `cs-pixel-explainer` → `$cs-code-video/presets/`（完整保留引擎、脚本、参考与素材）。
- **降级为共享文档 / 规则（2）**：`cs-narration-phrase-timeline` → `docs/phrase-timeline-schema.md`；`cs-recover-skill` → 精简为 `$cs-run` 与 `AGENTS.md` 执行复位准则。
- **移出主库（4）**：移除小众 CLI 封装 `cs-ralph-runner` 及 3 个 <40 行无脚本薄提示词（`cs-search-skill`、`cs-clean-code`、`cs-frontend-design`）；常规调研、前端与重构直接由宿主 Agent 执行。
- **新增 `--pack` 分组安装**：`scripts/install-skills.mjs` 与 `scripts/install.sh` 均支持默认 `core`（14）、`--pack ip`（3：`cs-kai-cover` / `cs-xiaohuang-skill` / `huichang-skill`）、`--pack extras`（2：`cs-auto-videl` / `cs-digital-human-product-video-pipeline`）、逗号组合（如 `--pack core,ip`）及 `--pack all`（19），同步支持非 `cs-` 前缀技能名与校验器 `pack` 字段校验。
- 重绘 README 全景封面图 [chenshuo-skills-cover.png](assets/chenshuo-skills-cover.png) 为 `14 core + 3 ip + 2 extras` 架构视图。

### 2026-12-07：真人口播气口精剪与竖屏包装、四轨开头与视频 QA 同步增强

- 新增 `$cs-talking-head-pack`（MIT 纯自研）：支持四符号声明式断句稿能量波谷切刀（输出帧精确 EDL、`-13 LUFS` 音频与 Schema v2 `phrase-timeline.json`）、macOS Vision 人物分割头顶 5% 分位遮挡排版（`behind-keyword`）、主讲人人脸防抖圆窗+对焦关系图（`pip-graph`）、演讲信息层（`stage-overlay`）及本地合成微音效。
- 新增五阶段防偷懒质量闸门与同步自愈工具：为 `$cs-talking-head-pack` 与 `$cs-code-video` 接入抽帧右上角 4 位随机视觉校验码、HLG/PQ HDR→BT.709 SDR 色彩预检，以及多窗口 FFT 互相关音画偏移无损修正（同步覆盖 `$cs-code-story-video`）。
- 升级 `$cs-personal-ip-script` 与 `$cs-chatcut-video-blueprint`：新增短视频四轨开头包、标题/封面 4 字分工、「换号专属性」五问过筛与中段完播四点诊断。
- 同步路由、技能与模型注册表、两份 README、行为案例及全量回归套件；main 更新为 27 个任务技能与 1 个辅助技能。

### 2026-10-08：过审预检

- 新增 `$cs-guoshen`，基于 huangbai-AI/guoshen 的 MIT 版本，保留原作者版权、规则来源及核查日期。
- 增加稿件、成片、卡审与修改后复查，交付定位报告和最小修改清单；个人偏好与官方规则分开。
- 标准库统一入口编排证据、规则、候选及报告模板，无覆盖、无模型自动下载、无自动发布/案例 PR。
- 同步中英文入口、路由、注册表、模型依赖和回归。main 为25个任务技能与1个辅助技能，旧 v0.7.0 包不变。

### 2026-10-06：视频下载与统一归档

- 新增 `$cs-video-download`，默认归档至 ~/Downloads/Videdown，支持目录配置与 403 浏览器媒体地址回退。
- 加入完整媒体验证、失败临时文件清理、无覆盖归档与来源记录；同步路由、注册表、安装入口及中英文说明。
- main 为 24 个任务技能；已有 v0.7.0 Release 包不变。

### 2026-10-06：Codex 内置生图与 Claude MCP

- 新增 `$cs-codex-image`：内置图片生成、参考图编辑、异步状态查询与真实图片预览；沿用 ChatGPT/Codex 登录，无 API Key。
- 增加可执行 MCP 安装器：检测可用 Codex、备份并保留其他配置、只读检查及显式出图测试；桌面配置支持 macOS。
- 同步路由、注册表、模型依赖与中英文入口，main 更新为 23 个任务技能；v0.7.0 完整安装包保持原发布内容。

### 2026-10-06：模型依赖、缓存检测与 README

- 增加逐技能模型注册表：沿用宿主 Agent，中文 WhisperX 组合按需选择，ComfyUI / Fish 权重以实际配置为准。
- 固定模型 commit、文件大小与官方哈希；离线检查，共用 HF 缓存，只补缺失，损坏需显式修复，并发下载互斥。
- 优化安装说明、技能清单与模型操作入口，增加缓存 / 损坏 / 续下 / 进程锁回归并接入统一检查。
- 实际本地模型文件校验不等于推理、GPU 或新会话行为验收；模型权重保持本地，不随 GitHub 仓库发布。


### 2026-10-02：自媒体剧本、分镜与逐图提示词

- 扩展 `$cs-chatcut-video-blueprint` 为自媒体剧本与制作蓝图入口，保留原调用名称；附逐镜分镜、完整逐图图片提示词和按需的视频动作提示词。
- 接通 `$cs-personal-ip-script` 到蓝图的连续交接；保留只要口播、已有稿件只补点名内容、真实录屏证据和最终音频时间边界。
- 新增按需的故事方法、镜图提示词规范与可复制文本包模板；同步总入口、UI、注册表、文档和五个行为验收场景。静态检查不代表新会话行为或生成画面效果。

### v0.6.0：面向当前强模型的执行优化

- 新增 `$cs-personal-ip-script`：将真实项目、经历或现场观察收敛为 60–90 秒实战判断口播，分离台词与演绎标注，不编造事实或强制 CTA。
- 全面审查并调整 14 个 Skill 入口：按任务复杂度执行，复用授权与有效产物，不再机械填表、重复确认。
- 将电商视频、蓝图格式、Ralph CLI 与生产并发细节移至按需参考；保留产品身份、样片审批与真实音频时间约束。
- 修复 Ralph 将 --no-commit 误称 dry-run、默认命令绕过宿主权限以及安装规则冲突。
- 更新 UI 提示、文档、递归资源检查和 25 个行为验收场景；验证记录区分静态检查、脚本回归和新会话实测。

### v0.5.0：数字人产品视频流水线

- 新增 $cs-digital-human-product-video-pipeline：以产品包为合同，按 plan、sample、batch 编排产品事实、口播、配音、数字人、产品场景、ChatCut 剪辑、Remotion 包装和最终验收。
- 固化预检状态、样片审批、无 BGM 规格、产品事实追溯和透明通道圆形 PIP 回退，不将通用自动剪辑重新引入库中。
- 扩展 $cs-chatcut-video-blueprint 的产品包交接；确认蓝图后的项目实操、样片和成片验收交给新流水线。

### v0.4.0：高频工作流执行合同

- 为 `$cs-frontend-design` 增加 Build / Iterate / Review 模式、Page Spec、State Matrix 与验证证据格式。
- 为 `$cs-clean-code` 增加 Cleanup Diagnostic Card、风险范围闸门与 Requirement → Implementation → Verification 映射。
- 为 `$cs-run` 增加多目标优先级和跨 Skill 交接表，确保“整理后提交”“做完后部署”等请求不会越权并行执行。
- 扩展自动契约、路由案例与发布前人工验收，覆盖上述行为。

## v0.3.0 · 2026-08-12

### 稳定性

- 将 `$cs-run` 调整为显式优先入口，明确任务直接进入下游 skill。
- 分离 `$cs-clean-code` 的本地质量职责与 `$cs-ending-time` 的交付职责；Git、PR、预览部署和生产部署采用逐项明确授权。
- 为 ChatCut 蓝图和小黄正文配图固化不可越界与默认确认边界。

### 质量体系

- 新增零依赖 Node 静态验证器、核心链路契约与路由案例。
- 新增统一回归命令，覆盖静态检查、`cs-auto-videl` Python 回归和 `cs-checkpoint-version` PowerShell 恢复测试。
- 新增 Windows GitHub Actions 质量门槛及 v0.3.0 发布前真人验收清单。

### 兼容性

- 所有 active `SKILL.md` frontmatter 仅保留 `name` 与 `description`，提升跨 Agent 兼容性。

- 将 `$cs-you-wendu-ip` 完整合并到 `$cs-xiaohuang-skill`；小黄成为“有温度”品牌 IP 与中文正文配图的唯一入口。
- 合并角色 DNA、媒介与形态、品牌提示词、QA 规则和示例资产；采用单一干净身份参考图，避免角色标准分叉。
- 将 `$cs-xiaohuang-skill` 的完整介绍与示例移入 skill 二级页面，根 README 只保留入口。
- 删除 8 张错误的小黄流程图；按小黄参考形象重绘 7 张带中文手写标注的原创示例图。

## v0.2.0 · 2026-08-09

### 新增

- 新增 `cs-you-wendu-ip`，用于稳定生成、修改和延展“有温度”固定品牌角色。
- 增加角色 DNA、媒介与形态、结构化提示词和 QA 检查四份按需参考。
- 增加角色原始参考图、2D 标准图、连接场景、3D 软胶和四形态结构示例。
- 增加 `有温度 IP` 16:9 仓库封面与 README 展示区。
- 根据视觉反馈将仓库封面改为无标题、无副标题的纯插画版本，只保留角色演变与连接叙事。

### 集成

- 将 `$cs-you-wendu-ip` 接入 `$cs-run` 路由、技能清单和仓库规划。
- active skill 数量由 10 更新为 11。

### 验证

- 使用 Skill Creator 校验器检查目录、frontmatter 和 `agents/openai.yaml`。
- 检查项目内图片格式、尺寸、README 相对链接和本机绝对路径泄漏。

## v0.1.0 · 2026-08-05

CS Skills 的首个公开版本，面向使用 Codex 构建产品、自动化工作流和 SaaS 的独立开发者。

### 包含内容

- 新增 `cs-run` 主入口，用一句话澄清目标并路由到合适的工作流。
- 整理产品设计、前端开发、代码质量、内容创作、深度调研、视频制作和交付收尾等技能。
- 增加可移植的作者信息、源码地址和兼容性元数据，方便跨 Agent 复用。
- 优化 README、技能展示名和安装指引。

### 安装

```text
帮我安装这个 skill：https://github.com/ChenShuo2004/cs-skills/tree/main/cs-run
```

推荐将整个仓库作为 skill 集合安装，并根据需要启用具体下游 skill。
