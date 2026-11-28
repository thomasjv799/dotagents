#!/usr/bin/env bash
# Link this repo's skills into each agent tool's personal skills folder.
#
#   ./scripts/install.sh                 # every tool detected on this machine
#   ./scripts/install.sh claude cursor   # only these (installed or not)
#   ./scripts/install.sh --all           # every known tool, detected or not
#   ./scripts/install.sh --uninstall     # remove links that point into this repo
#   ./scripts/install.sh --list          # show tools, folders and detection
#
# Links my own skills (skills/*) plus every upstream skill enabled in
# vendor/manifest.txt. One symlink per skill, named after its frontmatter `name`,
# so `git pull` updates every tool and skills kept outside this repo are untouched.
# Works with macOS's stock bash 3.2 (no associative arrays).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KNOWN="claude codex cursor"

target_dir() {  # personal skills folder per tool (override with env vars)
  case "$1" in
    claude) echo "${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}" ;;   # Claude Code
    codex)  echo "${CODEX_SKILLS_DIR:-$HOME/.agents/skills}" ;;    # OpenAI Codex CLI / IDE / app
    cursor) echo "${CURSOR_SKILLS_DIR:-$HOME/.cursor/skills}" ;;   # Cursor CLI (cursor-agent) + editor
  esac
}

detected() {  # is the tool installed here? (config folder or binary on PATH)
  case "$1" in
    claude) [[ -d "$HOME/.claude" ]] || command -v claude >/dev/null 2>&1 ;;
    codex)  [[ -d "$HOME/.codex" ]] || command -v codex >/dev/null 2>&1 ;;
    cursor) [[ -d "$HOME/.cursor" ]] || command -v cursor-agent >/dev/null 2>&1 || command -v cursor >/dev/null 2>&1 ;;
  esac
}

mode=install
tools=()
all=false
for a in "$@"; do
  case "$a" in
    --uninstall) mode=uninstall ;;
    --all) all=true ;;
    --list)
      for t in $KNOWN; do
        if detected "$t"; then d="detected"; else d="not found"; fi
        printf '%-8s %-32s %s\n' "$t" "$(target_dir "$t")" "$d"
      done
      exit 0 ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    *) case " $KNOWN " in *" $a "*) tools+=("$a") ;;
         *) echo "unknown tool '$a' (known: $KNOWN)" >&2; exit 2 ;; esac ;;
  esac
done
if [[ ${#tools[@]} -eq 0 ]]; then
  for t in $KNOWN; do
    if $all || [[ $mode == uninstall ]] || detected "$t"; then tools+=("$t"); fi
  done
fi
[[ ${#tools[@]} -gt 0 ]] || { echo "no supported tool detected; name one (e.g. install.sh claude) or use --all"; exit 1; }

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
  n=$(sed -n '2,/^---/{s/^name:[[:space:]]*//p;}' "$1/SKILL.md" | head -1 | tr -d "\"'" | sed 's/[[:space:]]*$//')
  echo "${n:-$(basename "$1")}"
}

# --- link / unlink ------------------------------------------------------------
for tool in "${tools[@]}"; do
  dest="$(target_dir "$tool")"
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

if [[ $mode == install && " ${tools[*]} " == *" cursor "* && " ${tools[*]} " == *" claude "* ]]; then
  echo "note: Cursor also reads ~/.claude/skills. If Cursor lists skills twice, run: install.sh --uninstall cursor"
fi
if [[ $mode == install ]]; then
  cfg="$HOME/.config/dotagents/homeserver.env"
  [[ -f "$cfg" ]] || echo "note: homeserver needs $cfg (template: skills/homeserver/homeserver.env.example)"
  echo "done. Restart the tool if new skills don't show up."
fi
