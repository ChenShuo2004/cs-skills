---
name: cs-talking-head-pack
description: "将真人实拍竖屏口播、创始人分享、技术对谈或直播切片原片，经声明式文本按字剪气口（能量波谷下刀）与多阶段证据闸门，制作成可验收的 9:16 Remotion 包装成片（景深人后大字、动态人脸圆窗+对焦关系图、全屏演讲叠加）及 3:4/4:3 封面。仅用于有明确主讲人口播轨的视频精剪与观点可视化包装；不用于无口播任意素材混剪、电商视频复刻或数字人生成。"
---

<!-- CS Skills · 陈硕 | https://github.com/ChenShuo2004/cs-skills -->

# CS 真人口播精剪与竖屏包装

把一条已拍好的真人口播、对谈或直播回放，做成**呼吸自然、信息增量清晰、全流程可复现且 MIT 零版权风险**的 9:16 竖屏成片（1080×1920，30fps）。全程在本地代码与 Remotion 中闭环，不依赖剪映私有草稿、受限商用字体或第三方音效包。

## 三种视觉包装母版

按口播内容与机位构图三选一，开工时封入工程 `art-direction.json`，中途切换需回退重新排分镜：

1. **`behind-keyword` · 景深人后大字**（观点输出、项目判断、连麦切片，人物居画面中下半部）
   - 保持主讲人全屏不缩窗；通过人物分割透明遮罩实测该时段**头顶 5% 分位高度**，将核心判断词排在「背景之上、人物背后」（人物头部最多遮挡字高 `18%`，且避开片头 `7.5s` 标题区）；头顶空间放置白边真图证据卡与单一贯穿母题组件。
2. **`pip-graph` · 动态人脸圆窗 + 镜头对焦关系图**（人物/公司/产品关系拆解、商业复盘、多实体对比）
   - 全屏讲述（`FULL`）靠关键句跳切微推与胸下重点词控节奏；进入关系拆解（`PIP`）时主讲人缩入右上圆窗（按 `face-track.json` 动态锁定主讲人人脸居中防抖，底层铺同画面虚化压暗背景），画面中央用世界坐标节点图演出实体关系——**讲到谁镜头推向谁并保持清晰，其余节点失焦压暗，收尾拉回全景按讲述顺序点亮关系线**。
3. **`stage-overlay` · 全屏演讲信息叠加**（线下演讲、白板/桌面实拍、带现场空间感的讲述）
   - 主讲人全程保持 `FULL` 全屏，补充证据截图、步骤链与对比卡叠加在胸口以下、字幕安全区以上（`y≈900–1380`），底部拉通渐变托底。

详细版式坐标、3 套陈硕视觉规范配色处方（`obsidian-amber` 暖黑琥珀、`paper-vermilion` 宣纸朱砂、`slate-emerald` 青灰翡翠）与开源字体栈见 [视觉母版与几何排版规范](references/visual-modes-and-layout.md)。

## 先读什么

按当前所处阶段按需读取：

- **断句稿四符号 DSL、术语纠错表、同音字通读校对与能量波谷切刀**：[`references/cut-dsl-and-audio.md`](references/cut-dsl-and-audio.md)
- **三种竖屏包装构图、遮罩头顶几何计算、圆窗人脸跟踪与配色处方**：[`references/visual-modes-and-layout.md`](references/visual-modes-and-layout.md)
- **五阶段证据闸门、4 位视觉校验码审片与音画同步验收**：[`references/qa-gate.md`](references/qa-gate.md)

与相近技能的分工：
- 还没有口播录音、需要先从真实项目写 60–90 秒口播稿：先用 `$cs-writer`（个人 IP 口播模式）。
- 只需要文本剧本、分镜表与生图提示词、不进入代码剪辑渲染：用 `$cs-chatcut-video-blueprint`。
- 16:9 横屏 KAI 角色 A/B-roll 叙事短片用 `$cs-code-story-video`；纯代码解说动画用 `$cs-code-video`；ComfyUI 数字人产品片用 `$cs-digital-human-product-video-pipeline`。
- 成片或字幕稿在发布小红书/抖音/B站/视频号前做合规风险检查：用 `$cs-guoshen`。

## 标准五阶段流水线（严禁跳步）

新工程默认建在当前工作区 `video/<项目名>/`。所有阶段证据写入工程 `gate/` 目录，通过 [`scripts/pack_gate.py`](scripts/pack_gate.py) 校验：

### 1. 建工程与色彩/响度预检（`plan`）

```bash
# 初始化 Remotion 9:16 工程、art-direction.json、glossary.tsv 与 MIT 合成微音效（macOS 支持 --clone-modules 秒级零空间克隆已有 node_modules）
python3 "<skill-root>/scripts/scaffold_pack.py" video/demo-pack --mode behind-keyword --palette obsidian-amber --title "第一行主判断|第二行补充|key insight"

# 检查原片分辨率、帧率、音轨与 HLG/PQ HDR 色彩空间；若 is_hdr=true 必须加 --to-sdr 先转 BT.709 SDR
python3 "<skill-root>/scripts/pack_gate.py" check-input /path/to/raw.mov --to-sdr video/demo-pack/_work/master_sdr.mp4
```

通读转写初稿后，在 `gate/plan.md` 写明：内容地图（保留段/剔除段）、四轨开头包（`0–1s` 首帧画面、`≤6` 字屏幕大字、`1–3s` 口播首句、`3–8s` 承接句与正文兑现秒数）、封面主字（`≤4` 字）与标题分工。

### 2. 声明式按字剪气口与同音字校对（`cut`）

按 [断句与音频规范](references/cut-dsl-and-audio.md) 运行词级对齐并编辑 `_work/script.txt`：
- `[词]`：删除该词音画与字幕（去口误、废话、提问人杂音）；
- `词{改词}`：音频不动，仅修正字幕文字（配合 `glossary.tsv` 自动替换常见 ASR 错词）；
- `词{}`：保留自然连读声音但隐藏字幕（处理快语速轻微结巴或句首语气词，防硬切跳音）；
- 行首 `~`：整句删除；每行视觉字宽 `≤11`，行首禁放「的了着地得」。

```bash
# 从词级时间戳生成可编辑断句稿（自动套用 glossary.tsv）
python3 "<skill-root>/scripts/breath_cut.py" init-script --tokens video/demo-pack/_work/raw_tokens.json --glossary video/demo-pack/glossary.tsv --out video/demo-pack/_work/script.txt

# 编辑 script.txt 后，按 100Hz 高通 10ms 能量包络波谷下刀，生成 EDL、-13 LUFS 音频、subtitles.json 及 CS Schema v2 phrase-timeline.json
python3 "<skill-root>/scripts/breath_cut.py" cut --media video/demo-pack/_work/master_sdr.mp4 --tokens video/demo-pack/_work/raw_tokens.json --script video/demo-pack/_work/script.txt --project video/demo-pack
```

生成字幕后必须从头到尾通读 `subtitles.json` 排查同音错字、人名与数字，写出 `gate/proofread.md`（含首末句核对与逐条改字登记）。需要中英双语字幕时，在每次中文改动后同步重译 `en` 字段（英文无句末标点）。

### 3. 气口预览确认门（`preview`）

在 Remotion Studio 打开 `EdlPreview` 预览切口与节奏；默认在此暂停等待用户确认（除非用户在当前会话明确授权「全自动」）。将用户确认原话写入 `gate/user_confirmed_cut.txt`（全自动写 `FULL_AUTO: <用户原话>`），跑 `pack_gate.py verify-confirm` 通过后方可进入重度包装。禁止用第三人称自写“用户已确认”。

### 4. 视觉几何计算、场景编写与双轮视觉码审片（`package`）

先写 `gate/storyboard.md`，逐段明确**时间、口播、形态（FULL/PIP/BACK）、视觉母题，以及“画面比耳朵多给了什么信息增量”**，再执行对应模式的几何计算：

```bash
# 模式 A（behind-keyword）：macOS Vision 提取透明人物层，并按遮罩实测头顶 5% 分位高度计算人后大字安全 Y 坐标（遮挡 <=18%）
python3 "<skill-root>/scripts/vision_layout.py" segment-person --video video/demo-pack/public/aroll.mp4 --out video/demo-pack/public/person_matte.webm
python3 "<skill-root>/scripts/vision_layout.py" place-behind-keywords --project video/demo-pack --spec video/demo-pack/_work/behind-keywords.json --matte video/demo-pack/public/person_matte.webm

# 模式 B（pip-graph）：macOS Vision 10fps 锁定主讲人人脸轨迹（中值去跳点 + 0.6s 居中平滑），供右上圆窗动态居中取景
python3 "<skill-root>/scripts/vision_layout.py" track-face --video video/demo-pack/public/aroll.mp4 --out video/demo-pack/src/face-track.json
```

编写或更新 `src/TalkingHeadPack.tsx` 中的本片专属前景证据卡或关系图节点后，生成带 **4 位随机视觉校验码** 的全片抽帧联系表并完成至少一轮发现问题→修改源码→复审闭环：

```bash
# 对渲染样片或分段预览生成叠印 4 位视觉校验码的联系表 gate/qa_sheet.png
python3 "<skill-root>/scripts/pack_gate.py" sheet --video video/demo-pack/out/preview.mp4 --project video/demo-pack

# 实际打开 gate/qa_sheet.png 读取右上角 4 位数字填入 gate/review.md，检查版式、字号、字幕安全与 >8s 静止段理由后核验
python3 "<skill-root>/scripts/pack_gate.py" verify-review --project video/demo-pack --mode behind-keyword
```

### 5. 成片导出、FFT 音画同步自愈与双比例封面（`export`）

收到用户导出确认（写入 `gate/user_confirmed_export.txt` 并通过 `verify-confirm`）后正式渲染 `out/final.mp4`，并执行毫秒级音画偏移复核与完整解码检查：

```bash
# 多窗口 FFT 互相关检测成片相对剪后母版音轨的偏移，超 12ms 自动无损平移音轨对齐
python3 "<skill-root>/scripts/pack_gate.py" av-sync --target video/demo-pack/out/final.mp4 --reference video/demo-pack/public/cut_audio.wav --fix
```

需要配套封面时，从原分辨率母版选取有手势的关键帧，输出 `3:4`（1080×1440）与 `4:3`（1440×1080，竖拍原片采用右侧主体 + 底层虚化延展 + 左侧两行 `≤4` 字大标题）两张 PNG。

## 边界与完成验收

- 不把无口播的风景/生活碎片当成真人口播强剪；不编造未核实的金额、客户或产品数据。
- 所有字体使用本机开源/系统授权字体栈（思源宋体/黑体、霞鹜文楷、PingFang SC 等），所有音效由 `pack_gate.py synth-sfx` 本地合成或用户自带授权素材，确保产出工程 **100% 符合 MIT 可商用规范**。
- 交付清单须包含：成片路径、原时长→精剪时长、`phrase-timeline.json`/SRT、开头与标题封面文案、待用户耳听复核的连读刀口/专有名词，以及未完成的人耳终审项。需要对外发布风险预检时，将成片与字幕连续交接给 `$cs-guoshen`。
