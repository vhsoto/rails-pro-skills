#!/usr/bin/env bash
# Install Rails Pro Skills for the AI coding agents you use.
#
#   bash scripts/install.sh --all                 # project-level, every supported location
#   bash scripts/install.sh --project claude codex cursor copilot gemini
#   bash scripts/install.sh --user claude codex   # user-level (home folder), every project
#   bash scripts/install.sh --agents-md           # also generate the AGENTS.md fallback in the project
#   bash scripts/install.sh --list                # show where each tool looks
#   bash scripts/install.sh --force ...           # replace skill folders that already exist (default: keep them)
#
# Copies folders; it never deletes anything outside the skill folders it installs.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/skills"
SCOPE=project
TOOLS=()
AGENTS_MD=0
FORCE=0

usage() { sed -n '2,9p' "$0"; }
[ $# -eq 0 ] && { usage; exit 1; }
while [ $# -gt 0 ]; do
  case "$1" in
    --project) SCOPE=project ;;
    --user) SCOPE=user ;;
    --all) TOOLS=(claude agents copilot gemini) ;;
    --agents-md) AGENTS_MD=1 ;;
    --force) FORCE=1 ;;
    --list)
      cat <<'EOF'
Tool                Project                          User
Claude Code         .claude/skills/                  ~/.claude/skills/
Codex               .agents/skills/                  ~/.agents/skills/
Cursor / Grok Build .agents/skills/ .cursor/skills/  ~/.agents/skills/ ~/.cursor/skills/
GitHub Copilot      .github/skills/ .agents/skills/  ~/.copilot/skills/ ~/.agents/skills/
Gemini CLI          .gemini/skills/ .agents/skills/  ~/.gemini/skills/ ~/.agents/skills/
Antigravity         .agents/skills/                  ~/.gemini/config/skills/ ~/.agents/skills/
EOF
      exit 0 ;;
    -h|--help) usage; exit 0 ;;
    claude) TOOLS+=(claude) ;;
    codex|cursor|agents) TOOLS+=(agents) ;;
    copilot) TOOLS+=(copilot) ;;
    gemini) TOOLS+=(gemini) ;;
    *) echo "unknown option: $1"; usage; exit 1 ;;
  esac
  shift
done

dest_for() {
  local tool=$1
  if [ "$SCOPE" = project ]; then
    case $tool in
      claude) echo ".claude/skills" ;;
      agents) echo ".agents/skills" ;;
      copilot) echo ".github/skills" ;;
      gemini) echo ".gemini/skills" ;;
    esac
  else
    case $tool in
      claude) echo "$HOME/.claude/skills" ;;
      agents) echo "$HOME/.agents/skills" ;;
      copilot) echo "$HOME/.copilot/skills" ;;
      gemini) echo "$HOME/.gemini/skills" ;;
    esac
  fi
}

[ ${#TOOLS[@]} -eq 0 ] && TOOLS=(agents)
# unique
UNIQ=($(printf "%s\n" "${TOOLS[@]}" | sort -u))
for t in "${UNIQ[@]}"; do
  d="$(dest_for "$t")"
  mkdir -p "$d"
  n=0; kept=0
  for s in "$SRC"/*/; do
    name="$(basename "$s")"
    if [ -e "$d/$name" ] && [ "$FORCE" = 0 ]; then
      echo "  kept existing $d/$name (use --force to replace it)"
      kept=$((kept+1)); continue
    fi
    rm -rf "$d/$name"
    cp -R "$s" "$d/$name"
    n=$((n+1))
  done
  echo "installed $n skills into $d (kept $kept existing)"
done

if [ "$AGENTS_MD" = 1 ]; then
  python3 "$HERE/scripts/build_agents_md.py" --out "$(pwd)"
fi
