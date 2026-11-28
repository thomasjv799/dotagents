#!/usr/bin/env bash
# Link this repo's skills into each agent tool's personal skills folder.
#
#   ./scripts/install.sh                 # all known tools
#   ./scripts/install.sh claude codex    # only these
#   ./scripts/install.sh --uninstall     # remove links that point into this repo
#   ./scripts/install.sh --list          # show targets
#
# Skills are symlinked one folder at a time, so `git pull` updates every tool
# and skills you keep outside this repo are left alone.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS="$REPO/skills"

# tool -> personal skills dir (override with env vars)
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
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) [[ -n "${TARGETS[$a]:-}" ]] || { echo "unknown tool '$a' (known: ${!TARGETS[*]})" >&2; exit 2; }
       tools+=("$a") ;;
  esac
done
[[ ${#tools[@]} -gt 0 ]] || tools=("${!TARGETS[@]}")

for tool in "${tools[@]}"; do
  dest="${TARGETS[$tool]}"
  echo "== $tool → $dest"
  if [[ $mode == uninstall ]]; then
    [[ -d "$dest" ]] || continue
    for link in "$dest"/*; do
      [[ -L "$link" && "$(readlink "$link")" == "$SKILLS/"* ]] && { rm "$link"; echo "  removed $(basename "$link")"; }
    done
    continue
  fi
  mkdir -p "$dest"
  for skill in "$SKILLS"/*/; do
    name="$(basename "$skill")"
    target="$dest/$name"
    if [[ -L "$target" ]]; then
      ln -sfn "${skill%/}" "$target"; echo "  updated $name"
    elif [[ -e "$target" ]]; then
      echo "  SKIP $name: a real folder already exists there (move it into this repo or delete it)"
    else
      ln -s "${skill%/}" "$target"; echo "  linked  $name"
    fi
  done
done

if [[ $mode == install && -f "$SKILLS/homeserver/SKILL.md" ]]; then
  cfg="$HOME/.config/dotagents/homeserver.env"
  [[ -f "$cfg" ]] || echo "note: homeserver needs $cfg (template: skills/homeserver/homeserver.env.example)"
fi
echo "done. Restart the tool if new skills don't show up."
