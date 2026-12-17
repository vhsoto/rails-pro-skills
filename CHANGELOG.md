# Changelog

## v1.3.1 — 2026-12-16
- Docs: INSTALL.md now says to run the install commands from the root of your Rails app (not from the unzipped pack) and links the release zip; README says to run the AGENTS.md fallback from the Rails app. No changes to the skills themselves.

## v1.3 — 2026-12-16
- Output language: every skill with an output or report template now tells the agent to write the whole output, headings and labels included, in the user's language, translating the template headings and keeping emoji severity markers. Fixes reviews that mixed English headings with prose in the user's language. Affected: rails-code-review, rails-security-audit, rails-legacy-upgrade-assessment, rails-legacy-hop-upgrade, rails-upgrade-dual-boot, rails-gem-upgrades, rails-auth-authorization, rails-caching-strategy, rails-refactor-fat-model, rails-safe-migrations, rails-production-debugging, and rails-agents-md-template (explanation to the user; the generated AGENTS.md keeps the repository's language).
- Docs: added the tip to start a new agent session after installing, because newly installed skills may not appear as invocable until then (seen with Claude Code).
- First public release of all 19 skills as the free repository `rails-pro-skills`.

## v1.2 — 2026-12-15
- Added rails-legacy-upgrade-assessment and rails-legacy-hop-upgrade (with hops.md); fixes to rails-upgrade-dual-boot, rails-safe-migrations, rails-security-audit, rails-n-plus-one-performance and rails-agents-md-template after testing on public Rails apps.

## v1.1 — 2026-12-15
- Install script, AGENTS.md fallback and agent install instructions.
