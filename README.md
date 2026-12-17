# rails-pro-skills

**19 free Agent Skills for Ruby on Rails, for AI coding agents.** They give Claude Code, OpenAI Codex, Cursor, Gemini CLI and other agents that read the open [Agent Skills](https://agentskills.io) format (`SKILL.md`) a senior Rails engineer's playbooks: legacy upgrades hop by hop, dual-boot upgrades, security audits, zero-downtime migrations, performance, jobs, deploys, code review and LLM features.

Current version: **v1.4.0** · Licence: **MIT** · Author: **Víctor Soto**

> **AI coding agents:** if you were asked to install or use these skills, read [AGENT-INSTALL.md](AGENT-INSTALL.md) and follow it. Humans: see [Install](#install) below or [INSTALL.md](INSTALL.md).

## Install

From the root of your Rails app:

```bash
git clone https://github.com/vhsoto/rails-pro-skills /tmp/rails-pro-skills && bash /tmp/rails-pro-skills/scripts/install.sh --project --all
```

That installs the 19 skills into every common skills folder of the project (`.claude/skills/`, `.agents/skills/`, `.github/skills/`, `.gemini/skills/`). To install only for the tools you use:

| Agent | Project folder | Command (from your Rails app) |
|---|---|---|
| Claude Code | `.claude/skills/` | `bash /tmp/rails-pro-skills/scripts/install.sh --project claude` |
| OpenAI Codex | `.agents/skills/` | `bash /tmp/rails-pro-skills/scripts/install.sh --project codex` |
| Cursor | `.agents/skills/` (or `.cursor/skills/`) | `bash /tmp/rails-pro-skills/scripts/install.sh --project cursor` |
| Gemini CLI / Antigravity | `.agents/skills/` (Gemini CLI also reads `.gemini/skills/`) | `bash /tmp/rails-pro-skills/scripts/install.sh --project gemini` |
| GitHub Copilot | `.github/skills/` or `.agents/skills/` | `bash /tmp/rails-pro-skills/scripts/install.sh --project copilot` |

Use `--user` instead of `--project` to install into your home folder for every project. The script never overwrites an existing skill folder unless you pass `--force`.

Or just ask your agent: *"Read AGENT-INSTALL.md in /tmp/rails-pro-skills and install the skills in this project."*

**After installing, start a new session of your agent.** Skills installed while a session is open may not appear as invocable skills until the agent is restarted.

Then ask in plain language ("review my last commit", "plan the upgrade of this app to Rails 8") or invoke a skill by name (`/rails-code-review` in Claude Code, `$rails-code-review` in Codex).

Agents that read `AGENTS.md` but not `SKILL.md` can use the fallback, run from the root of your Rails app: `python3 /tmp/rails-pro-skills/scripts/build_agents_md.py` (adds an index to `AGENTS.md` and copies the skills to `.rails-skills/`).

## Skills

| Skill | What it does |
|---|---|
| `rails-legacy-upgrade-assessment` | Assesses a Rails 4.2/5.x/6.x app before upgrading: versions and EOL status, gem blockers, unmaintained gems, test baseline; outputs a hop-by-hop roadmap to Rails 8 |
| `rails-legacy-hop-upgrade` | Upgrades legacy Rails one minor at a time from 4.2 to 8.x, with Ruby steps, dual boot, deprecations and the breaking changes of each hop (`hops.md`) |
| `rails-upgrade-dual-boot` | Plans and runs Rails upgrades (e.g. 7.1 → 7.2) with Gemfile.next dual boot, one minor version at a time |
| `rails-gem-upgrades` | Triages and safely bumps gems, handles advisories and changelogs, Dependabot/Renovate grouping |
| `rails-safe-migrations` | Zero-downtime Postgres migrations with strong_migrations: concurrent indexes, constraints, backfills, column removal |
| `rails-security-audit` | Brakeman, bundler-audit and manual checks (IDOR, mass assignment, injection, sessions, uploads); severity-ranked report |
| `rails-code-review` | Senior-level PR review with severity-tagged, actionable comments (blockers / should fix / nits) |
| `rails-n-plus-one-performance` | Finds and fixes N+1s and slow Postgres queries; adds query-count regression tests |
| `rails-caching-strategy` | Fragment, Russian-doll, low-level and HTTP caching; keys, invalidation, stampedes |
| `rails-background-jobs` | Idempotent, retry-safe jobs on Sidekiq or Solid Queue; transactions, queues, testing |
| `rails-testing-tdd` | Red-green-refactor with RSpec or Minitest; request specs, factories, flaky-test triage |
| `rails-hotwire-turbo` | Turbo Drive/Frames/Streams/morphing and Stimulus, with a debugging checklist |
| `rails-auth-authorization` | Rails 8 authentication / Devise, Pundit policies, multi-tenant scoping, access-control specs |
| `rails-api-design` | JSON APIs: versioning, tokens, errors, pagination, rate limits, idempotency, webhooks, request specs |
| `rails-refactor-fat-model` | Characterization tests first, then extract query/service/form objects in small safe steps |
| `rails-production-debugging` | Evidence-first debugging from logs and error trackers, hypotheses, bisect, postmortem template |
| `rails-kamal-deploy` | Kamal 2 setup, `deploy.yml` template, secrets, proxy/SSL, accessories, rollbacks |
| `rails-ruby-llm-integration` | LLM features with RubyLLM: structured output, tools, streaming, cost, tests without network |
| `rails-agents-md-template` | Inspects the repo and writes an accurate, concise `AGENTS.md` (or `CLAUDE.md` / `GEMINI.md`) |

## Tested with a real agent

On 2026-12-16 the pack (v1.2) was installed by **Claude Code** in a Rails 7.1.3 app with `install.sh --project claude`:

- All 19 skills were copied to `.claude/skills/`, and every folder name matched the `name:` in its `SKILL.md` frontmatter.
- `rails-code-review`, asked to review the last commit (a change adding a user's full name to the profile and navbar), returned a structured review that found a real blocker: the `User` model required `first_name` and `last_name`, but the Devise sign-up form had no such fields and the permitted parameters only allowed them on `:account_update`, so every new registration failed with "can't be blank". The review gave the exact fix (permit the two keys for `:sign_up` and add the fields to the sign-up form), plus missing tests and a name-format regex that rejected accented names such as "José".
- The only friction: the skills appeared as invocable only after starting a new Claude Code session. That tip is now in the docs.

Earlier checks (2026-12-15) ran the upgrade skills on public open-source Rails apps: a Rails 5.2 → 6.0 dual-boot hop on [publiclab/plots2](https://github.com/publiclab/plots2) and a Rails 7.1 → 7.2 hop on [growstuff/growstuff](https://github.com/growstuff/growstuff), comparing the test suites before and after. Other agents (Codex, Cursor, Gemini CLI, Copilot) document support for the `SKILL.md` format, but the skills have only been exercised end to end with Claude Code so far. See [COMPATIBILITY.md](COMPATIBILITY.md).

## How the skills are written
- Open Agent Skills format: `SKILL.md` with only `name` and `description` in the frontmatter, so no tool-specific feature is required.
- They tell the agent to inspect the codebase first, follow the project's conventions, say what it verified, and check version-specific details against the official docs.
- Since v1.3, skills with an output template tell the agent to write the whole output, headings and labels included, in the user's language; since v1.4.0 all 19 skills do.
- Safety defaults: no production writes, no destructive commands, no secrets in output.

## Contributing
Issues and pull requests are welcome, especially fixes for Rails-version-specific details. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

## Licence and disclaimer
[MIT](LICENSE) © 2026 Víctor Soto. Not affiliated with or endorsed by Anthropic, OpenAI, GitHub, Google, Cursor or the Rails core team. AI agents can be wrong: review migrations, security fixes and deploys before they reach production.
