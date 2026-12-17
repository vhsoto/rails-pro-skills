---
name: rails-gem-upgrades
description: Safely upgrade Ruby gems in a Rails app - audit outdated and vulnerable gems, triage by risk, upgrade in small PRs, read changelogs for breaking changes, handle deprecations, and set up Dependabot/Renovate grouping. Use when asked to update dependencies, fix a bundler-audit advisory, bump a major version of a gem, or clear Dependabot PRs.
---

# Gem upgrades without fear

**Task input:** whatever the user supplied with the request (gem name, 'security', or 'all'). If nothing was given, use the default described below, or ask the user.

Scope: what the user asked for (a gem name, 'security', or 'all'); default: security advisories first, then the rest by risk).

## 1. Inventory
```bash
bundle outdated --strict            # respects Gemfile constraints: what you can update now
bundle outdated --only-explicit     # only gems you list in the Gemfile
bundle exec bundler-audit check --update   # bin/bundler-audit check --update on Rails 8.1+; without bundle exec if the gem is not in the Gemfile
bundle exec bundle_report outdated   # (next_rails) age and how far behind
bundle exec bundle_report compatibility --rails-version=8.1   # the next Rails minor you plan to reach
```
Build a table: gem | current | latest | gap (patch/minor/major) | direct or transitive | advisory? | risk | notes. To see who requires a transitive gem, use `bundle exec gem dependency -R <gem>` (reverse dependencies) or grep `Gemfile.lock`.

## 2. Triage and batching
1. **Security advisories**: do first, alone, with the smallest version bump that fixes it (`bundle update gem --conservative`). Read the advisory; check if the vulnerable code path is used, and ship regardless if it is easy.
2. **Patch bumps** of many gems: batch (one PR) when changelogs show only fixes.
3. **Minor bumps**: group by ecosystem (rspec family, aws-sdk family, sidekiq + plugins), one PR per group.
4. **Major bumps**: one gem per PR, with the changelog read and the migration guide followed. Framework-coupled gems (devise, pundit, sidekiq, pg, puma, rails itself) deserve the most care.
5. **Ruby and Rails** themselves are separate projects (see rails-upgrade-dual-boot).
Never run bare `bundle update` on a production app: it changes everything at once and makes failures undiagnosable. Use `bundle update <gem> --conservative` (don't bump shared dependencies) or `bundle update --patch` for patch-only.

## 3. For each upgrade (the loop)
1. Read the changelog/release notes **between your version and the target** (GitHub releases, `CHANGELOG.md`, `bundle open gem`, or the gem's homepage via `bundle info gem`). Note: removed APIs, changed defaults, new required config, Ruby/Rails minimums, dropped adapters.
2. Search the codebase for uses of the removed/changed APIs: `grep -rn "SomeRemovedMethod" app lib config spec`.
3. `bundle update gem --conservative`, review the `Gemfile.lock` diff: unexpected bumps of other gems are a signal.
4. Run the full suite and boot the app in development (`bin/rails runner 'puts :ok'`, `bin/rails s` and click the affected flow). For gems that touch production-only paths (`puma`, `pg`, `sidekiq`, `bootsnap`, `aws-sdk`, asset tooling), also run the production boot: `RAILS_ENV=production SECRET_KEY_BASE_DUMMY=1 bin/rails runner 'puts :ok'` (`SECRET_KEY_BASE_DUMMY` needs Rails 7.1+; on older apps pass a throwaway `SECRET_KEY_BASE`) and a Docker build if applicable.
5. Fix deprecation warnings introduced (run tests with warnings visible: `RUBYOPT=-W:deprecated` and Rails' deprecation behavior in test set to `:stderr` or `:raise`).
6. Commit message: gem, versions, why, link to changelog, what you verified, any follow-up. One gem or group per commit makes `git revert` trivial.

## 4. Special cases
- **Gem is abandoned** (no release in 2+ years, open security issues): look for the maintained fork or replacement (check `rubygems.org` and GitHub activity), or inline the small piece of functionality. Document the decision.
- **Gem pins an old dependency** (conflict): `bundle update gem` will explain; find which gem holds it back from the conflict message (and `gem dependency -R`), bump the blocker first, or temporarily pin and open a ticket.
- **Git/branch-pinned gems** in the Gemfile: replace with released versions as soon as possible.
- **Native extension fails to compile**: install system libs, check Ruby version support, check the Docker base image.
- **Lockfile platform issues**: `bundle lock --add-platform x86_64-linux aarch64-linux arm64-darwin` so CI, Docker and laptops agree.
- **Ruby version bump required by a gem**: stop, plan Ruby upgrade separately.

## 5. Automate the boring part
- Dependabot (`.github/dependabot.yml`) or Renovate: weekly schedule, **groups** (`groups: { rspec: { patterns: ["rspec*"] }, aws: { patterns: ["aws-*"] } }`), a separate security-updates stream, open PR limit (5), and ignore rules with an explanation for versions you deliberately hold back.
- CI job that runs `bundler-audit` and fails on advisories.
- A monthly 30-minute "dependency hour" beats yearly dependency panics.

## Report format
Table of what was upgraded (from → to), what was deferred and why, tests run, risk notes, and follow-ups.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
