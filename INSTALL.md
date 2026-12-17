# Installing Rails Pro Skills for AI Coding Agents

Each skill is a folder with a `SKILL.md` file (YAML frontmatter + instructions) and, for some, helper files (templates, checklists). Agents that support the open **Agent Skills** format load a skill when your request matches it, or when you invoke it by name. See [COMPATIBILITY.md](COMPATIBILITY.md) for which tools and where each one looks.

Get the pack: clone it (`git clone https://github.com/vhsoto/rails-pro-skills /tmp/rails-pro-skills`) or download and unzip [rails-pro-skills-v1.3.zip](https://github.com/vhsoto/rails-pro-skills/releases/download/v1.3/rails-pro-skills-v1.3.zip). The examples below call the folder that contains `skills/` and `scripts/` `/path/to/rails-pro-skills`; replace it with the real path (for example `/tmp/rails-pro-skills`). Then **open a terminal in the root of your Rails app** and use one of the methods below. With `--project`, the script installs into the folder you run it from, so running it inside the unzipped pack would install the skills into the pack itself.

## Fastest: the install script
```bash
bash scripts/install.sh --list                 # show the folders each tool reads
bash scripts/install.sh --project --all        # from inside your Rails app: install for every supported tool
bash scripts/install.sh --project claude codex # only the tools you use
bash scripts/install.sh --user claude codex    # user-level: available in every project on this machine
bash scripts/install.sh --project codex --agents-md   # also add the AGENTS.md fallback
```
The script copies folders. Run it from the Rails project folder when using `--project`.

## Manual install, per tool

### Claude Code
```bash
# project-level (shared with your team through git)
mkdir -p .claude/skills && cp -R /path/to/rails-pro-skills/skills/* .claude/skills/
# user-level (all your projects)
mkdir -p ~/.claude/skills && cp -R /path/to/rails-pro-skills/skills/* ~/.claude/skills/
```
Invoke with `/rails-code-review` or just describe the task.

### OpenAI Codex
```bash
mkdir -p .agents/skills && cp -R /path/to/rails-pro-skills/skills/* .agents/skills/     # project
mkdir -p ~/.agents/skills && cp -R /path/to/rails-pro-skills/skills/* ~/.agents/skills/ # user
```
Mention a skill with `$rails-security-audit` or list them with `/skills`. Codex picks up changes automatically; restart if not.

### Cursor (docs now branded Grok Build)
```bash
mkdir -p .agents/skills && cp -R /path/to/rails-pro-skills/skills/* .agents/skills/
# or: .cursor/skills/  (project)   ~/.cursor/skills/  (user)
```
Type `/` in the agent chat to find a skill, or let the agent choose.

### GitHub Copilot
```bash
mkdir -p .github/skills && cp -R /path/to/rails-pro-skills/skills/* .github/skills/     # project
mkdir -p ~/.copilot/skills && cp -R /path/to/rails-pro-skills/skills/* ~/.copilot/skills/ # personal
```
Works with Copilot CLI, cloud agent, code review and agent mode in VS Code and other IDEs (depends on version). `gh skill` can also install skills from GitHub repositories.

### Gemini CLI / Google Antigravity
```bash
mkdir -p .agents/skills && cp -R /path/to/rails-pro-skills/skills/* .agents/skills/
# Gemini CLI also reads .gemini/skills/ and ~/.gemini/skills/
```
Gemini CLI: `/skills list` shows what it found, `/skills reload` refreshes.

### Several tools in one repo
Install into `.agents/skills/` for Codex, Cursor, Copilot, Gemini CLI and Antigravity, **and** into `.claude/skills/` for Claude Code. To avoid two copies, you can symlink (`ln -s ../.agents/skills/rails-code-review .claude/skills/rails-code-review`), but plain copies are safer for teammates on Windows. Or just run `bash scripts/install.sh --project --all`.

## Fallback: agents that do not read SKILL.md (AGENTS.md)
Many agents read an `AGENTS.md` file at the repo root (https://agents.md/). Generate one:
```bash
cd /path/to/your/rails/app
python3 /path/to/rails-pro-skills/scripts/build_agents_md.py          # index in AGENTS.md + full skills in .rails-skills/
python3 /path/to/rails-pro-skills/scripts/build_agents_md.py --full   # every skill inlined in AGENTS.md (large)
```
- **Index mode (recommended):** `AGENTS.md` gets a table of the 19 skills and when to use each; the agent reads the matching file from `.rails-skills/` only when needed.
- **Full mode:** everything in one file (~100 KB). Simple, but it uses a lot of context on every request.
- If `AGENTS.md` already exists, the generated block is appended between markers; re-running replaces only that block. The previous file is saved as `AGENTS.md.bak`.
- Commit `AGENTS.md` and `.rails-skills/` if you want teammates to get them.
- You can also paste a single `SKILL.md` into any chat that can read files, or attach it.

## Check that it works
1. Start a **new** session of the agent in your Rails project. Skills installed while a session was open may not show up as invocable skills until the agent is restarted (seen with Claude Code: after `install.sh --project claude`, the 19 skills appeared once a new session was started).
2. Ask in plain language, e.g. "Review this branch for security issues" or "Plan our Rails 7.2 to 8.0 upgrade", or invoke the skill by name (`/rails-code-review`, `$rails-code-review` in Codex).
3. If nothing happens: confirm the path is exactly `<skills-folder>/<skill-name>/SKILL.md`, the folder name equals the `name` in the frontmatter, the file starts with `---` on line 1, and start a new session.

## Customize
Plain Markdown. Edit to match your stack (RSpec vs Minitest, Pundit vs CanCanCan, Sidekiq vs Solid Queue, Kamal vs your host). Keep `SKILL.md` concise and put long reference material in helper files. The `description` decides when an agent uses the skill: say what it does, then "Use when ...". If you add frontmatter fields, keep to the ones your tools document.

## Updating
Re-copy the folders from the new version (your edits are overwritten, so keep a diff), then re-run `build_agents_md.py` if you use the AGENTS.md fallback.

## Compatibility notes
- Written for Rails 7.2 and 8.x and Ruby 3.2+. Where a detail depends on the version (generators, config names, gem APIs such as RubyLLM and Kamal), the skills tell the agent to verify against your installed version and the official docs first.
- Skills do not replace review: an AI agent can be wrong, and migrations, security fixes and deploys should still be read by a human before they reach production.
