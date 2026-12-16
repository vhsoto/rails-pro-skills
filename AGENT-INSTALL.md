# AGENT-INSTALL.md — instructions for an AI coding agent

You are an AI coding agent. The user asked you to read this pack and install/use its skills. Do it yourself; the user should not have to copy files. This file is tool-neutral. Follow the steps in order and report what you did at the end.

The pack root is the folder that contains this file, `skills/` and `scripts/`. Call it `PACK`.

## Step 0 — Safety rules
- Only copy or generate files. Do not delete, overwrite or commit anything the user did not ask for.
- If a destination skill folder already exists, show the user and ask before replacing it (or install next to it only if the user agrees).
- Do not run deploys, migrations against real databases, or anything against production.
- Do not commit unless the user asks. Ask whether the installed skills should be committed (team-shared) or gitignored (personal).

## Step 1 — Find the project and the tool you are running in
1. The target project is the Rails app the user is working in (look for a `Gemfile` containing `rails`). If you cannot tell, ask.
2. Detect the tool. Use what you know about yourself first; then confirm with evidence in the project and home folder:
   ```bash
   ls -d .claude .agents .cursor .github .gemini .codex 2>/dev/null
   ls -d ~/.claude ~/.agents ~/.cursor ~/.copilot ~/.gemini ~/.codex 2>/dev/null
   ```
   | If you are… | Evidence | Project skills folder | User skills folder |
   |---|---|---|---|
   | Claude Code | `.claude/` exists, or you are Claude Code | `.claude/skills/` | `~/.claude/skills/` |
   | OpenAI Codex | `.codex/` or `.agents/` | `.agents/skills/` | `~/.agents/skills/` |
   | Cursor | `.cursor/` | `.agents/skills/` (or `.cursor/skills/`) | `~/.agents/skills/` |
   | GitHub Copilot | copilot files, `gh` | `.github/skills/` (or `.agents/skills/`) | `~/.copilot/skills/` |
   | Gemini CLI / Antigravity | `.gemini/` | `.agents/skills/` (or `.gemini/skills/`) | `~/.agents/skills/` |
   | Unknown, but you can read SKILL.md folders | — | `.agents/skills/` **and** `.claude/skills/` | `~/.agents/skills/` and `~/.claude/skills/` |
   | Cannot load SKILL.md at all, but reads AGENTS.md | — | use the AGENTS.md fallback (Step 3B) | — |
   If still unsure, install into both `.agents/skills/` and `.claude/skills/`: duplicates are harmless, a missing folder is not. See COMPATIBILITY.md for sources.

## Step 2 — Choose scope
- **Project** (default): skills live in the repository, can be shared with the team.
- **User**: skills live in the home folder and apply to all projects. Use it only if the user says "for all my projects" / "globally".

## Step 3A — Install the skills (tools that read SKILL.md)
From the target project folder:
```bash
# project scope, all common layouts (Claude Code + .agents + Copilot + Gemini)
bash PACK/scripts/install.sh --project --all
# or only what you need:
bash PACK/scripts/install.sh --project claude      # .claude/skills
bash PACK/scripts/install.sh --project codex       # .agents/skills
bash PACK/scripts/install.sh --user claude codex   # user scope
bash PACK/scripts/install.sh --list                # show the folders each tool reads
```
(Replace `PACK` with the real path.) If bash is unavailable, copy each folder under `PACK/skills/` into the destination folder yourself, keeping the folder names.

Manual equivalent:
```bash
mkdir -p .agents/skills .claude/skills
cp -R PACK/skills/* .agents/skills/
cp -R PACK/skills/* .claude/skills/
```

## Step 3B — Fallback for agents that read AGENTS.md but not SKILL.md
From the target project folder:
```bash
python3 PACK/scripts/build_agents_md.py          # adds an index to AGENTS.md and copies skills to .rails-skills/
python3 PACK/scripts/build_agents_md.py --full   # or inline every skill into AGENTS.md (large)
```
Then, before each task, read the index in `AGENTS.md` and open the matching file in `.rails-skills/<skill>/SKILL.md`.

## Step 4 — Verify
```bash
ls .claude/skills .agents/skills 2>/dev/null
find .claude/skills .agents/skills -name SKILL.md 2>/dev/null | wc -l     # 19 per installed folder
head -4 .agents/skills/rails-security-audit/SKILL.md                     # starts with ---, has name and description
```
- Each skill folder must contain `SKILL.md`, and the folder name must equal the `name:` in its frontmatter.
- Tell the user to start a new session if the tool does not list the skills yet (see below).

### Tip: open a new session after installing
Skills installed while a session is running may not appear as invocable skills until a new session starts. In Claude Code, exit and start `claude` again in the project folder; in other tools, restart the CLI or reload the window. Until then, the agent can still read a `SKILL.md` file directly if asked.

## Step 5 — Use the skills
- Match the user's task to a skill using the `description` in each `SKILL.md` (or the AGENTS.md index). Read that `SKILL.md` fully and follow it, including any helper files it links to.
- Follow the project's own conventions when they conflict with a skill, and say so.
- Report what you verified (commands run, results) and what you could not verify.

## Step 6 — Report back to the user
Say: which tool you detected, where you installed (paths), how many skills, whether the AGENTS.md fallback was used, anything skipped and why, and whether the files are uncommitted.

## Uninstall
Delete only the `rails-*` folders that came from this pack inside the skills folders, and remove the marked block (`<!-- rails-pro-skills:start -->` … `<!-- rails-pro-skills:end -->`) from `AGENTS.md` if the fallback was used.
