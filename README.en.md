<div align="center">

# CS Skills

**Keep the method. Let your agent carry it forward.**

Reusable, script-backed agent workflows distilled from real **writing, interactive slide decks, poster/promo design, custom AIGC video production, and verified delivery** projects by Chen Shuo (KAI).<br/>
Consolidated into **9 registered skills** organized in two install packs: **8 `core` (default)** + **1 `extras`**.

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

## Real Demos

| 🎬 01 · README Optimization Walkthrough | 🚀 02 · Verified GitHub Push |
| --- | --- |
| [![README optimization demo](assets/demos/readme-optimization/poster.jpg)](assets/demos/readme-optimization/demo-v2.mp4)<br/><sub>Audit repo capabilities → rewrite with `cs-writer` → verify commands & links · [Watch MP4](assets/demos/readme-optimization/demo-v2.mp4)</sub> | [![GitHub push demo](assets/demos/cs-github-push-poster.jpg)](assets/demos/cs-github-push-demo.mp4)<br/><sub>Scoped commits, push, and remote SHA verification (merged into `$cs-ending-time`) · [Watch MP4](assets/demos/cs-github-push-demo.mp4)</sub> |

### Promo cover samples · `$cs-poster`

[![Promo cover samples 19–21](cs-poster/assets/cover-19-21.png)](cs-poster/references/cover-gallery.md)

From left to right, 19 uses a close-up, 20 a reaction to a prop, and 21 a two-person shot. All three are AI-generated examples. [Browse 21 samples, 9 lower headline layouts and usage notes](cs-poster/references/cover-gallery.md)

## Why CS Skills?

- **Lean by default, zero filler**: Only **8 high-leverage `core` workflows** install by default—backed by executable scripts, curated writing libraries, or multi-stage delivery specs. Install the Sue Xu advisor separately with `--pack extras`.
- **Safe, SHA-256 verified cross-platform installer**: Identical files are skipped, changed directories are backed up to `.cs-skills-backups/`, and no models or runtimes are downloaded automatically.
- `$cs-writer` absorbs personal IP scripts, `$cs-poster` absorbs promo image+copy packages (`cs-push`), `$cs-aigc-video` embeds Huichang Pixar 3D character sheets (`huichang-skill`) and gala workflows, and `$cs-ending-time` covers both verified GitHub pushes and deployment sign-off.

---

## Install or Update

Requires **Node.js 22+** (Windows / macOS / Linux). Default installs the **8 `core` skills** into Codex.

```bash
git clone https://github.com/ChenShuo2004/cs-skills.git
cd cs-skills
node scripts/install-skills.mjs
node scripts/install-skills.mjs --check
```

### Optional Packs & Multi-Host Sync

```bash
# Optional packs (comma-separated supported)
node scripts/install-skills.mjs --pack extras --update      # 1 persona advisor skill
node scripts/install-skills.mjs --pack all --update         # all 9 skills

# Sync all detected hosts (Codex / Claude Code / Antigravity)
node scripts/install-skills.mjs --all-hosts --update
node scripts/install-skills.mjs --all-hosts --check

# Or symlink on macOS/Linux via Bash
./scripts/install.sh --codex --pack all
```

---

## Choose a Workflow

See [skill-registry.json](tests/fixtures/skill-registry.json) for canonical metadata and [docs/skill-inventory.md](docs/skill-inventory.md) for consolidation details.

### `core` Pack (Default · 8 skills)

| Goal | Skill | Primary Output |
| --- | --- | --- |
| Route goals, chain stages, and reset loops | [$cs-run](cs-run/SKILL.md) | Matched workflow, artifacts, and verification |
| Articles, X posts, retros, rewrites, & 60–90s IP scripts | [$cs-writer](cs-writer/SKILL.md) | Fact-grounded drafts / recordable scripts + notes |
| Interactive 16:9 slide decks & manuals | [$cs-ppt](cs-ppt/SKILL.md) | QA-checked HTML, `.pptx` with notes, PDF, MP4 |
| Verified online video download & archive | [$cs-video-download](cs-video-download/SKILL.md) | Validated MP4 + source record in `~/Downloads/Videdown` |
| Posters, social carousels & style-matched promo packages | [$cs-poster](cs-poster/SKILL.md) | PNGs, design recipes, editable source & copy pack, with 10 optional cover compositions and consistent promo headline styling across flexible layouts |
| Commercial stories, personal-IP narrative shorts & high-climax screenplay whitepapers | [$cs-film-director](cs-film-director/SKILL.md) | 5-section whitepaper architecture, beat rhythm map, character hidden-card matrix & climax screenplay with inline hook annotations (zero AI prompts by default) |
| General AIGC custom video engine & Pixar 3D character sheets (biography, leadgen, gala) | [$cs-aigc-video](cs-aigc-video/SKILL.md) | Shared `core/` (with built-in Pixar 3D style module) + modular `packs/` (biography / leadgen / gala), MAGI-2 9+1 prompts, SRT sync, storyboard animatics and client/director PDFs |
| Verification, verified GitHub commit/push/PR & deployment | [$cs-ending-time](cs-ending-time/SKILL.md) | Scoped commit, remote SHA check, PR & deploy record |

Gala workflows (`cs-nh-skill`) and Pixar 3D character sheets (`huichang-skill`) now ship inside `cs-aigc-video`. See the [delivery guide](cs-aigc-video/packs/gala/delivery.md).

### `extras` Pack (`--pack extras` · 1 skill)

| Goal | Skill | Primary Output |
| --- | --- | --- |
| Dr. Sue Xu public-source startup, data-moat & career thinking advisor | [$cs-sue-xu](cs-sue-xu/SKILL.md) | Source-attributed reasoning separating personal views, fund strategy, and framework inference |

> Shared phrase-alignment contract (formerly `cs-narration-phrase-timeline`): [docs/phrase-timeline-schema.md](docs/phrase-timeline-schema.md).

---

## AIGC video · Cast continuity and cut review

[`$cs-aigc-video`](cs-aigc-video/SKILL.md) ships in the default core pack. Start with an existing script, shot plan, or video cut.

| Task | What the workflow does | Resources |
|---|---|---|
| Review character views | Compare each planned view with the actual image. Record identity, anatomy, and layout checks for each asset version. | [View review](cs-aigc-video/core/references/character-views.md) · [S1–S6 styles](cs-aigc-video/core/references/style-matrix.md) |
| Check continuity | Track wardrobe, voice, position, and props in each hand across appearances. Flag unexplained changes and speaker mismatches. | [Cast example](cs-aigc-video/core/templates/character-memory.json) · [Continuity guide](cs-aigc-video/core/references/character-memory.md) |
| Revise prompts | Check the shot plan, assets, and dialogue ledger. Save proposed changes separately from the original. | [Preflight and repair](cs-aigc-video/core/references/video-stability.md) |
| Review a cut | Use FFmpeg and ffprobe to decode footage, sample shots, and extract clips with audio. Carry issues into the next review and record each resolution. | [Review guide](cs-aigc-video/core/references/film-review.md) · [Issue template](cs-aigc-video/core/templates/film-issue.json) |

Run the *Group Photo* example from the repository root with Python 3.9+ to trace how two characters hold a trophy across shots. This runs locally without generating video.

```bash
python3 cs-aigc-video/core/scripts/character_memory.py cs-aigc-video/core/templates --memory cs-aigc-video/core/templates/character-memory.json
```

Automated checks cover files and records. Watch and listen to the footage to judge facial consistency and lip sync. With the film stage enabled in [project delivery](cs-aigc-video/core/references/project-delivery.md), unresolved issues block packaging.

## Models and Verification

The regression suite uses Node.js 22+ and Python 3.12+. Storyboard preview tests use Pillow, FFmpeg and ffprobe. Installation does not download model weights. Optional Chinese WhisperX alignment weights (~4.37 GB) are hashed in [models/registry.json](models/registry.json) and documented in [docs/model-dependencies.md](docs/model-dependencies.md).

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
- **What changed in the skill packs?** The `ip` pack has been retired. The default `cs-aigc-video` skill includes [Huichang character design](cs-aigc-video/core/styles/huichang-pixar/README.md). See the [skill inventory](docs/skill-inventory.md) and [changelog](CHANGELOG.md) for other changes.

---

[中文](README.md) · [AGENTS.md](AGENTS.md) · [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTORS.md](CONTRIBUTORS.md) · [MIT License](LICENSE)
