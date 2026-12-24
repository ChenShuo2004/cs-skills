<div align="center">

# CS Skills

**把做过的事留成方法，让 AI 接着把事情做完。**

把陈硕（KAI）在真实项目中沉淀的 **内容写作与口播、舞台级互动 PPT、过审预检、生图与海报、代码视频、真人口播精剪与安全交付** 经验，精简收拢为 **20 个高含金量技能**：默认安装 **14 个通用核心（`core`）**，按需选用 **3 个品牌 IP（`ip`）** 与 **3 个垂直管线与人物顾问（`extras`）**。<br/>
带着目标、仓库或素材来，一条命令安装到 **Codex / Claude Code / Antigravity** 或其他支持 `SKILL.md` 的 Agent，直接复用可验证的交付工作流。

[![中文](https://img.shields.io/badge/%E4%B8%AD%E6%96%87-111111?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/English-27272a?style=for-the-badge&logo=readme&logoColor=white)](README.en.md)

[![Latest Release](https://img.shields.io/github/v/release/ChenShuo2004/cs-skills?style=for-the-badge&color=111111&labelColor=e4e4e7&label=Release)](https://github.com/ChenShuo2004/cs-skills/releases/latest)
[![GitHub Stars](https://img.shields.io/github/stars/ChenShuo2004/cs-skills?style=for-the-badge&color=18181b&labelColor=f4f4f5)](https://github.com/ChenShuo2004/cs-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-111111?style=for-the-badge&labelColor=f4f4f5&color=18181b)](LICENSE)
[![关注作者 X](https://img.shields.io/badge/%E5%85%B3%E6%B3%A8%E4%BD%9C%E8%80%85-%40ChenshuoAI-111111?style=for-the-badge&logo=x&logoColor=white)](https://x.com/ChenshuoAI)
[![产品介绍页](https://img.shields.io/badge/%E6%9C%89%E6%B8%A9%E5%BA%A6AI-%E4%BA%A7%E5%93%81%E9%A1%B5-111111?style=for-the-badge)](https://aiyouwendu.com/zh/products/cs-skills/)

[安装与分组](#安装与分组) · [核心亮点](#核心亮点) · [按目标选技能](#按目标选技能) · [直接复制使用](#直接复制使用) · [真实演示](#真实演示) · [模型与依赖](#模型与依赖) · [常见问题](#常见问题)

</div>

<br/>

> 🌐 **官网与技能目录**：[CS Skills — 开源 AI Agent 交付工作流](https://aiyouwendu.com/zh/products/cs-skills/) · 由 [有温度AI](https://aiyouwendu.com/zh/) 开源维护。

<div align="center">
  <img src="assets/chenshuo-skills-cover.png" alt="CS Skills 精简全景架构（14 core + 3 ip + 3 extras）" width="100%" />
  <p>
    <sub>
      🧭 <b>CS Skills 精简全景</b>：当前共 <b>20 个注册技能</b>（默认 <code>core</code> <b>14</b> + <code>--pack ip</code> <b>3</b> + <code>--pack extras</code> <b>3</b>，封面图待重绘更新）；最新历史 Release 包为 <a href="https://github.com/ChenShuo2004/cs-skills/releases/tag/v0.7.0"><b>v0.7.0</b></a>
    </sub>
  </p>
</div>

### 真实过程演示（点击封面看 1080p 演示成片）

| 🎬 01 · README 专项优化讲解 | 🚀 02 · GitHub 精确提交与远端核验 |
| --- | --- |
| [![README 优化讲解](assets/demos/readme-optimization/poster.jpg)](assets/demos/readme-optimization/demo-v2.mp4)<br/><sub>检查仓库实际能力 → `cs-writer` 改写 → 命令与链接核对 · [观看 MP4](assets/demos/readme-optimization/demo-v2.mp4) · [口播与复现](assets/demos/readme-optimization/VO.md)</sub> | [![GitHub 推送讲解](assets/demos/cs-github-push-poster.jpg)](assets/demos/cs-github-push-demo.mp4)<br/><sub>精确提交、推送并校验远端 SHA（原 `$cs-github-push` 规则现已并入 `$cs-ending-time`） · [观看 MP4](assets/demos/cs-github-push-demo.mp4) · [口播与分镜](assets/demos/cs-github-push-script.md)</sub> |

## 核心亮点

- **克制精简，只留硬核护城河**：默认只装 **14 个通用核心（`core`）**，每个都带可执行脚本、专属语料或完整交付模板；个人角色资产与重度垂直管线通过 `--pack ip` / `--pack extras` 按需加载，不污染日常上下文。
- **跨平台可校验安装，安全备份不覆盖定制**：Node 安装器通用 Windows / macOS / Linux，内容一致自动跳过，有变化先备份到 `.cs-skills-backups/` 再核对 SHA-256，绝不自动下载大模型或运行库。
- **零能力丢失的合并设计**：`$cs-writer` 已内置个人 IP 口播模式，`$cs-poster` 已内置宣传图文包模式，`$cs-chatcut-video-blueprint` 已合并 ChatCut 策划与零到一指南，`$cs-code-video` 内置暗夜星空与像素解说两套 `presets/`，`$cs-ending-time` 统一覆盖 GitHub 推送核验与部署收尾。

---

## 安装与分组

### 第一次安装（默认仅装 14 个 `core` 通用核心 · Node.js 22+）

```powershell
git clone https://github.com/ChenShuo2004/cs-skills.git
cd cs-skills
node scripts/install-skills.mjs
node scripts/install-skills.mjs --check
```

### 按分组安装（`core` / `ip` / `extras` / `all`）与多宿主同步

```powershell
# 查看或同步可选分组（支持逗号组合）
node scripts/install-skills.mjs --pack ip --update          # 仅装 3 个品牌角色 IP
node scripts/install-skills.mjs --pack extras --update      # 仅装 3 个垂直视频管线与人物顾问
node scripts/install-skills.mjs --pack core,ip --update     # 核心 + 品牌 IP（17 个）
node scripts/install-skills.mjs --pack all --update         # 全部 20 个技能

# 只安装指定几个技能（先 --dry-run 预览）
node scripts/install-skills.mjs --dry-run cs-run cs-ppt cs-writer cs-poster
node scripts/install-skills.mjs --update cs-run cs-ppt cs-writer cs-poster

# 一次同步本机已装的 Codex、Claude Code 与 Antigravity/Gemini 技能目录
node scripts/install-skills.mjs --all-hosts --update
node scripts/install-skills.mjs --all-hosts --check

# 或单独指定任意支持 SKILL.md 的宿主目录
node scripts/install-skills.mjs --target "$HOME/.claude/skills" --update
```

> [!TIP]
> - 已有 Bash 环境也可使用 `./scripts/install.sh --codex`（默认 `core`）、`--pack ip` / `--pack all`、`--both` 或 `--all` 创建软链接随 `git pull` 更新。
> - **安装完成后请打开新会话检查技能列表**：Codex 总入口显示名为 `cs-skills`，调用名为 `$cs-run`；只装 `cs-run` 不会自动安装下游技能。

---

## 按目标选技能

知道要什么就直接调用对应技能；跨领域或还不清楚入口时用 `$cs-run`。名称、分组与数量以 [注册表](tests/fixtures/skill-registry.json) 为准，详细边界与历史合并清单见 [技能清单](docs/skill-inventory.md)。

### 核心包 `core`（默认安装 · 14 个）

| 你想完成什么 | 使用哪个 Skill | 交付什么 |
| --- | --- | --- |
| 从目标选择路径、串联多个阶段（含执行复位） | [$cs-run](cs-run/SKILL.md) | 匹配的工作流、产物与验证结果 |
| 写文章、复盘、X 帖子、改稿，或 60–90 秒个人 IP 口播 | [$cs-writer](cs-writer/SKILL.md) | 保留真实事实与判断的成稿 / 可录口播稿与演绎标注 |
| 制作路演互动 PPT、档案手册与带备注 `.pptx`/`.pdf`/`.mp4` | [$cs-ppt](cs-ppt/SKILL.md) | 视口质检通过的 16:9 互动页、离线单文件、带讲稿 `.pptx` 与 PDF |
| 预检稿件/成片发布风险、分析卡审与修改后复查 | [$cs-guoshen](cs-guoshen/SKILL.md) | 分平台依据、真实定位与最小修改清单 |
| 下载视频链接并统一归档 | [$cs-video-download](cs-video-download/SKILL.md) | 已验证 MP4 与来源记录，默认 ~/Downloads/Videdown |
| 使用 Codex 内置生图，或接入 Claude 本地 MCP | [$cs-codex-image](cs-codex-image/SKILL.md) | 真实 PNG、参考图编辑与可检查的本地 MCP |
| 设计海报、社媒组图、封面，或风格化宣传图文包 | [$cs-poster](cs-poster/SKILL.md) | 实际 PNG、设计配方、源文件及可选标题/正文/标签文案包，含 10 种可选封面构图，宣传封面统一字形、自由排版 |
| 做通用 AIGC 定制视频（人物传记、公域获客、企业年会等） | [$cs-aigc-video](cs-aigc-video/SKILL.md) | 通用内核 `core` + `packs/`（biography / leadgen / gala）、MAGI-2 9+1 提示词、传记对轨、逐镜预演与分版 PDF |
| 制作代码动画、KAI 教程、Vibe 科普，及暗夜/像素预设 | [$cs-code-video](cs-code-video/SKILL.md) | 风格卡、分镜、样片、可重渲视频与 `presets/` 预设 |
| 用最终口播做角色 A/B-roll 叙事片 | [$cs-code-story-video](cs-code-story-video/SKILL.md) | Remotion 工程、样片、全片与双比例封面 |
| 真人竖屏口播按字剪气口与人后大字/圆窗关系图包装 | [$cs-talking-head-pack](cs-talking-head-pack/SKILL.md) | 波谷精剪 EDL、`phrase-timeline.json`、9:16 Remotion 成片与封面 |
| 把真实网页拍成产品演示宣传片 | [$cs-web-promo-film](cs-web-promo-film/SKILL.md) | 页面采集、Remotion 工程与 MP4 |
| 大改前保存可恢复本地版本回退点 | [$cs-checkpoint-version](cs-checkpoint-version/SKILL.md) | 本地 checkpoint 与恢复核对 |
| 验证、GitHub 精确提交/推送/PR 与应用部署收尾 | [$cs-ending-time](cs-ending-time/SKILL.md) | 精确提交、远端 SHA、PR 与已授权的实际部署核验 |

原 cs-nh-skill 已并入默认安装的 cs-aigc-video。年会获客用 leadgen，预告与定制手册用 gala。见[年会交付指南](cs-aigc-video/packs/gala/delivery.md)。

### 可选包 `ip`（`--pack ip` · 3 个 · 个人品牌角色与固定画风）

| 你想完成什么 | 使用哪个 Skill | 交付什么 |
| --- | --- | --- |
| 做 KAI 固定角色的文章封面 | [$cs-kai-cover](cs-kai-cover/SKILL.md) | 标题清晰的 5:2 PNG 与无字背景 |
| 延展小黄 IP、给中文文章配图 | [$cs-xiaohuang-skill](cs-xiaohuang-skill/SKILL.md) | 角色资产、配图规划与正文插画 |
| 设计有记忆点的会长皮克斯 3D 角色、三视图与场景 | [$huichang-skill](huichang-skill/SKILL.md) | 主剪影设定图、三视图与统一风格图片 |

### 可选包 `extras`（`--pack extras` · 3 个 · 重度垂直管线与人物顾问）

| 你想完成什么 | 使用哪个 Skill | 交付什么 |
| --- | --- | --- |
| 做电商视频对标、九宫格和生成包 | [$cs-auto-videl](cs-auto-videl/SKILL.md) | 分镜图、首帧与平台生成提示词 |
| 做数字人产品介绍视频 | [$cs-digital-human-product-video-pipeline](cs-digital-human-product-video-pipeline/SKILL.md) | 环境预检、可审批样片与成片 QA |
| 用徐霄羽（硅谷徐博士）公开材料视角讨论创业、数据壁垒、融资与职业选择 | [$cs-sue-xu](cs-sue-xu/SKILL.md) | 区分本人观点、机构策略与框架推断的判断结论、证据归因及下一步行动 |

> **共享时间表规范**：原 `cs-narration-phrase-timeline` 已降级为仓库共享契约 [docs/phrase-timeline-schema.md](docs/phrase-timeline-schema.md)。完整合并与精简记录见 [CHANGELOG.md](CHANGELOG.md)。

---

## AIGC 视频 · 跨镜连续性与成片复审

[`$cs-aigc-video`](cs-aigc-video/SKILL.md) 随核心包安装。已有剧本、分镜或成片时，可以直接从对应阶段开始。

| 当前任务 | 工作方式 | 参考资料 |
|---|---|---|
| 生成前核对角色 | 按出镜顺序继承服装、声线、站位和左右手持物，标出未交代的变化与台词归属冲突。 | [角色档案示例](cs-aigc-video/core/templates/character-memory.json) · [跨镜记忆](cs-aigc-video/core/references/character-memory.md) |
| 修订视频提示词 | 对照分镜、资产和台词账本检查风险，另存修复候选，保留原稿。 | [预检与修复](cs-aigc-video/core/references/video-stability.md) |
| 审片与返修 | 使用 FFmpeg 和 ffprobe 解码、逐镜取帧并截取带声回放。新版可继承问题单，逐项记录复核结果。 | [审片操作](cs-aigc-video/core/references/film-review.md) · [返修单](cs-aigc-video/core/templates/film-issue.json) |

从仓库根目录运行《合影》示例，查看两位角色在交接奖杯时的状态变化。需要 Python 3.9+，无需生成视频。

```bash
python3 cs-aigc-video/core/scripts/character_memory.py cs-aigc-video/core/templates --memory cs-aigc-video/core/templates/character-memory.json
```

自动检查只核对记录和文件。人物是否变脸、口型与原声是否同步，仍需回看原片。启用[项目交付检查](cs-aigc-video/core/references/project-delivery.md)的 film 阶段后，未复核的问题会阻止打包。

## 直接复制使用

**做路演与汇报 PPT（含提词器与 `.pptx` / `.pdf` 双栖交付）：**

```text
$cs-ppt 把这份业务材料做成一套 16:9 互动路演 PPT：一页一个核心判断，内置演讲提词器与缩略图总览，跑过 1920x1080 溢出质检后，同时导出单文件外发 HTML、带演讲者备注的 .pptx 和高清 PDF。
```

**写个人 IP 口播并附逐镜分镜与图片提示词：**

```text
$cs-run 用这段真实经历先用 $cs-writer 写一条 60–90 秒个人 IP 口播（含四轨开头包），再交给 $cs-aigc-video（packs/leadgen）补齐 MAGI-2 分镜与逐图提示词。台词与演绎标注分开，先交文本包。
```

**按参考风格做宣传组图 + 可复制文案包：**

```text
$cs-poster 参考这张风格图，为我们的产品做 4 张 3:4 宣传组图，并配套可直接复制的推荐标题、正文和标签，先保存到本地，不要发布。
```

**真人竖屏口播精剪包装 + 发布前过审预检：**

```text
$cs-run 用 $cs-talking-head-pack 对这条竖屏口播原片按字波谷剪气口并做 9:16 Remotion 包装，完成后用 $cs-guoshen 检查小红书和抖音的发布风险。
```

**安全快照 → 修改 → GitHub 精确推送：**

```text
$cs-run 先用 $cs-checkpoint-version 保存回退点，完成本次修改并验证后，用 $cs-ending-time 精确提交、推送并核验远端 SHA。
```

---

## 真实演示

- [README 优化讲解 MP4](assets/demos/readme-optimization/demo-v2.mp4) · [口播与复现说明](assets/demos/readme-optimization/VO.md)
- [GitHub 推送录屏 MP4](assets/demos/cs-github-push-demo.mp4) · [口播与分镜](assets/demos/cs-github-push-script.md)
- [小黄 IP 与正文配图展示](cs-xiaohuang-skill/README.md)

---

### 宣传封面样板 · `$cs-poster`

[![宣传封面样板 19–21](cs-poster/assets/cover-19-21.png)](cs-poster/references/cover-gallery.md)

从左到右为 19 单人特写、20 道具反应、21 双人同框。三张均为 AI 创作示例。 [查看 21 款样板、9 款底部标题和调用示例](cs-poster/references/cover-gallery.md)

## 模型与依赖

**安装技能不会自动下载模型。** 写作、规划、代码和文本蓝图沿用宿主 Agent 的模型，没有统一绑定的聊天模型型号。

| 阶段 | 需要什么 |
| --- | --- |
| **写作、蓝图、快照与 Git/部署收尾** | 宿主 Agent 和当前任务需要的搜索、浏览器或 CLI |
| **Codex 内置生图与 Claude 接入** | 支持内置图片工具的 Codex、ChatGPT 登录；MCP 桥接需 Node 22+ / npm |
| **海报与品牌 IP 图像生成** | 已配置的宿主图像工具或设计软件 |
| **中文音频对齐（可选 WhisperX）** | 可选 Whisper large-v3 + 中文 wav2vec2，共约 4.37 GB |
| **代码视频与预设渲染** | Node / Python、浏览器 / Playwright、Remotion 或 FFmpeg；渲染本身不下载模型 |
| **数字人与 TTS（`extras`）** | 实际 ComfyUI 工作流、Fish/TTS 配置或用户原声 |

[模型注册表](models/registry.json)记录固定版本、官方大小与哈希，[依赖说明](docs/model-dependencies.md)提供缓存复用方法（Python 3.12+）：

```powershell
python3 scripts/models.py check --profile whisperx-zh

# 已选该后端且确有缺失时再运行
python3 -m pip install -r models/requirements.txt
python3 scripts/models.py download --profile whisperx-zh
```

---

## 维护与验证

每个技能以 `SKILL.md` 为入口，Codex 展示配置在 `agents/openai.yaml`。

```powershell
node scripts/validate-skills.mjs
python3 -m pip install -r cs-guoshen/requirements-dev.txt
node scripts/run-regression.mjs
./scripts/test-install.sh
node scripts/install-skills.mjs --check
python3 scripts/package-release.py
```

回归需要 Node.js 22+ 与 Python 3.12+（多版本 Python 可通过 `CS_SKILLS_PYTHON` 指定）。结构与脚本通过不等于新会话模型行为已通过，[行为验收](docs/evals/README.md)单独记录。

---

## 常见问题

<details>
<summary><b>1. 安装技能会覆盖我本地改过的旧技能吗？</b></summary>

不会静默覆盖。普通安装遇到已有同名目录会保留并报告冲突；使用 `--update` 时，有变化的旧目录会先完整备份到目标技能目录下的 `.cs-skills-backups/`，再写入新版本并校验 SHA-256。

</details>

<details>
<summary><b>2. 为什么默认只装 14 个技能？以前的技能去哪了？</b></summary>

为了避免日常对话上下文臃肿，默认只安装 14 个通用硬核 `core` 技能。个人角色（`cs-kai-cover` / `cs-xiaohuang-skill` / `huichang-skill`）通过 `--pack ip` 安装，重度垂直管线与人物顾问（`cs-auto-videl` / `cs-digital-human-product-video-pipeline` / `cs-sue-xu`）通过 `--pack extras` 安装；其余重复入口（如 `cs-github-push`、`cs-chatcut`、`cs-push`、`cs-personal-ip-script`、`cs-knowledge-film`、`cs-pixel-explainer`）均已合并进对应核心技能。

</details>

<details>
<summary><b>3. Claude Code 或 Antigravity 可以使用吗？</b></summary>

可以。运行 `node scripts/install-skills.mjs --all-hosts --update` 或 `--target "$HOME/.claude/skills"` 即可同步；配合 `--pack all` 可一次安装全部 20 个技能。

</details>

---

## 致谢与许可证

[English](README.en.md) · [协作规则](AGENTS.md) · [更新日志](CHANGELOG.md) · [贡献者](CONTRIBUTORS.md) · [MIT License](LICENSE) · [有温度AI 产品页](https://aiyouwendu.com/zh/products/cs-skills/) · [陈硕 KAI](https://everlightai.top)

<div align="center">

[![CS Skills Star 趋势](https://api.star-history.com/svg?repos=ChenShuo2004/cs-skills&type=Date)](https://star-history.com/#ChenShuo2004/cs-skills&Date)

</div>
