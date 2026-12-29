---
name: cs-aigc-video
description: "通用 AIGC 定制视频提示词与全流程生产引擎（通用内核 core + 题材包 packs）：默认对齐 MAGI-2（4–30 秒动态时长、1080p 25fps 同步音频、单节点最多 10 张多图参考、不用首尾帧）；内置人物传记/致敬纪念（packs/biography）、公域热点获客（packs/leadgen）、企业年会私域成交（packs/gala）三大题材包，共享来稿澄清、台词账本、角色→空景→@场景地图→人物入景逐图过目闸门、9+1 提示词与 A4 PDF 三件套；全程人工逐关确认，严禁自动生产视频。触发词：$cs-aigc-video、cs-aigc-skill、暖阳 CCD 漫画写真、第四十个人风格、通用 AIGC 视频、huichang-skill、皮克斯 3D 角色设定、角色三视图、定制视频制作流程、人物传记/高管荣休视频、公域获客短视频、年会 skill、cs-nh-skill、年会视频提示词、年会方案 PDF、视频编剧/导演/美术/文字分镜、多角色一致性、换装接戏、物品四视图、连续动作提示词、参考视频再创作、电影级运镜/转场/表演/声音导演、提示词修复、动态分镜预演、Animatic、多格初审、成片审片、四线程审核、交付打包。"
---

# CS 通用 AIGC 视频生产引擎（`cs-aigc-video`）

先识别交付范围。单阶段任务按下方入口直接进入，完成该阶段即停。完整项目才执行下方六步。旧称 cs-nh-skill 的年会获客走 leadgen，预告和成交手册走 gala，交付时读取[年会指南](packs/gala/delivery.md)。

> **人工逐关确认铁律（按需生图 · 严禁自动生产视频 · 最高优先级）**：本 Skill 默认**只产出可复制的生图提示词、MAGI-2 动态时长视频节点提示词、音轨对轨/后期包装表与制作手册（`.md` / `.html` / `.pdf` / `.docx`），零积分消耗**。**所有关键环节必须由人确认，严禁擅自生成图片，更严禁自动生产任何视频**（无论 API、脚本还是界面点击，均不得擅自触发视频生成或扣费）。仅在用户明确下达出图指令后才按清单分批出图；**每张新增或修改的角色图/场景图必须逐张发给用户过目确认（`approved`）后才能嵌入新版 PDF**；定稿后仅按指令摆放入画布，停在「已入画布、待人工确认」状态。

---

## 单阶段入口

单做审稿、编剧、导演、美术或分镜时，仅补问影响当前任务的缺项，不强制选择画幅、生成模型或 PDF。进入视觉设计前沿用已有风格，未定先问。客户只要求澄清时先走模式 C。

- 常用提示词原文、剧本与导演台、角色或物品四视图、单人或双人白模（白膜）、二创、超分重建、油金画风、模型易错检查 → [AIGC 大师 prompt 原文库](core/references/master-prompts/index.md)。按任务选读，保留用户原文与适配稿的区别。
- 双人对白与旁白、物品四视图、连续动作、参考视频再创作、四线程审核 → [制作提示词与协作模板](core/references/production-templates.md)。按需选段。完整制作项目开工时按[项目复杂度](core/references/production-templates.md#5-四线程协作)选择单人或四线程，单阶段任务默认单人。
- 项目接手、进度、审核、返修、版本和交付 → [项目管理与交付](core/references/project-delivery.md)。先读当前文件和记录，单做进度查询不启动制作。
- 故事创作、改稿、对白或节奏诊断 → [编剧工作台](core/references/screenwriting.md)。只审不改，已经定稿直接沿用。
- 专项视听设计按需读[电影级视听技法速查库](core/references/cinematography-kit.md)（运镜 / 转场 / 表演 / 声音）。只做设计时交付可执行指令与复核点，不启动生成。
- 导演阐述、群像表演、走位、视听节奏 → [导演工作台](core/references/directing.md)。用原文和场号工作，缺剧本时标明暂定依据。
- **角色定妆、单图、三视图、四视图、动物或拟人角色及返修** → 先读[角色视图规范](core/references/character-views.md)，优先于题材包和风格模板。先核实角色本体，逐格定义角度，审原图后填写 view_review，未通过禁止进入入景、PDF 定稿或视频挂图。
- 角色设定、环境、道具和视觉统一 → [美术工作台](core/references/art-direction.md)。只做设定不出图。需要皮克斯 3D 触感角色设定图/三视图/换装对比（原 `huichang-skill`）时，直接读取内置模块 [皮克斯 3D 风格与角色设定](core/styles/huichang-pixar/README.md)（含 6 组锚点图与提示词脚本）。
- 拆镜、镜头组合和接戏检查 → [分镜工作台](core/references/storyboarding.md)。先交文字表，沿用已确认台词。
- 图片资产盘点、复用、出图批次或返修 → [图片资产工作台](core/references/asset-production.md)。盘点与编排不触发生图。
- 多角色、跨镜回归、换装或道具交接 → [角色记忆工作台](core/references/character-memory.md)。新建多角色项目在分镜确定后建档，正式编译前回放，沿用已确认母版。
- 已有成片、按秒挑错或返修复审 → [实际成片审片与返修](core/references/film-review.md)。先核对实际文件与剪辑时码，未看未听不填通过。
- 图片、视频敏感词审核 → [提示词内容预检](core/references/prompt-review.md)。每批出图前、节点编译后及返修后核对最终文本，逐条处理命中项。
- 视频稳定性、穿帮、变脸、串词或提示词修复 → [风险预检与修复](core/references/video-stability.md)。先区分文字风险和实拍回看证据，保留原稿。
- 视频提示词、节点编译或复核 → [视频提示词工作台](core/references/video-production.md)。只编译本地文件，不触发生成。
- 完整创作按第三步依次读取四份工作台。需要格式示范时看[同场戏的四阶段交付](core/references/creative-example.md)，不继承示例题材、时长或台词。

## 模式 C：客户来稿澄清（有客户剧本/资料时优先）

用户提供客户剧本、人物履历资料、需求文档或聊天反馈，并要求“先审需求 / 帮我问客户 / 减少返工”时，先读取 [core/references/client-script-intake.md](core/references/client-script-intake.md)；涉及成交边界、修改口径与本机私有规则时同步读取 [core/references/business-flow.md](core/references/business-flow.md)。输出**来稿诊断 → 可直接转发客户的一轮问题清单 → 回复后的需求确认单与变更表**。凡交付 PDF 且存在未决疑点或客户疑问，必须在手册 JSON 写 `client_qa` 生成 `PART 00` 页。

---

## 风格确认与提示词审读（涉及视觉创作时执行）

- **风格未明确，先问用户想要什么风格**，可给写实电影、成熟电影感 3D、电影感细绒毛毡 3D、国潮、科幻、复古或用户自带参考；选项平等，不默认皮克斯，也不局限 `视觉画风 S1–S6`。已有本项目明确选择则沿用，不重复问；“你推荐”先给建议供选择，“按默认直接出”也不等于选中了 `视觉画风 S1`。
- 用户说“皮克斯效果不好”时，先确认想换方向还是保留 3D 调整比例、脸型、材质或灯光；有当前图片/提示词就实际查看，没有则说明尚不能判断具体成因，不擅自断言模型问题或立即批量重做。
- 转入年会流程或收到其他 Skill 交接时，保留已确认风格、参考图、排除项与原始提示词；**必须读取题材包和内核的实际风格词块、脚本输出及将采用的角色/空景/视频节点提示词**，按已确认风格逐项修订。具体检查与交接格式见 [风格确认与提示词审读](core/references/style-prompt-review.md)。仅复用流程不代表继承默认美术。

## 第一步：开工分流（选择题材包与核心规格）

先读已有交接和来稿。把影响本轮工作的未知项合并为一轮问题，最多四问。已确认内容直接沿用。仅审文字、查进度或执行校验时跳过视觉问卷。

1. **选择题材包（`packs/`）**：
   - **`packs/biography`｜人物传记 / 致敬纪念**：高管荣休、员工周年致敬、创始人成长史、个人/家族传记（真实履历时间线 + 多年代真人参考 + 旁白/字幕精确对轨 + 真实照片墙收尾）。
   - **`packs/leadgen`｜通用公域热点获客**：抖音/视频号/小红书 `15s–45s` 引流获客视频（适用于推年会定制、推传记定制或任意行业客户引流；强 Hook + `9:16` 3:4 安全区 + 防限流收单卡）。
   - **`packs/gala`｜企业年会私域成交**：`15s` 老板专属逼单 Demo（B1）或 `60s / 90s / 135s` 全流程定制成交手册（B2）。
   - **通用自定义题材**：仅使用 `core/` 通用工业底座，按客户剧本结构执行。
2. **视觉画风（`视觉画风 S1–S6`，详见 [core/references/style-matrix.md](core/references/style-matrix.md)）**：
   - “第四十个人风格”“暖阳 CCD”“视觉 S6”选用[暖阳 CCD 漫画写真](core/references/style-matrix.md#s6暖阳-ccd-漫画写真)，仅作可选画风。
   - 按已确认参考选择或自定义。**命名消歧**：`视觉画风 S1–S6` 锁定全片统一美术材质，与单节点时长及调度档位 `镜头样式 S0–S5` 严格分开记录，切勿混用。
3. **画幅与目标片长**：
   - 画幅：公域获客默认 `9:16 竖屏`（锁纵向 `22%–78%` 安全区）；人物传记与年会大屏默认 `16:9 横屏`（宽屏可选 `21:9`）。
   - 片长：按题材与语速定量分配 `4–30s` 整数动态节点，严禁机械按 15s 平分，且总和必须严格闭合（`∑T_i == 目标片长`）。
4. **交付物规格**：
   - 完整手册默认产出版本对齐的 **A4 审校与制作手册 PDF 三件套**（`.md` + 离线 `.html` + `.pdf`，支持 `editorial-warm` 暖象牙画册风与 `luxury-noir` 黑金轻奢风；按需调用 `core/scripts/export_docx.py` 导出 `.docx`）。
   - 若选 `packs/biography`，同步产出**传记事实核查表**、**音轨与字幕精确对轨执行表**及清洗后的无标点 `.srt` 字幕。

---

## 第二步：渐进式加载规范（按选定题材包读取）

### 按当前步骤加载（同一版本只读一次）
- **MAGI-2 动态节点（`镜头样式 S0–S5`）与 `9+1` 提示词**：[core/references/magi2-dynamic-nodes.md](core/references/magi2-dynamic-nodes.md) 与模板 [core/templates/magi2-node-prompt.md](core/templates/magi2-node-prompt.md)
- **台词/旁白完整性关口**：[core/references/speech-production.md](core/references/speech-production.md)
- **资产生产与逐图过目闸门**：[core/references/scene-production.md](core/references/scene-production.md)
- **提示词内容与敏感词预检**：[core/references/prompt-review.md](core/references/prompt-review.md)
- **仅交付手册时读取 A4 PDF 规范**：[core/references/pdf-delivery-standard.md](core/references/pdf-delivery-standard.md)
- **画风矩阵（`视觉画风 S1–S6`）**：[core/references/style-matrix.md](core/references/style-matrix.md)
- **订单业务流程与成交边界（含本机私有规则路径）**：[core/references/business-flow.md](core/references/business-flow.md)

### 题材包专属规范（`packs/`，按所选题材读取）
- **人物传记**：必读 [packs/biography/pack.md](packs/biography/pack.md)，使用模板 [biography-fact-sheet.md](packs/biography/templates/biography-fact-sheet.md) 与 [audio-subtitle-sync.md](packs/biography/templates/audio-subtitle-sync.md)，字幕清洗/顺延调用 `packs/biography/scripts/bio_srt_cleaner.py`
- **公域获客**：必读 [packs/leadgen/pack.md](packs/leadgen/pack.md) 与 [packs/leadgen/leadgen-hot-playbooks.md](packs/leadgen/leadgen-hot-playbooks.md)
- **企业年会**：必读 [packs/gala/pack.md](packs/gala/pack.md)、[packs/gala/sop-yangguang-standard.md](packs/gala/sop-yangguang-standard.md) 与 [packs/gala/industry-archetypes.md](packs/gala/industry-archetypes.md)

---

## 第三步：编剧、导演、美术、文字分镜

跨阶段交接时读取[四阶段执行表与连续镜头示例](core/references/creative-stages.md)。按委托范围依次交付连续剧本与独立台词账本 → 逐场表演、调度与声音切点 → 角色、场景、道具与材质设定 → 带时码和资产依赖的文字分镜。各阶段沿用已确认成果，标明待确认项。分镜确认后按缺图清单进入资产制作。仅审稿或只做某阶段时在约定范围停下。

## 第四步：资产制作、视频节点与交付检查

1. **台词/旁白完整性关口**：逐句录入 `speech-ledger.json`，拆镜后校验跨段拼接还原全文，不得擅自删改或用“接上句/致辞略”概括。传记类项目同步完成 `音轨与字幕精确对轨执行表`（标注画面起止事件锚点与排比 `0.5–0.8s` 停顿）。
2. **资产生产流水线与逐图过目闸门**：
   - 先按[图片资产工作台](core/references/asset-production.md)核对现有母版、依赖和授权批次。
   - 顺序：**角色定妆（传记锁多年代与体态，年会变装按需锁双造型）→ 空景与关键道具母版 → 按需制作 `@场景地图`（AI 干净俯瞰底图 + `core/scripts/blocking_map.py` 精准叠标）→ 人物入景分镜图 / 历史合影 3D 还原 → 逐图审核 → 按指令入画布**。
   - **硬闸门**：每张新增/修改的角色图或场景图，必须先单独发用户确认 `approved` 后才可嵌入新版 PDF。
3. **MAGI-2 `9+1` 动态视频节点纪律（`镜头样式 S0–S5`，与 `视觉画风 S1–S6` 区分）**：按[视频提示词工作台](core/references/video-production.md)执行。
   - 镜头样式 `S0 (4–6s)` 极速闪切、`S1 (4–8s)` 定场空景（严禁挂人物参考图）、`S2 (7–14s)` 高燃快切、`S3 (12–22s)` 标准叙事、`S4 (23–30s)` 完整戏剧场（必挂 `@场景地图`）、`S5 (23–30s)` 一镜到底重头大戏（时间轴段数 `K >= max(4, ceil(T/8))`）。
   - 每节点动态挂载 `1–10` 张 `refImages`（`@图1..@图N`），未出场角色严禁挂载；无对白节点必须折叠【角色台词】为闭口声明，防模型乱动嘴。
   - 字幕、大字标题、人设卡、收单卡 100% 与视频生成解耦，走后期叠字或高清静态海报落版。

---

完整项目在视频制作前执行[逐条分镜与多轮改稿](core/references/shot-review.md)。每条生成任务沿用原 N/V 编号并绑定 SH 全彩分镜组。按 L1–L4 判断移动图，复杂交叉调度分阶段出图。缺图只能交草案。新完整项目按[导演手册操作](core/references/shot-usage.md)调用 `export_pdf_bible.py director`，每次确认另存客户册、导演手册和每轮修改单，复查影响和实际视频。历史 project-bible 工程及专项手册保留 build。

每条视频独立输出完整 9+1 模块。按[长镜头母版](core/references/master-prompts/长镜头视频通用提示词.md)固定每个 SH 时间段的景别、机位、运镜、画面、动作、环境动态、结束画面。按[导演台](core/references/master-prompts/导演台%20prompt.md)分列接入转场、风险与简化备选。禁止“同上”。模型正文保留本镜专属禁忌和全部 14 条通用约束。项目风格、人物与道具母版跨镜复用。时间、实际参考图编号、动作及原台词据实填写，不机械固定秒数。统一用 compile_video.py 编译，缺字段仅出草案。

### 分镜确认与动态预演（完整项目必经）

完整商业定制默认执行[导演级分镜、客户逐阶段确认与逐版 PDF 归档](core/references/shot-review.md)。每个关键动作、表情和机位变化均补独立画面，不设格数上限。D 静态分镜与 P 动态预演分别签认，未取得本版预演确认不得进入正式视频制作。每个重要阶段及每轮修改确认后立即另存 PDF，最终汇总，禁止覆盖历史。

按[预演操作](core/references/animatic.md)执行。先逐条多格构图初审，确认后制作独立高清无字图，复杂动作逐格连续制作。逐张获批后本地剪成无声动态分镜，复核切点、台词、出场与衔接，再出客户预演版。保存本版确认后方可转正式视频环节。上文禁止自动生产视频的规则保留，本地已授权的静帧剪辑预演不调用生成模型、不扣积分，不能替代成片或正式生成授权。客户只看获准的创意、美术、分镜、样片及修改结果，内部资料不得混发。

## 第五步：项目交接与交付模式（默认 A4 图文 PDF 三件套）

跨阶段项目开始时按[项目管理与交付](core/references/project-delivery.md)建立或读取项目范围。每轮变更后更新记录并核对受影响阶段。**进入交付模式时，默认按[A4 PDF 交付规范](core/references/pdf-delivery-standard.md)调用 `core/scripts/export_pdf_bible.py` 产出版本对齐的 A4 图文画册 PDF 三件套（`.pdf` + 离线 `.html` + 可复制 `.md` + 整本 `--contact-sheet` 缩略验收图）**；仅需纯文字脚本且无嵌图/客户问答页时，才改用 `text_manual.py`。收尾列出可编辑源文件、复现方式、验证结果、交付路径和未完成项。用户确认、生成授权、打包和外发分别记录。

## 第六步：核心脚本速查

通用项目从 `shot-plan.json` 和资产清单进入编译，交付模式默认用 `export_pdf_bible.py`（支持 `--pack general|biography|leadgen|gala`，自定义题材用 `general` 不套用年会演示词）。


| 脚本路径 | 用途 |
|---|---|
| `core/scripts/animatic.py` | 多格构图初审与 25fps 分镜预演 |
| `core/scripts/director_book.py` | 由 director 子命令调用，逐条图册、签核与修改影响 |
| `core/scripts/shot_review.py` | 仅兼容历史 clips 附件，新项目不重复录入 |
| `core/scripts/export_pdf_bible.py` | **交付模式默认**：A4 图文画册 PDF 三件套（`.pdf`/`.html`/`.md`）+ 缩略验收图 + 时长闭合/正则校验 |
| `core/scripts/text_manual.py` | 轻量纯文字手册与版本校验索引（无嵌图/无客户问答页时使用） |
| `core/scripts/project.py` | 初始化、审核记录、交接报告与本地交付包 |
| `core/scripts/character_memory.py` | 逐镜回放角色状态、检查交接并生成含档案的导演稿 |
| `core/scripts/film_review.py` | 成片解码、逐镜取帧、问题回放与新版复核 |
| `core/scripts/preflight_video.py` | 定位风险、输出独立修复候选并复检 |
| `core/scripts/video_risk.py` | 视频稳定性、穿帮与提示词冲突风险规则引擎 |
| `core/scripts/prompt_review.py` | 图片与视频提示词敏感词及高风险内容本地预检 |
| `core/scripts/compile_video.py` | 分镜、资产、导演稿和台词账本编译为逐节点提示词 JSON |
| `core/scripts/asset_plan.py` | 从分镜建立资产清单、检查依赖版本与节点挂图顺序 |
| `core/scripts/check_shot_plan.py` | 顺剪计划的时码、资产、交接状态与本机节点限制检查 |
| `core/scripts/client_qa.py` | 客户来稿疑问单与 PDF PART 00 生成 |
| `core/scripts/speech_integrity.py` | 台词/旁白账本完整性硬校验 |
| `core/scripts/blocking_map.py` | `@场景地图` 本地精准叠标（同步产审稿版与无字视频参考版） |
| `core/scripts/gala_prompt_builder.py` | 语速反推时长（`calc-duration`）与 9+1 提示词脚手架 |
| `core/scripts/validate_gala_sop.py` | 节点时长闭合、参考图上限与结构硬校验 |
| `core/scripts/export_pdf_bible.py` | 导出版本对齐的 A4 PDF 三件套（`.md` / `.html` / `.pdf`） |
| `core/scripts/export_docx.py` | 导出 `.docx` Word 手册 |
| `core/scripts/selftest.py` | 运行内核单元测试与回归自检 |
| `core/scripts/lint_skill.py` | Skill 文档结构、路径引用与规范静态体检 |
| `packs/biography/scripts/bio_srt_cleaner.py` | 传记 `.srt` 字幕一键去标点、时间轴整体偏移与专有名词大小写锁定 |
