---
name: cs-aigc-video
description: "通用 AIGC 定制视频提示词与全流程生产引擎（通用内核 core + 题材包 packs 架构）：默认对齐 MAGI-2（0–45 秒场景驱动动态时长、原生 1080p 25fps 同步音频、单节点最多 10 张多图全能参考、不用首尾帧）；内置三大标准题材包——【人物传记 / 致敬纪念 packs/biography】（真实履历时间线核查、多年代真人与体态锁定、历史合影 3D 站位精准还原、旁白与无标点字幕精确对轨、真实照片墙收尾）、【通用公域热点获客 packs/leadgen】（15–45s 强 Hook 爆款骨架、9:16 纵向 22%–78% 安全区、尾帧防限流收单卡）、【企业年会私域成交 packs/gala】（15s 逼单 Demo 与 60s/90s/135s 定制成交手册、双造型工装/礼服）；共享客户来稿澄清、台词/旁白账本、角色→空景→@场景地图→人物入景逐图过目闸门、9+1 模块提示词与 A4 PDF 三件套交付；全程人工逐关确认、严禁自动生产视频。触发词包括 $cs-aigc-video、通用 AIGC 视频、人物传记视频、高管荣休视频、纪念传记、公域获客短视频、定制视频制作流程。"
---

# CS 通用 AIGC 视频生产引擎（`cs-aigc-video`）

基于 **「通用工业内核 `core/` + 可扩展题材包 `packs/`」** 架构的 AIGC 定制视频提示词与全流程执行手册生产系统。默认对齐 **MAGI-2（`model: "magi-2"`，`0–45 秒` 场景驱动动态视频节点）** `9+1` 模块提示词规范，一套内核同时覆盖**人物传记/致敬纪念、通用公域获客短视频、企业年会定制成交**及任意扩展题材。

```text
cs-aigc-video/
├── SKILL.md               # 总控入口：模式 C 来稿澄清 -> 开工分流 -> 渐进加载
├── core/                  # 通用内核：台词账本 · 场景/地图审图 · MAGI-2 9+1 · A4 PDF三件套
└── packs/                 # 可扩展题材包
    ├── biography/         # 人物传记/致敬纪念（履历核查 · 多年代体态与合影 · 音轨对轨 · SRT清洗）
    ├── leadgen/           # 通用公域热点获客（15-45s 强Hook · 9:16 3:4安全区 · 防限流收单卡）
    └── gala/              # 企业年会私域成交（15s 逼单Demo · 60/90/135s手册 · 双造型工装/礼服）
```

> **人工逐关确认铁律（按需生图 · 严禁自动生产视频 · 最高优先级）**：本 Skill 默认**只产出可复制的生图提示词、MAGI-2 动态时长视频节点提示词、音轨对轨/后期包装表与制作手册（`.md` / `.html` / `.pdf` / `.docx`），零积分消耗**。**所有关键环节必须由人确认，严禁擅自生成图片，更严禁自动生产任何视频**（无论 API、脚本还是界面点击，均不得擅自触发视频生成或扣费）。仅在用户明确下达出图指令后才按清单分批出图；**每张新增或修改的角色图/场景图必须逐张发给用户过目确认（`approved`）后才能嵌入新版 PDF**；定稿后仅按指令摆放入画布，停在「已入画布、待人工确认」状态。

---

## 模式 C：客户来稿澄清（有客户剧本/资料时优先）

用户提供客户剧本、人物履历资料、需求文档或聊天反馈，并要求“先审需求 / 帮我问客户 / 减少返工”时，先读取 [core/references/client-script-intake.md](core/references/client-script-intake.md)。输出**来稿诊断 → 可直接转发客户的一轮问题清单 → 回复后的需求确认单与变更表**。凡交付 PDF 且存在未决疑点或客户疑问，必须在手册 JSON 写 `client_qa` 生成 `PART 00` 页。

---

## 第一步：开工分流（选择题材包与核心规格）

若用户首条消息尚未明确以下 4 项，先用一条精炼的确认清单（优先 `ask_question`，不超过 4 问）敲定后再动笔；已明确或要求按默认推荐执行时，回显 3 行摘要后直接推进：

1. **选择题材包（`packs/`）**：
   - **`packs/biography`｜人物传记 / 致敬纪念**：高管荣休、员工周年致敬、创始人成长史、个人/家族传记（真实履历时间线 + 多年代真人参考 + 旁白/字幕精确对轨 + 真实照片墙收尾）。
   - **`packs/leadgen`｜通用公域热点获客**：抖音/视频号/小红书 `15s–45s` 引流获客视频（适用于推年会定制、推传记定制或任意行业客户引流；强 Hook + `9:16` 3:4 安全区 + 防限流收单卡）。
   - **`packs/gala`｜企业年会私域成交**：`15s` 老板专属逼单 Demo（B1）或 `60s / 90s / 135s` 全流程定制成交手册（B2）。
   - **通用自定义题材**：仅使用 `core/` 通用工业底座，按客户剧本结构执行。
2. **视觉画风（`S1–S5`，详见 [core/references/style-matrix.md](core/references/style-matrix.md)）**：
   - `S1` 会长毛毡皮克斯 3D 风（默认王牌，人物神似温暖零崩脸）
   - `S2` 好莱坞黑金商业实拍风
   - `S3` 东方国潮神话武侠 3D 风
   - `S4` 硬核科幻星际领航风
   - `S5` 复古摩登港风贺岁喜剧风
3. **画幅与目标片长**：
   - 画幅：公域获客默认 `9:16 竖屏`（锁纵向 `22%–78%` 安全区）；人物传记与年会大屏默认 `16:9 横屏`（宽屏可选 `21:9`）。
   - 片长：按题材与语速定量分配 `2–45s` 整数动态节点，严禁机械按 15s 平分，且总和必须严格闭合（`∑T_i == 目标片长`）。
4. **交付物规格**：
   - 默认产出版本对齐的 **A4 审校与制作手册 PDF 三件套**（`.md` + 离线 `.html` + `.pdf`，支持 `editorial-warm` 暖象牙画册风与 `luxury-noir` 黑金轻奢风；按需调用 `core/scripts/export_docx.py` 导出 `.docx`）。
   - 若选 `packs/biography`，同步产出**传记事实核查表**、**音轨与字幕精确对轨执行表**及清洗后的无标点 `.srt` 字幕。

---

## 第二步：渐进式加载规范（按选定题材包读取）

### 通用内核规范（`core/`，所有题材共享）
- **MAGI-2 动态节点（`S0–S5`）与 `9+1` 提示词**：必读 [core/references/magi2-dynamic-nodes.md](core/references/magi2-dynamic-nodes.md) 与模板 [core/templates/magi2-node-prompt.md](core/templates/magi2-node-prompt.md)
- **台词/旁白完整性关口**：必读 [core/references/speech-production.md](core/references/speech-production.md)
- **资产生产与逐图过目闸门**：必读 [core/references/scene-production.md](core/references/scene-production.md)
- **A4 PDF 三件套交付规范**：必读 [core/references/pdf-delivery-standard.md](core/references/pdf-delivery-standard.md)
- **画风矩阵**：[core/references/style-matrix.md](core/references/style-matrix.md)

### 题材包专属规范（`packs/`，按所选题材读取）
- **人物传记**：必读 [packs/biography/pack.md](packs/biography/pack.md)，使用模板 [biography-fact-sheet.md](packs/biography/templates/biography-fact-sheet.md) 与 [audio-subtitle-sync.md](packs/biography/templates/audio-subtitle-sync.md)，字幕清洗/顺延调用 `packs/biography/scripts/bio_srt_cleaner.py`
- **公域获客**：必读 [packs/leadgen/pack.md](packs/leadgen/pack.md) 与 [packs/leadgen/leadgen-hot-playbooks.md](packs/leadgen/leadgen-hot-playbooks.md)
- **企业年会**：必读 [packs/gala/pack.md](packs/gala/pack.md)、[packs/gala/sop-yangguang-standard.md](packs/gala/sop-yangguang-standard.md) 与 [packs/gala/industry-archetypes.md](packs/gala/industry-archetypes.md)

---

## 第三步：核心工程关口（全题材统一执行）

1. **台词/旁白完整性关口**：逐句录入 `speech-ledger.json`，拆镜后校验跨段拼接还原全文，不得擅自删改或用“接上句/致辞略”概括。传记类项目同步完成 `音轨与字幕精确对轨执行表`（标注画面起止事件锚点与排比 `0.5–0.8s` 停顿）。
2. **资产生产流水线与逐图过目闸门**：
   - 顺序：**角色定妆（传记锁多年代与体态，年会锁双造型）→ 空景母版 → `@场景地图`（AI 干净俯瞰底图 + `core/scripts/blocking_map.py` 精准叠标）→ 人物入景分镜图 / 历史合影 3D 还原 → 逐图审核 → 入画布**。
   - **硬闸门**：每张新增/修改的角色图或场景图，必须先单独发用户确认 `approved` 后才可嵌入新版 PDF。
3. **MAGI-2 `9+1` 动态视频节点纪律**：
   - `S0 (2–4s)` 极速闪切、`S1 (4–8s)` 定场空景（严禁挂人物参考图）、`S2 (7–14s)` 高燃快切、`S3 (12–22s)` 标准叙事、`S4 (23–34s)` 完整戏剧场（必挂 `@场景地图`）、`S5 (35–45s)` 一镜到底重头大戏（时间轴段数 `K >= max(4, ceil(T/8))`）。
   - 每节点动态挂载 `1–10` 张 `refImages`（`@图1..@图N`），未出场角色严禁挂载；无对白节点必须折叠【角色台词】为闭口声明，防模型乱动嘴。
   - 字幕、大字标题、人设卡、收单卡 100% 与视频生成解耦，走后期叠字或高清静态海报落版。

---

## 第四步：核心脚本速查

| 脚本路径 | 用途 |
|---|---|
| `core/scripts/client_qa.py` | 客户来稿疑问单与 PDF PART 00 生成 |
| `core/scripts/speech_integrity.py` | 台词/旁白账本完整性硬校验 |
| `core/scripts/blocking_map.py` | `@场景地图` 本地精准叠标（同步产审稿版与无字视频参考版） |
| `core/scripts/gala_prompt_builder.py` | 语速反推时长（`calc-duration`）与 9+1 提示词脚手架 |
| `core/scripts/validate_gala_sop.py` | 节点时长闭合、参考图上限与结构硬校验 |
| `core/scripts/export_pdf_bible.py` | 导出版本对齐的 A4 PDF 三件套（`.md` / `.html` / `.pdf`） |
| `core/scripts/export_docx.py` | 导出 `.docx` Word 手册 |
| `packs/biography/scripts/bio_srt_cleaner.py` | 传记 `.srt` 字幕一键去标点、时间轴整体偏移与专有名词大小写锁定 |
