<div align="center">

# CS Skills

**Keep the method. Let your agent carry it forward.**

Reusable, script-backed agent workflows distilled from real **writing, interactive slide decks, compliance preflight, image/poster design, code-driven video, talking-head editing, and verified delivery** projects by Chen Shuo (KAI).<br/>
Consolidated into **20 registered skills** organized in three install packs: **14 `core` (default)** + **3 `ip`** + **3 `extras`**.

[![中文](https://img.shields.io/badge/%E4%B8%AD%E6%96%87-27272a?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/English-111111?style=for-the-badge&logo=readme&logoColor=white)](README.en.md)

[![Latest Release](https://img.shields.io/github/v/release/ChenShuo2004/cs-skills?style=for-the-badge&color=111111&labelColor=e4e4e7&label=Release)](https://github.com/ChenShuo2004/cs-skills/releases/latest)
[![GitHub Stars](https://img.shields.io/github/stars/ChenShuo2004/cs-skills?style=for-the-badge&color=18181b&labelColor=f4f4f5)](https://github.com/ChenShuo2004/cs-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-111111?style=for-the-badge&labelColor=f4f4f5&color=18181b)](LICENSE)
[![Follow @ChenshuoAI](https://img.shields.io/badge/Follow-%40ChenshuoAI-111111?style=for-the-badge&logo=x&logoColor=white)](https://x.com/ChenshuoAI)
[![Product Page](https://img.shields.io/badge/Warmth%20Visual-Product%20Page-111111?style=for-the-badge)](https://aiyouwendu.com/products/cs-skills/)

[Install & Packs](#install-or-update) · [Highlights](#why-cs-skills) · [Skill Directory](#choose-a-workflow) · [Demos](#real-demos) · [Models & Verification](#models-and-verification) · [FAQ](#faq)

</div>

<br/>

> 🌐 **Official Page & Workflow Directory**: [CS Skills — Open-Source AI Agent Skills](https://aiyouwendu.com/products/cs-skills/) · Created & open-sourced by [Warmth Visual](https://aiyouwendu.com/).

<div align="center">
  <img src="assets/chenshuo-skills-cover.png" alt="CS Skills workflow overview (14 core + 3 ip + 3 extras)" width="100%" />
  <p>
    <sub>
      🧭 <b>CS Skills Architecture</b>: <b>20 skills total</b> — default <code>core</code> (<b>14</b>) + optional <code>--pack ip</code> (<b>3</b>) + optional <code>--pack extras</code> (<b>3</b>; cover graphic pending refresh); latest tagged archive: <a href="https://github.com/ChenShuo2004/cs-skills/releases/tag/v0.7.0"><b>v0.7.0</b></a>
    </sub>
  </p>
</div>

## Real Demos

| 🎬 01 · README Optimization Walkthrough | 🚀 02 · Verified GitHub Push |
| --- | --- |
| [![README optimization demo](assets/demos/readme-optimization/poster.jpg)](assets/demos/readme-optimization/demo-v2.mp4)<br/><sub>Audit repo capabilities → rewrite with `cs-writer` → verify commands & links · [Watch MP4](assets/demos/readme-optimization/demo-v2.mp4)</sub> | [![GitHub push demo](assets/demos/cs-github-push-poster.jpg)](assets/demos/cs-github-push-demo.mp4)<br/><sub>Scoped commits, push, and remote SHA verification (merged into `$cs-ending-time`) · [Watch MP4](assets/demos/cs-github-push-demo.mp4)</sub> |

### Promo cover samples · `$cs-poster`

[![Promo cover samples 19–21](cs-poster/assets/cover-19-21.png)](cs-poster/references/cover-gallery.md)

From left to right, 19 uses a close-up, 20 a reaction to a prop, and 21 a two-person shot. All three are AI-generated examples. [Browse 21 samples, 9 lower headline layouts and usage notes](cs-poster/references/cover-gallery.md)

## Why CS Skills?

- **Lean by default, zero filler**: Only **14 high-leverage `core` workflows** install by default—backed by executable scripts, curated writing libraries, or multi-stage delivery specs. Personal brand IPs (`ip`) and heavy vertical pipelines (`extras`) stay opt-in.
- **Safe, SHA-256 verified cross-platform installer**: Identical files are skipped, changed directories are backed up to `.cs-skills-backups/`, and no models or runtimes are downloaded automatically.
- **Lossless consolidation**: `$cs-writer` absorbs personal IP scripts, `$cs-poster` absorbs promo image+copy packages, `$cs-chatcut-video-blueprint` absorbs ChatCut onboarding & two-round planning, `$cs-code-video` embeds `knowledge-film` and `pixel-explainer` under `presets/`, and `$cs-ending-time` covers both verified GitHub pushes and deployment sign-off.

---

## Install or Update

Requires **Node.js 22+** (Windows / macOS / Linux). Default installs the **14 `core` skills** into Codex.

```bash
git clone https://github.com/ChenShuo2004/cs-skills.git
cd cs-skills
node scripts/install-skills.mjs
node scripts/install-skills.mjs --check
```

### Optional Packs & Multi-Host Sync

```bash
# Optional packs (comma-separated supported)
node scripts/install-skills.mjs --pack ip --update          # 3 brand IP character skills
node scripts/install-skills.mjs --pack extras --update      # 3 specialized pipelines & persona advisor
node scripts/install-skills.mjs --pack core,ip --update     # core + ip (17 skills)
node scripts/install-skills.mjs --pack all --update         # all 20 skills

# Sync all detected hosts (Codex / Claude Code / Antigravity)
node scripts/install-skills.mjs --all-hosts --update
node scripts/install-skills.mjs --all-hosts --check

# Or symlink on macOS/Linux via Bash
./scripts/install.sh --codex --pack all
```

---

## Choose a Workflow

See [skill-registry.json](tests/fixtures/skill-registry.json) for canonical metadata and [docs/skill-inventory.md](docs/skill-inventory.md) for consolidation details.

### `core` Pack (Default · 14 skills)

| Goal | Skill | Primary Output |
| --- | --- | --- |
| Route goals, chain stages, and reset loops | [$cs-run](cs-run/SKILL.md) | Matched workflow, artifacts, and verification |
| Articles, X posts, retros, rewrites, & 60–90s IP scripts | [$cs-writer](cs-writer/SKILL.md) | Fact-grounded drafts / recordable scripts + notes |
| Interactive 16:9 slide decks & manuals | [$cs-ppt](cs-ppt/SKILL.md) | QA-checked HTML, `.pptx` with notes, PDF, MP4 |
| Pre-publish platform risk review (XHS/Douyin/Bilibili/WeChat) | [$cs-guoshen](cs-guoshen/SKILL.md) | Evidence-backed risk report & minimal edit list |
| Verified online video download & archive | [$cs-video-download](cs-video-download/SKILL.md) | Validated MP4 + source record in `~/Downloads/Videdown` |
| Codex built-in image gen & local MCP bridge for Claude | [$cs-codex-image](cs-codex-image/SKILL.md) | PNG assets, reference edits & local MCP server |
| Posters, social carousels & style-matched promo packages | [$cs-poster](cs-poster/SKILL.md) | PNGs, design recipes, editable source & copy pack, with 10 optional cover compositions and consistent promo headline styling across flexible layouts |
| General AIGC custom video engine (biography, leadgen, gala) | [$cs-aigc-video](cs-aigc-video/SKILL.md) | Shared `core/` + modular `packs/` (biography / leadgen / gala), MAGI-2 9+1 prompts, SRT sync, storyboard animatics and client/director PDFs |
| `render(t)` code animations, tutorials, Vibe explainers & presets | [$cs-code-video](cs-code-video/SKILL.md) | Style cards, frames, MP4 & `presets/` (starry / pixel) |
| Audio-driven 16:9 character A/B-roll narrative video | [$cs-code-story-video](cs-code-story-video/SKILL.md) | Remotion project, sample, final MP4 & dual covers |
| Vertical talking-head breath-cut & 9:16 Remotion packaging | [$cs-talking-head-pack](cs-talking-head-pack/SKILL.md) | Valley-cut EDL, `phrase-timeline.json`, 9:16 MP4 |
| Real webpage capture → 30–60s product promo film | [$cs-web-promo-film](cs-web-promo-film/SKILL.md) | Playwright captures, Remotion project & MP4 |
| Recoverable local Git snapshot before major edits | [$cs-checkpoint-version](cs-checkpoint-version/SKILL.md) | Local checkpoint bundle & restore verification |
| Verification, verified GitHub commit/push/PR & deployment | [$cs-ending-time](cs-ending-time/SKILL.md) | Scoped commit, remote SHA check, PR & deploy record |

Gala workflows formerly in cs-nh-skill now ship with cs-aigc-video. See the [delivery guide](cs-aigc-video/packs/gala/delivery.md).

### `ip` Pack (`--pack ip` · 3 skills)

| Goal | Skill | Primary Output |
| --- | --- | --- |
| Fixed KAI character 5:2 X article cover | [$cs-kai-cover](cs-kai-cover/SKILL.md) | Clean background & deterministic Chinese title PNG |
| Xiaohuang brand IP & 16:9 inline article illustrations | [$cs-xiaohuang-skill](cs-xiaohuang-skill/SKILL.md) | Character DNA assets, shot list & illustrations |
| Huichang Pixar 3D tactile character sheets & scenes | [$huichang-skill](huichang-skill/SKILL.md) | Silhouette-driven sheets, turnarounds & style archive |

### `extras` Pack (`--pack extras` · 3 skills)

| Goal | Skill | Primary Output |
| --- | --- | --- |
| Douyin/TikTok e-commerce video replication & 9-grid pack | [$cs-auto-videl](cs-auto-videl/SKILL.md) | Storyboards, first frames & Seedance/Veo prompts |
| Digital-human product video pipeline (plan/sample/batch) | [$cs-digital-human-product-video-pipeline](cs-digital-human-product-video-pipeline/SKILL.md) | Preflight report, sample approval & batch QA |
| Dr. Sue Xu public-source startup, data-moat & career thinking advisor | [$cs-sue-xu](cs-sue-xu/SKILL.md) | Source-attributed reasoning separating personal views, fund strategy, and framework inference |

> Shared phrase-alignment contract (formerly `cs-narration-phrase-timeline`): [docs/phrase-timeline-schema.md](docs/phrase-timeline-schema.md).

---

## AIGC video · Cast continuity and cut review

[`$cs-aigc-video`](cs-aigc-video/SKILL.md) ships in the default core pack. Start with an existing script, shot plan, or video cut.

| Task | What the workflow does | Resources |
|---|---|---|
| Check continuity | Track wardrobe, voice, position, and props in each hand across appearances. Flag unexplained changes and speaker mismatches. | [Cast example](cs-aigc-video/core/templates/character-memory.json) · [Continuity guide](cs-aigc-video/core/references/character-memory.md) |
| Revise prompts | Check the shot plan, assets, and dialogue ledger. Save proposed changes separately from the original. | [Preflight and repair](cs-aigc-video/core/references/video-stability.md) |
| Review a cut | Use FFmpeg and ffprobe to decode footage, sample shots, and extract clips with audio. Carry issues into the next review and record each resolution. | [Review guide](cs-aigc-video/core/references/film-review.md) · [Issue template](cs-aigc-video/core/templates/film-issue.json) |

Run the *Group Photo* example from the repository root with Python 3.9+ to trace how two characters hold a trophy across shots. This runs locally without generating video.

```bash
python3 cs-aigc-video/core/scripts/character_memory.py cs-aigc-video/core/templates --memory cs-aigc-video/core/templates/character-memory.json
```

Automated checks cover files and records. Watch and listen to the footage to judge facial consistency and lip sync. With the film stage enabled in [project delivery](cs-aigc-video/core/references/project-delivery.md), unresolved issues block packaging.

## Models and Verification

No model weights are ever downloaded during installation. Optional Chinese WhisperX alignment weights (~4.37 GB) are hashed in [models/registry.json](models/registry.json) and documented in [docs/model-dependencies.md](docs/model-dependencies.md).

```bash
node scripts/validate-skills.mjs
node scripts/run-regression.mjs
./scripts/test-install.sh
python3 scripts/models.py check --profile whisperx-zh
python3 scripts/package-release.py
```

---

## FAQ

- **Will `--update` overwrite local customizations silently?** No. Changed directories are moved to `.cs-skills-backups/` first and newly written files are SHA-256 verified.
- **Where did `cs-github-push`, `cs-chatcut`, `cs-push`, `cs-personal-ip-script`, `cs-knowledge-film`, `cs-pixel-explainer` go?** All six were merged losslessly into their parent `core` skills (`cs-ending-time`, `cs-chatcut-video-blueprint`, `cs-poster`, `cs-writer`, and `cs-code-video/presets/`). See [CHANGELOG.md](CHANGELOG.md).

---

[中文](README.md) · [AGENTS.md](AGENTS.md) · [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTORS.md](CONTRIBUTORS.md) · [MIT License](LICENSE)
