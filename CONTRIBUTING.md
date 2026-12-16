# Contributing

Thanks for helping improve rails-pro-skills.

## What helps most
- Corrections for Rails-version-specific details (config names, deprecations, gem APIs), with a link to the official docs or release notes.
- Reports of a skill behaving badly in a specific agent (Claude Code, Codex, Cursor, Gemini CLI, Copilot...), including the agent version.
- Clearer trigger wording in a skill's `description`.

## Rules for skill files
- One folder per skill under `skills/`; the folder name must equal the `name:` in the `SKILL.md` frontmatter.
- Frontmatter keeps only `name` and `description`, so every tool that reads the open Agent Skills format can load it.
- The `description` says what the skill does and when to use it ("Use when ...").
- Keep `SKILL.md` concise; put long reference material in helper files next to it.
- Output templates should tell the agent to write the whole output, headings and labels included, in the user's language, keeping emoji severity markers.
- No secrets, client code or proprietary code.

## Workflow
1. Open an issue describing the problem or proposal.
2. Make the change in a branch and check the frontmatter (`head -4 skills/<name>/SKILL.md`).
3. Try installing with `bash scripts/install.sh --project --all` in a Rails app and start a new agent session.
4. Open a pull request explaining what changed and how you checked it.

By contributing you agree that your contribution is licensed under the MIT License.
