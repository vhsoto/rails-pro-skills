# Changelog

## v1.4.2 — 2026-12-29
- rails-legacy-upgrade-assessment: Ruby 4.1.0 (released 2026-12-25) is the newest stable series; target-Ruby advice and the ZJIT recommendation from the 4.1 release notes.

## v1.4.1 — 2026-12-17
- COMPATIBILITY.md: explicit row for Grok Build (xAI), which loads SKILL.md from `.agents/skills/` and `.cursor/skills/` (grok.com/help/customization/skills); note that Agent Skills is now hosted by the Agentic AI Foundation (2026-12-16).
- rails-legacy-upgrade-assessment: Ruby 3.3 is in "legacy maintenance" (the phase was renamed with 3.3.14); minimum patched Ruby releases after the 2026-11-18 security advisory (3.3.14, 3.4.13, 4.0.10).

## v1.4.0 — 2026-12-16
Technical review of all 19 skills against the official Rails guides and release notes (4.2 to 8.1), ruby-lang.org, rubyonrails.org/maintenance and the gems' own docs, with the commands and snippets run on Rails 8.1.4.1 and 7.2.4 apps (Ruby 3.3, PostgreSQL 17).
- rails-legacy-upgrade-assessment: support status corrected (Dec 2026: only Rails 8.1 gets security fixes; Ruby 3.2 and older are EOL); bundler-audit command fixed when the gem is not in the Gemfile; autoloader note made precise.
- rails-legacy-hop-upgrade / hops.md: 7.1 → 7.2 now lists the removal of `Rails.application.secrets`; 7.2 → 8.0 lists the removal of keyword-argument `enum` and `config.read_encrypted_secrets` (they were described as deprecations to adopt later); 8.0 → 8.1 adds the Active Job changes (`enqueue_after_transaction_commit`, built-in Sidekiq adapter deprecation); 5.0/5.1 notes on `*_filter` removal and `load_defaults`; 6.0 Zeitwerk only with `load_defaults 6.0`; 7.0 Spring and autoloading-during-initialization notes; `next` executable instead of `bin/next`.
- rails-upgrade-dual-boot: example moved to 8.0 → 8.1; removals listed with the version that removes them; caveat about `next` and arguments with spaces.
- rails-security-audit and rails-gem-upgrades: `bin/bundler-audit` and `config/bundler-audit.yml` on Rails 8.1; no `bundle exec` when bundler-audit is not in the Gemfile; open-redirect protection depends on `load_defaults`; Rails 8.1 ships `force_ssl`/`assume_ssl` commented out; Yarn 2+ audit command.
- rails-auth-authorization: `generates_token_for` needs a block to invalidate reset tokens after a password change (verified); the Rails 8 generator already adds normalization, unique index and reset tokens; the Pundit snippet no longer calls `devise_controller?` in apps without Devise.
- rails-hotwire-turbo and rails-testing-tdd: `redirect_to` is 302 by default, use `status: :see_other` after PATCH/PUT/DELETE; `:unprocessable_content` on Rack 3.1+; `data-turbo-track` is not a morph opt-out.
- rails-background-jobs: `enqueue_after_transaction_commit` is a per-job boolean on Rails 8.x (default false); Sidekiq adapter note.
- rails-ruby-llm-integration: snippets updated to RubyLLM 2.x (`parameter`, `with_tools`, `Schematist::Schema`, `response.parsed`); no `ENV.fetch` without default in the initializer.
- rails-production-debugging: `console --sandbox` holds locks and doesn't roll back side effects outside the database.
- rails-safe-migrations: backfill progress counter fixed; varchar/text widening and Postgres enum caveats; migration order labels in the NOT NULL recipe.
- rails-n-plus-one-performance: `any?` on an unloaded relation already runs `SELECT 1 ... LIMIT 1`; when `includes` switches to a JOIN.
- rails-kamal-deploy: Postgres 18 image data-path caveat.
- rails-agents-md-template: `rubocop -a` instead of `-A` in the template; tighter Gemfile.lock grep.
- Output language section added to the 7 skills that lacked it (api-design, background-jobs, hotwire-turbo, kamal-deploy, n-plus-one-performance, ruby-llm-integration, testing-tdd).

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
