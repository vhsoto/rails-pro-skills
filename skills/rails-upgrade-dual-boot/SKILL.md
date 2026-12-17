---
name: rails-upgrade-dual-boot
description: Plan and execute a Rails major or minor upgrade (for example 7.1 to 7.2 to 8.0) using dual boot with Gemfile.next, one minor version at a time. Use when the user wants to upgrade Rails or Ruby, asks what will break when moving to a newer Rails, or sees deprecation warnings.
---

# Rails upgrade with dual boot

**Task input:** whatever the user supplied with the request (target-rails-version). If nothing was given, use the default described below, or ask the user.

Goal: ship the upgrade in many small, boring, mergeable PRs while production keeps running on the current version. Target version: the one the user asked for; if none, ask which version, then default to the next minor after the current one.

## Ground rules
- Upgrade **one minor at a time** (7.0 → 7.1 → 7.2 → 8.0). Never skip minors, even if the Gemfile would allow it.
- Get the app to the **latest patch of the current minor** first, with a green suite and zero deprecation warnings you can fix.
- Do the Ruby upgrade as a separate step before the Rails one when the target needs a newer Ruby (Rails 8.0 needs Ruby 3.2+; confirm in the official guide).
- Every step must leave main deployable. No long-lived upgrade branch.
- Official source of truth: https://guides.rubyonrails.org/upgrading_ruby_on_rails.html and the release notes of the target version. Read the section for the exact hop before editing. Do not rely on memory for removed APIs.

## Step 0: Baseline (do not skip)
1. `ruby -v`, `bundle exec rails -v`, `git status` must be clean.
2. Run the full suite and record the result and duration. If it is red or flaky, first classify each failure: environment (missing service, API key, browser, assets) or pre-existing bug. Fix what is cheap. If failures remain, save the list of failing test names as the **baseline** and continue: after each change the failing set must contain nothing that was not already failing. Never delete or skip tests to get green. Only stop if the baseline cannot even be produced (suite does not start).
3. `bundle outdated --strict` and `bundle_report compatibility --rails-version=<target>` (needs the `next_rails` gem) to see which gems block the target.
4. Check test coverage of the risky areas: auth, payments, background jobs, file uploads, mailers. If there are no tests there, add characterization tests before upgrading.

## Step 1: Set up dual boot
See [dual-boot-setup.md](dual-boot-setup.md) for the exact Gemfile and CI snippets.
- Add `gem "next_rails"` at the top level of the Gemfile, run `bundle install`, then `bundle exec next_rails --init`. It creates `Gemfile.next` (a symlink to `Gemfile`) and adds a `next?` helper at the top of the Gemfile. It does not edit the `rails` line: branch it yourself, then check with `grep rails Gemfile`.
- In the Gemfile branch versions: `gem "rails", next? ? "~> 8.1.0" : "~> 8.0.0"` (one minor apart).
- `BUNDLE_GEMFILE=Gemfile.next bundle install` and fix resolution conflicts one gem at a time. Commit `Gemfile.next.lock`.
- Always keep both lockfiles in sync: any `bundle update` for the current set needs the same command with `BUNDLE_GEMFILE=Gemfile.next`.
- Add a CI job that runs the suite under `BUNDLE_GEMFILE=Gemfile.next`. Allow it to fail at first (`continue-on-error`), then make it required once green.

## Step 2: Make the next set boot, then green
Loop until the next-version suite equals the current-version suite:
1. `BUNDLE_GEMFILE=Gemfile.next bin/rails runner 'puts Rails.version'` must boot. Fix boot errors first (gem incompatibilities, removed config).
2. Run the suite with the next Gemfile. Group failures by root cause, not by test file. Fix the root cause once.
3. Prefer changes that work on **both** versions and merge them to main immediately (e.g. new enum syntax). When a change cannot be shared, branch with `NextRails.next?` and leave a TODO with the version to delete the branch.
4. Surface deprecations early: run the suite on the *current* version with `config.active_support.deprecation = :raise` in test (or use next_rails' deprecation tracker) and burn them down.

## Step 3: Config defaults
- Do **not** bump `config.load_defaults` at the same time as the framework version. First get the app running on the new Rails with the old load_defaults.
- Then use the generated `config/initializers/new_framework_defaults_X_Y.rb` (when the version provides one) and enable defaults one at a time, one PR each, with tests. Finally switch `load_defaults` and delete the file.
- Cache format and cookie/serializer defaults can break running sessions during a rolling deploy. Read the guide note on those before flipping them.

## Step 4: Cut over
1. Merge a PR that makes `Gemfile` target the new version and removes the `next?` branching. Keep `Gemfile.next` only if you plan the following hop.
2. Deploy to staging, exercise the critical flows by hand (login, checkout, uploads, email, background job round trip).
3. Deploy to production during a quiet window, watch the error tracker and p95 latency for an hour, keep the previous release ready to roll back (see rails-kamal-deploy for `kamal rollback`).
4. Remove dual-boot scaffolding in a final cleanup PR: `next?` conditionals, shims, the CI job, `next_rails` if unused.

## Typical breakage to look for (verify each against the guide for your hop)
- Removed or changed APIs that were deprecated in the previous minor: `Rails.application.secrets` (removed in 7.2), the enum keyword syntax (`enum status: {...}` → `enum :status, {...}`, removed in 8.0), `alias_attribute` behaviour (7.2), connection handling (`with_connection`), autoload paths, Active Job `enqueue_after_transaction_commit` values (8.1). The rails-legacy-hop-upgrade skill's `hops.md` lists them per hop.
- Gems pinned to old Rails (`activeadmin`, `devise`, `paper_trail`, `rspec-rails`, `factory_bot_rails`, `sidekiq`, `pg`). Check each changelog for the target version, bump the gem on the **current** Rails first when it supports both.
- Ruby 3.x keyword-argument and frozen-string issues, Zeitwerk constant naming, Psych/YAML `unsafe_load` changes.
- Asset pipeline changes (Sprockets vs Propshaft), JS bundling, and Dockerfile/Kamal defaults if the team adopts the new generator output (adopt later, separately).

## Output format when you report progress
- Current version → target version, hop number.
- Table: blocker / root cause / fix / PR-ready (yes/no) / works on both versions (yes/no).
- Next 3 actions, ordered. Never claim "upgrade done" without the suite result under the new Gemfile.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
