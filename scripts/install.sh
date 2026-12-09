#!/usr/bin/env bash
set -euo pipefail

# Git Bash 默认可能把 ln -s 变成复制；只接受真实软链接，权限不足时用 Node 安装器。
case "$(uname -s)" in
  MINGW*|MSYS*) export MSYS="${MSYS:-} winsymlinks:nativestrict" ;;
esac

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
target_mode=""
action="install"
dry_run=false
packs=()
requested=()

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh (--codex | --claude | --gemini | --both | --all) [--pack core|ip|extras|all] [--dry-run] [--uninstall] [skill ...]

Without --pack or skill names, installs the default core pack (14 general skills).
Use --pack ip, --pack extras, --pack core,ip, or --pack all to install optional packs.
Existing files and links from another source are never overwritten.

Examples:
  ./scripts/install.sh --codex
  ./scripts/install.sh --codex --pack all
  ./scripts/install.sh --codex --pack ip
  ./scripts/install.sh --both cs-run cs-writer
  ./scripts/install.sh --all
  ./scripts/install.sh --claude --dry-run
  ./scripts/install.sh --codex --uninstall cs-run

Optional destination overrides: CS_SKILLS_CODEX_DIR, CS_SKILLS_CLAUDE_DIR, CS_SKILLS_GEMINI_DIR.
EOF
}

while (($#)); do
  case "$1" in
    --codex|--claude|--gemini|--both|--all)
      if [[ -n "$target_mode" ]]; then
        echo "Choose exactly one target: --codex, --claude, --gemini, --both, or --all." >&2
        exit 2
      fi
      target_mode="$1"
      ;;
    --pack)
      if (($# < 2)) || [[ "$2" == --* ]]; then
        echo "--pack requires one of: core, ip, extras, all." >&2
        exit 2
      fi
      IFS=',' read -r -a split_packs <<< "$2"
      for p in "${split_packs[@]}"; do
        [[ -z "$p" ]] && continue
        case "$p" in
          core|ip|extras|all) packs+=("$p") ;;
          *) echo "Unknown pack: $p (expected: core, ip, extras, all)." >&2; exit 2 ;;
        esac
      done
      shift
      ;;
    --uninstall) action="uninstall" ;;
    --dry-run) dry_run=true ;;
    --help|-h) usage; exit 0 ;;
    --*) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) requested+=("$1") ;;
  esac
  shift
done

if [[ -z "$target_mode" ]]; then
  usage >&2
  exit 2
fi

resolve_pack_skills() {
  local registry="$repo_root/tests/fixtures/skill-registry.json"
  local pack_csv="$1"
  if command -v node >/dev/null 2>&1; then
    node -e '
      const fs = require("fs");
      const reg = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
      const want = new Set(process.argv[2].split(",").filter(Boolean));
      for (const s of reg.skills) {
        if (want.has("all") || want.has(s.pack || "core")) console.log(s.name);
      }
    ' "$registry" "$pack_csv"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c '
import json, sys
reg = json.load(open(sys.argv[1], encoding="utf-8"))
want = set(p for p in sys.argv[2].split(",") if p)
for s in reg["skills"]:
    if "all" in want or s.get("pack", "core") in want:
        print(s["name"])
' "$registry" "$pack_csv"
  else
    echo "node or python3 is required to resolve --pack from skill-registry.json." >&2
    exit 2
  fi
}

if ((${#packs[@]} == 0 && ${#requested[@]} == 0)); then
  packs=("core")
fi

if ((${#packs[@]} > 0)); then
  pack_csv="$(IFS=','; echo "${packs[*]}")"
  while IFS= read -r skill_name; do
    [[ -n "$skill_name" ]] && requested+=("$skill_name")
  done < <(resolve_pack_skills "$pack_csv")
fi

# Deduplicate while preserving order
deduped=()
for name in "${requested[@]}"; do
  seen=false
  for existing in "${deduped[@]+"${deduped[@]}"}"; do
    if [[ "$existing" == "$name" ]]; then
      seen=true
      break
    fi
  done
  [[ "$seen" == false ]] && deduped+=("$name")
done
requested=("${deduped[@]}")

for name in "${requested[@]}"; do
  if [[ ! "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ || ! -f "$repo_root/$name/SKILL.md" ]]; then
    echo "Unknown skill: $name" >&2
    exit 2
  fi
done

destinations=()
case "$target_mode" in
  --codex) destinations+=("${CS_SKILLS_CODEX_DIR:-${CODEX_HOME:-$HOME/.codex}/skills}") ;;
  --claude) destinations+=("${CS_SKILLS_CLAUDE_DIR:-$HOME/.claude/skills}") ;;
  --gemini) destinations+=("${CS_SKILLS_GEMINI_DIR:-$HOME/.gemini/config/skills}") ;;
  --both)
    destinations+=("${CS_SKILLS_CODEX_DIR:-${CODEX_HOME:-$HOME/.codex}/skills}")
    destinations+=("${CS_SKILLS_CLAUDE_DIR:-$HOME/.claude/skills}")
    ;;
  --all)
    destinations+=("${CS_SKILLS_CODEX_DIR:-${CODEX_HOME:-$HOME/.codex}/skills}")
    destinations+=("${CS_SKILLS_CLAUDE_DIR:-$HOME/.claude/skills}")
    destinations+=("${CS_SKILLS_GEMINI_DIR:-$HOME/.gemini/config/skills}")
    ;;
esac

conflicts=0
for destination in "${destinations[@]}"; do
  for name in "${requested[@]}"; do
    source="$repo_root/$name"
    link="$destination/$name"
    if [[ "$action" == install ]]; then
      if [[ -L "$link" && "$(readlink "$link")" == "$source" ]]; then
        echo "Already installed: $link"
      elif [[ -e "$link" || -L "$link" ]]; then
        echo "Conflict (kept existing): $link" >&2
        conflicts=1
      elif [[ "$dry_run" == true ]]; then
        echo "Would link: $link -> $source"
      else
        mkdir -p "$destination"
        if ! ln -s "$source" "$link"; then
          echo "Cannot create a native symlink. Use node scripts/install-skills.mjs instead." >&2
          exit 1
        fi
        echo "Linked: $link -> $source"
      fi
    elif [[ -L "$link" && "$(readlink "$link")" == "$source" ]]; then
      if [[ "$dry_run" == true ]]; then
        echo "Would remove link: $link"
      else
        rm "$link"
        echo "Removed link: $link"
      fi
    elif [[ -e "$link" || -L "$link" ]]; then
      echo "Conflict (kept existing): $link" >&2
      conflicts=1
    else
      echo "Not installed: $link"
    fi
  done
done

exit "$conflicts"
