---
name: rails-legacy-hop-upgrade
description: Upgrade a legacy Rails app one minor version at a time from Rails 4.2 through 5.0, 5.1, 5.2, 6.0, 6.1, 7.0, 7.1, 7.2 to 8.x, with the Ruby version steps, dual boot (Gemfile.next / next_rails), deprecation tracking, and the known breaking changes of each hop (strong parameters, belongs_to required, ApplicationRecord, Zeitwerk, Webpacker, credentials, load_defaults). Use when the user wants to move a Rails 4 or 5 app forward, asks what breaks in a specific hop, or an upgrade hop fails to boot or turns tests red.
---

# Legacy Rails hop-by-hop upgrade (4.2 → 8.x)

**Task input:** the target Rails version, and optionally the hop to do now. If no target is given, assume the latest stable Rails and plan every hop.

Start with **rails-legacy-upgrade-assessment** if there is no `UPGRADE-ASSESSMENT.md` or baseline yet. The dual-boot mechanics (Gemfile branching, CI job, cut-over) are in **rails-upgrade-dual-boot**; this skill adds what is specific to old apps.

## Rules
1. **One minor per hop**: 4.2 → 5.0 → 5.1 → 5.2 → 6.0 → 6.1 → 7.0 → 7.1 → 7.2 → 8.0 → 8.1. Within a hop, go to the latest patch of the current minor first.
2. **Ruby separately**: bump Ruby on the current Rails, get the baseline back, commit, then do the Rails hop. See the Ruby table in [hops.md](hops.md).
3. **Defaults separately**: after a hop boots and the suite matches the baseline, bump `config.load_defaults` in its own change, ideally through the generated `new_framework_defaults_X_Y.rb` one flag at a time.
4. **Gems before the framework** when a gem must be bumped for the next Rails and the new gem version still supports the current Rails.
5. **Baseline comparison, not zero failures**: if the baseline was red, compare the failing-test list with the baseline list. Any *new* failure or error blocks the hop.
6. Read the official guide section for the exact hop before editing: https://guides.rubyonrails.org/upgrading_ruby_on_rails.html. The notes in [hops.md](hops.md) are a checklist, not a replacement.
7. One hop = one branch/PR (or a short series). Never leave main undeployable.

## Procedure for one hop (e.g. 5.2 → 6.0)
### A. Prepare
1. `git status` clean; current branch recorded.
2. Confirm Ruby satisfies the target (hops.md). If not, do the Ruby step first.
3. Run the baseline suite with the **current** Gemfile and save the failing list.
4. Read the hop section in [hops.md](hops.md) and the official guide section. List the gems that block the target.

### B. Dual boot (preferred when the app has CI or several developers)
```bash
# add to Gemfile: gem "next_rails"
bundle install
bundle exec next_rails --init          # creates Gemfile.next -> Gemfile and a next? helper
# branch the framework line:
#   gem "rails", next? ? "~> 6.0.6" : "5.2.8.1"
BUNDLE_GEMFILE=Gemfile.next bundle update rails   # or bundle install; resolve conflicts gem by gem
```
- `next_rails --init` on old Rails may print an example instead of editing the rails line; edit the Gemfile yourself and check with `grep rails Gemfile`.
- Old apps often pin `bundler`; install the version in `BUNDLED WITH` of each lockfile.
- Commit both lockfiles (`Gemfile.lock`, `Gemfile.next.lock`).
- If dual boot is impossible (resolver conflicts everywhere), do the hop on a branch without dual boot, but keep the same checks.

### C. Boot
```bash
BUNDLE_GEMFILE=Gemfile.next bundle exec rails runner 'puts Rails.version'
BUNDLE_GEMFILE=Gemfile.next bundle exec rails zeitwerk:check    # Rails 6+ only
```
Fix boot errors before running tests. Typical boot errors: removed configuration keys (`config.secrets`, old `cache_store` options), gems that call removed APIs (`alias_method_chain` removed in 5.1; `before_filter` and the other `*_filter` methods are deprecated in 5.0 and removed in 5.1: use `before_action`), initializers that reference framework internals.

### D. Tests
1. Run the suite with `BUNDLE_GEMFILE=Gemfile.next`, per folder if CI does.
2. Group failures by root cause (same exception + same line in app or gem code). Fix the root cause once.
3. Prefer fixes that work on both versions; otherwise guard with `next?` / `Rails.gem_version` checks, or `Rails.application.config` checks, and leave a TODO with the version where the guard can be removed.
4. Test tooling breaks too: `rails-controller-testing`, `database_cleaner`, `rspec-rails`, `capybara`, `webmock` versions may not support the new Rails. Check the test gems before blaming the app.
5. Compare against the baseline list.

### E. Deprecations
- Run the suite on the new version with deprecations visible: `bundle exec rails test` output, `--deprecation-out` in RSpec, or `config.active_support.deprecation = :stderr`. With next_rails, the gem's `next` executable runs a command with `BUNDLE_GEMFILE=Gemfile.next` (`next bundle install`, `next rspec`), and next_rails can record deprecations (see its README). `next` passes arguments to `bundle exec` unquoted, so for arguments with spaces (`rails runner 'puts Rails.version'`) use `BUNDLE_GEMFILE=Gemfile.next` explicitly.
- Fix deprecations that belong to the app; list gem-originated ones with the gem to bump.
- Deprecations on the current hop are the breakage of the next hop.

### F. Defaults and cut-over
1. Keep the old `load_defaults` during C–E.
2. Then enable new defaults one by one (generated `config/initializers/new_framework_defaults_X_Y.rb` when present), running the suite each time.
3. Cut over: make the main Gemfile use the new version, remove `next?` branches, deploy to staging, exercise login, uploads, jobs, mail.
4. Update the assessment with the hop result and start the next hop.

## Unmaintained gems and replacements
Replace or bridge a blocking gem in its **own** PR before the hop that needs it (see the table in rails-legacy-upgrade-assessment). Keep behaviour the same, add characterization tests for the replaced feature (uploads, auth, JS build) before swapping.

## Environment problems typical of old apps (not upgrade bugs)
- Native gems failing to compile on modern GCC: use an older compiler (`CC=gcc-12`) or relax warnings with `bundle config build.<gem> --with-cflags=...`.
- Old Node/Webpack: `NODE_OPTIONS=--openssl-legacy-provider` on Node 17+; `git://` GitHub dependencies need `git config url.https://github.com/.insteadOf git://github.com/`.
- Old Ruby versions need to be built (ruby-build) and may need OpenSSL 1.1.
- Old lockfiles pin old Bundler; install that exact Bundler.

## Report after each hop
```
Hop: <from> → <to>   Ruby: <version>   Branch: <name>
Boot: ok/fail (command + output excerpt)
Suite current vs next: <counts> ; new failures: <list or none>
Blockers fixed: table (blocker / root cause / fix / works on both versions)
Deprecations remaining: <count + top items>
Defaults: load_defaults still <x.y> / bumped
Not verified: ...
```
Never write "upgrade done" without the suite result on the new version.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
