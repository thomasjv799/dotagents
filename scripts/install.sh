#!/usr/bin/env bash
# Link this repo's skills into each agent tool's personal skills folder.
#
#   ./scripts/install.sh                 # all known tools
#   ./scripts/install.sh claude codex    # only these
#   ./scripts/install.sh --uninstall     # remove links that point into this repo
#   ./scripts/install.sh --list          # show targets
#
# Links my own skills (skills/*) plus every upstream skill enabled in
# vendor/manifest.txt. One symlink per skill, named after its frontmatter `name`,
# so `git pull` updates every tool and skills kept outside this repo are untouched.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

declare -A TARGETS=(
  [claude]="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"   # Claude Code
  [codex]="${CODEX_SKILLS_DIR:-$HOME/.agents/skills}"     # OpenAI Codex CLI / IDE / app
)

mode=install
tools=()
for a in "$@"; do
  case "$a" in
    --uninstall) mode=uninstall ;;
    --list) for t in "${!TARGETS[@]}"; do printf '%-8s %s\n' "$t" "${TARGETS[$t]}"; done; exit 0 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) [[ -n "${TARGETS[$a]:-}" ]] || { echo "unknown tool '$a' (known: ${!TARGETS[*]})" >&2; exit 2; }
       tools+=("$a") ;;
  esac
done
[[ ${#tools[@]} -gt 0 ]] || tools=("${!TARGETS[@]}")

# --- collect skill dirs ------------------------------------------------------
skill_dirs=()
for d in "$REPO"/skills/*/; do skill_dirs+=("${d%/}"); done

manifest="$REPO/vendor/manifest.txt"
if [[ -f "$manifest" && $mode == install ]]; then
  if [[ -f "$REPO/.gitmodules" && ! -e "$REPO/vendor/obra__superpowers/skills" ]]; then
    echo "fetching upstream skills (git submodules)..."
    git -C "$REPO" submodule update --init --depth 1 --recommend-shallow
  fi
  while IFS= read -r line; do
    line="${line%%#*}"; line="${line//[[:space:]]/}"
    [[ -z "$line" ]] && continue
    d="$REPO/vendor/$line"
    if [[ -f "$d/SKILL.md" ]]; then skill_dirs+=("$(cd "$d" && pwd)")
    else echo "  warn: $line has no SKILL.md (submodule not fetched?)"; fi
  done < "$manifest"
fi

skill_name() {  # frontmatter name, falling back to folder name
  local n
  n=$(awk 'NR==1 && !/^---/ {exit} NR>1 && /^---/ {exit} /^name:/ {sub(/^name:[ \t]*/,""); gsub(/["\047]/,""); print; exit}' "$1/SKILL.md")
  echo "${n:-$(basename "$1")}"
}

# --- link / unlink ------------------------------------------------------------
for tool in "${tools[@]}"; do
  dest="${TARGETS[$tool]}"
  echo "== $tool → $dest"
  if [[ $mode == uninstall ]]; then
    [[ -d "$dest" ]] || continue
    n=0
    for link in "$dest"/*; do
      if [[ -L "$link" && "$(readlink "$link")" == "$REPO/"* ]]; then rm "$link"; n=$((n+1)); fi
    done
    echo "  removed $n links"
    continue
  fi
  mkdir -p "$dest"
  wanted=" "
  linked=0 skipped=0
  for dir in "${skill_dirs[@]}"; do
    name="$(skill_name "$dir")"
    target="$dest/$name"
    if [[ -e "$target" && ! -L "$target" ]]; then
      echo "  SKIP $name: a real folder already exists there"; skipped=$((skipped+1)); continue
    fi
    ln -sfn "$dir" "$target"; linked=$((linked+1)); wanted+="$name "
  done
  # prune links into this repo that are no longer wanted (removed or disabled in the manifest)
  for link in "$dest"/*; do
    if [[ -L "$link" && "$(readlink "$link")" == "$REPO/"* && "$wanted" != *" $(basename "$link") "* ]]; then
      rm "$link"; echo "  pruned $(basename "$link")"
    fi
  done
  echo "  linked $linked skills, skipped $skipped"
done

if [[ $mode == install ]]; then
  cfg="$HOME/.config/dotagents/homeserver.env"
  [[ -f "$cfg" ]] || echo "note: homeserver needs $cfg (template: skills/homeserver/homeserver.env.example)"
  echo "done. Restart the tool if new skills don't show up."
fi
