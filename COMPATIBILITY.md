# Which AI coding agents can use these skills (checked 2026-12-17)

The skills use the open **Agent Skills** format: a folder with a `SKILL.md` (YAML frontmatter with `name` and `description`, then Markdown). Only `name` and `description` are used in the frontmatter, so no tool-specific fields are required. Specification: https://agentskills.io/specification (Agent Skills is now hosted by the Agentic AI Foundation, announced 2026-12-16: https://aaif.io/blog/agent-skills-as-a-bridge-we-can-ship-while-agent-standards-mature) · list of products that support the format: https://agentskills.io/clients

| Tool | Supports SKILL.md? | Project location | User (global) location | Source |
|---|---|---|---|---|
| **Claude Code** | Yes | `.claude/skills/` | `~/.claude/skills/` | https://code.claude.com/docs/en/skills |
| **OpenAI Codex** (CLI, IDE extension, ChatGPT desktop app) | Yes ("Skills build on the open agent skills standard") | `.agents/skills/` (from the current folder up to the repo root) | `~/.agents/skills/` | https://learn.chatgpt.com/docs/build-skills |
| **Cursor** (docs now branded "Grok Build"; Cursor is listed on agentskills.io) | Yes | `.agents/skills/` and `.cursor/skills/`; also reads `.claude/skills/` and `.codex/skills/` | `~/.agents/skills/` and `~/.cursor/skills/` | https://cursor.com/docs/context/skills |
| **Grok Build** (xAI) | Yes | `.agents/skills/` and `.cursor/skills/` (walked recursively; nested project folders are scoped to that folder) | `~/.agents/skills/` and `~/.cursor/skills/` | https://grok.com/help/customization/skills |
| **GitHub Copilot** (CLI, cloud agent, code review, VS Code/JetBrains/Visual Studio agent mode) | Yes ("The Agent Skills specification is an open standard") | `.github/skills/`, `.claude/skills/` or `.agents/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` | https://docs.github.com/en/copilot/concepts/agents/about-agent-skills |
| **Gemini CLI** | Yes | `.gemini/skills/` or `.agents/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` | https://geminicli.com/docs/cli/skills/ |
| **Google Antigravity** (CLI / IDE; Gemini CLI docs say Gemini CLI was replaced by Antigravity CLI for unpaid tiers on 2026-06-18) | Yes | `.agents/skills/` | `~/.gemini/config/skills/`, `~/.agents/skills/` | https://antigravity.google/docs/skills |
| Others listed on agentskills.io | Listed as supporting the format (e.g. VS Code, OpenCode, Goose, Roo Code, Junie, Factory, Amp, Mistral Vibe, Kiro) | Not verified individually; try `.agents/skills/` | Not verified | https://agentskills.io/clients |

## Notes and caveats
- **`.agents/skills/` is the shared project folder** read by Codex, Cursor, Grok Build, Copilot, Gemini CLI and Antigravity. **Claude Code reads `.claude/skills/`**; we did not find documentation saying Claude Code reads `.agents/skills/`, so install to both.
- Folder name must equal the `name` in the frontmatter (the spec requires it; Cursor says it must match the parent folder).
- **Codex CLI 0.176.0+** shows only skill *names* (not descriptions) in its initial list by default, so the model picks skills by name, or you invoke one explicitly (`$rails-code-review` or `/skills`). Our names are descriptive, which helps. To restore descriptions: `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml`.
- Some frontmatter fields are tool-specific (`argument-hint`, `allowed-tools`, `disable-model-invocation` in Claude Code; `paths`, `icon` in Cursor). The skills **do not use them**; the `$ARGUMENTS` placeholder was removed from the text, so nothing depends on Claude Code's argument substitution.
- Agents that do **not** read SKILL.md but read `AGENTS.md` (https://agents.md/ lists Codex, Cursor, Copilot, Gemini CLI, Aider, Zed, Jules, Amp, Windsurf, VS Code and others) can use the **AGENTS.md fallback** (`scripts/build_agents_md.py`, see INSTALL.md).
- We did not test the skills inside each tool. Support above means the tool documents loading SKILL.md; behavior can differ between tools and versions.
