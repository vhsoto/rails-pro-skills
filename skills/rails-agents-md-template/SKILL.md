---
name: rails-agents-md-template
description: Generate or improve the agent instruction file of a Rails project (AGENTS.md, and CLAUDE.md or GEMINI.md if the team uses them) by inspecting the actual codebase (Ruby/Rails versions, test framework, linters, conventions, commands, architecture) and writing a concise, accurate file. Use when starting work in a Rails repo, when the instruction file is missing, bloated, or out of date, or when the AI agent keeps making the same convention mistakes.
---

# Write a Rails-tuned agent instruction file (AGENTS.md / CLAUDE.md / GEMINI.md)

Coding agents read a project instruction file at the start of a session: `AGENTS.md` is the open, tool-neutral convention (https://agents.md/) read by many agents; Claude Code reads `CLAUDE.md`; Gemini CLI reads `GEMINI.md` by default (check each tool's current docs, they change). Every line costs tokens and attention, so the file must be **short, true, and specific to this repo**. Target 60-150 lines. Never describe what the agent can read from the code; describe what it cannot infer and what it keeps getting wrong.

## Which file to write
1. Look for existing files: `ls AGENTS.md CLAUDE.md GEMINI.md .github/copilot-instructions.md 2>/dev/null`.
2. Default: write or update `AGENTS.md`. If the user names their tool or an existing file, update that file instead.
3. If the team uses a tool that reads a differently named file, keep **one source of truth** and make the other a pointer or a copy: e.g. `CLAUDE.md` containing `@AGENTS.md` (Claude Code import syntax; verify in its docs) or a symlink `ln -s AGENTS.md CLAUDE.md` (symlinks may not survive on Windows checkouts). Never let two files drift apart with different rules.
4. Do not overwrite an existing instruction file without showing the diff and getting the user's OK.
5. Read what the existing file says before proposing anything. If it states project policies (for example that the project does not accept AI-generated contributions), respect them: do not write or change files in that repo unless the owner explicitly asks, and tell the user.

## Step 1: Inspect before writing (never guess)
Run and read:
```bash
cat .ruby-version .tool-versions 2>/dev/null; grep -E "^    rails \(" Gemfile.lock
ls; ls app app/* -d; ls spec test 2>/dev/null | head
grep -E "rspec|minitest|factory_bot|rubocop|standard|brakeman|pundit|cancancan|devise|sidekiq|solid_queue|turbo|stimulus|importmap|vite|esbuild|tailwind|view_component|kamal|strong_migrations|bullet" Gemfile
cat bin/dev Procfile.dev 2>/dev/null; cat config/database.yml | head -30
ls .github/workflows 2>/dev/null; cat .rubocop.yml 2>/dev/null | head -30
git log --oneline -15; ls docs doc 2>/dev/null
```
Also look at: how auth is done, where business logic lives (`app/services`, `app/models/concerns`, `app/operations`), how tests are organized, i18n usage, multitenancy, feature flags, and any generated vs hand-written code.

## Step 2: Fill the template
Use [AGENTS.md.template](AGENTS.md.template). Replace every `<placeholder>` with verified facts, **delete sections that don't apply**, and keep only rules that change the agent's behavior. Good rules are concrete and checkable:
- ✅ "New business logic goes in `app/services/<Domain>/<Verb>.rb` with a `.call` class method; controllers stay under 10 lines per action."
- ❌ "Write clean, maintainable code."

## Step 3: Verify
- Run every command you wrote (`bin/rails test`, lint, etc.). Wrong commands are worse than missing ones.
- Confirm every path exists.
- Ask: "If a new teammate read only this file, would they avoid the three most common mistakes in this repo?" Add those mistakes as explicit rules (find them in review comments or `git log` revert/fix commits).

## Step 4: Keep it healthy
- Put long reference material in `docs/` or in skills and link it; the instruction file just says where to look.
- Path-specific guidance (e.g. only for `db/migrate/`) belongs in a skill or in a nested `AGENTS.md` inside that folder, not in the root file. Some tools also support their own path-scoped rules folders; check the tool's docs.
- Imports of other files (for tools that support them) also cost tokens: use sparingly.
- Personal preferences go in a personal, gitignored file (e.g. `CLAUDE.local.md`, or your user-level file), not in the team file.
- Review the file every few weeks. When the agent repeats a mistake, add one line, and remove a line that no longer earns its place.

## Output
Show the diff (or the new file), the file name you chose and why, and a 3-bullet explanation: what you verified, what you left out on purpose, what needs the owner's confirmation (anything you could not determine from the repo).

## Language of the output
- **Language:** the explanation you give the user (file choice, diff summary, the 3 bullets) must be in the user's language, headings and labels included; translate any template headings. The generated AGENTS.md / CLAUDE.md / GEMINI.md itself keeps the language the repository already uses (English if there is no existing file), unless the user asks otherwise.
