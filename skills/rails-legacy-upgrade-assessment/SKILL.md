---
name: rails-legacy-upgrade-assessment
description: Assess an old Rails app (Rails 4.2, 5.x, 6.x) before upgrading it to Rails 8 - inventory Ruby/Rails versions and EOL status, gems that block each hop, unmaintained gems, asset pipeline and JS bundler, autoloader, auth, background jobs, test suite health and coverage - and produce a hop-by-hop upgrade roadmap with risks and effort. Use when the user has a legacy Rails app and asks how to upgrade it, what it will take, or wants an upgrade plan before touching code.
---

# Legacy Rails upgrade assessment and roadmap

Goal: before changing anything, produce a written assessment and a roadmap the team can execute one small hop at a time. Do not upgrade anything in this skill; the execution is in **rails-legacy-hop-upgrade** (and **rails-upgrade-dual-boot** for the mechanics of dual boot).

## 1. Inventory (read-only commands)
```bash
git status --short                       # must be clean before any later change
cat .ruby-version .tool-versions 2>/dev/null; grep -nE "^ruby " Gemfile
bundle exec rails -v 2>&1 || grep -A1 '^    rails (' Gemfile.lock
grep -E '^BUNDLED WITH' -A1 Gemfile.lock
grep -n 'load_defaults' config/application.rb; grep -rn 'autoloader\|classic' config/application.rb config/environments
ls config/webpacker.yml config/webpack package.json .babelrc babel.config.js 2>/dev/null
grep -nE "gem ['\"](webpacker|sprockets|propshaft|importmap-rails|jsbundling-rails|shakapacker|vite_rails)" Gemfile
ls spec test 2>/dev/null; grep -nE "rspec|minitest|factory|mocha|database_cleaner" Gemfile
ls db/schema.rb db/structure.sql 2>/dev/null; grep -nE "adapter" config/database.yml | head
cat Dockerfile .ruby-version 2>/dev/null | head -5; ls .github/workflows .circleci .travis.yml 2>/dev/null
```
Record: Ruby version, Rails version (exact patch), Bundler version, database adapter, test framework, asset pipeline (Sprockets / Webpacker / importmap / jsbundling), autoloader (classic up to 5.2; Zeitwerk is the default from 6.0 with `load_defaults 6.0`, classic is still allowed in 6.x and removed in 7.0), CI system, deploy target.

## 2. Support status
- Check the current Ruby and Rails maintenance status on https://rubyonrails.org/maintenance and https://www.ruby-lang.org/en/downloads/branches/. As of December 2026 only Rails 8.1 still receives security fixes (8.0 security support ended 2026-11-07; 7.2 ended 2026-08-09), and Ruby 3.2 and older are end-of-life (3.2 EOL 2026-04-01; 3.3 is in "legacy maintenance" (security fixes and selected bug fixes) until about 2027-03-31; supported 3.3/3.4/4.0 apps should be on at least 3.3.14/3.4.13/4.0.10, which fix the 2026-11-18 Regexp/String security advisory; Ruby 4.1.0, released 2026-12-25, is the newest stable series — when recommending a target Ruby, prefer the newest series the app's Rails version and gems support, and if the app moves to 4.1 note that ruby-lang.org recommends trying ZJIT (`config.yjit = false` plus `RubyVM::ZJIT.enable` in an initializer) and keeping whichever JIT is faster). Treat "EOL" as a reason to upgrade, and confirm the dates on those pages at the time of the assessment rather than from memory.
- Run a vulnerability scan of the locked gems with `bundler-audit check --update`. If `bundler-audit` is in the Gemfile, run it as `bundle exec bundler-audit check --update` (or `bin/bundler-audit` on Rails 8.1+, which also reads `config/bundler-audit.yml`). If it is not in the Gemfile, `bundle exec` will fail: install it as a tool (`gem install bundler-audit`) and run `bundler-audit check --update` **without** `bundle exec` (if the command is "not found" after a user install, look in `$(ruby -e 'puts Gem.user_dir')/bin`). Count advisories per gem; old `rack`, `nokogiri`, `actionpack`, `puma` versions usually dominate.

## 3. Test suite baseline (the upgrade is only verifiable against it)
1. Boot check: `bundle exec rails runner 'puts Rails.version'`.
2. Run the suite the way CI runs it (read `.github/workflows/*.yml`, `.circleci/config.yml` or `.travis.yml`). Some old apps cannot run `rails test` as a whole (duplicate test class names across folders); run folders separately if CI does.
3. Record counts: tests, failures, errors, skipped, duration. Save the list of failing test names to a file so later hops compare against the **same baseline**, not against zero.
4. If the suite is red, classify each failure: (a) environment (missing service, API key, browser, asset compilation), (b) pre-existing app bug, (c) flaky. Fix environment failures when cheap; otherwise write down the known-failing list and the rule: *after each hop the failing set must be a subset of the baseline set plus nothing new*. Do not silently delete or skip tests.
5. Coverage: if SimpleCov is configured read its report; otherwise note risky areas without tests (auth, payments, uploads, jobs, mailers) and recommend characterization tests before the hop that touches them.

## 4. Gems that block hops
```bash
bundle outdated --strict 2>&1 | head -60
gem install next_rails --no-document 2>/dev/null; bundle_report compatibility --rails-version=6.0 2>&1 | head -60   # repeat per target hop
```
If `bundle_report` is unavailable, check each gem's declared Rails requirement: `gem specification <gem> -v <version> dependencies` or the gemspec on GitHub.
For every direct dependency in the Gemfile, put it in one of these buckets:
| Bucket | Meaning | Action |
|---|---|---|
| OK | supports the target Rails and Ruby | keep, update later |
| Needs bump | newer version supports the target | bump on the **current** Rails first if the new version still supports it |
| Blocks | no release supports the target | find replacement or fork, plan it as its own PR before that hop |
| Unmaintained | no release in 2+ years, archived repo, known unfixed CVEs | plan replacement even if it resolves |

Common legacy gems and typical replacements (verify maintenance status at the time of the upgrade):
| Legacy gem | Issue | Typical path |
|---|---|---|
| `paperclip` | deprecated since 2018 | Active Storage (data migration of attachments) or `kt-paperclip` fork as a bridge |
| `protected_attributes` | removed model mass-assignment API | strong parameters in controllers (needed before/at 5.x) |
| `webpacker` | retired, repo archived | `shakapacker` (drop-in-ish) or migrate to `jsbundling-rails` / importmap |
| `sass-rails`, `coffee-rails`, `uglifier` | old asset stack | `dartsass-rails`/`cssbundling-rails`, replace CoffeeScript or keep `coffee-rails` if it resolves |
| `therubyracer` | abandoned, fails to build on new Ruby | `mini_racer` |
| `rails-assets-*` (rails-assets.org) | source shut down | move packages to npm/yarn |
| `quiet_assets`, `activerecord-deprecated_finders`, `dynamic_form` | old Rails-only helpers | remove |
| `authlogic`, `devise` old majors | version constraints on Rails | upgrade the gem first on the current Rails |
| `mimemagic` | licensing history, old versions yanked | bump to a fixed version |
| `mysql2` < 0.5, `pg` < 1.x | Rails 7+ requirements | bump before the hop that needs it |
| `spring`, old `bootsnap` | break on new Ruby | bump or remove |

## 5. Build the roadmap
Hops, one minor at a time: **4.2 → 5.0 → 5.1 → 5.2 → 6.0 → 6.1 → 7.0 → 7.1 → 7.2 → 8.0 → 8.1**. Never skip a minor.
Ruby steps (minimums; confirm in the release notes): Rails 5.x needs Ruby 2.2.2+; Rails 6.x needs 2.5+; Rails 7.0/7.1 need 2.7+; Rails 7.2 needs 3.1+; Rails 8.0/8.1 need 3.2+. Upgrade Ruby as its **own** step, on the current Rails, before the hop that requires it, and re-run the baseline.

For each hop list: target Rails patch (latest of that minor), Ruby needed, gems to bump/replace before it, the breaking changes from the hop notes in rails-legacy-hop-upgrade, expected risk (low/medium/high), and a rough size (S/M/L) based on the blockers found.

## 6. Output
Write `UPGRADE-ASSESSMENT.md` in the project (or show it if the user does not want files) with:
```
# Upgrade assessment: <app> (<date>, commit <sha>)
## Current state   (Ruby, Rails, Bundler, DB, tests, assets, autoloader, CI, deploy)
## Support and security status
## Test baseline   (command, counts, known failures and cause, coverage gaps)
## Dependency table (gem / version / bucket / blocks which hop / replacement)
## Roadmap         (table: hop, Ruby, gems first, main breaking changes, risk, size)
## Recommended order of PRs
## Unknowns and questions for the owner
```
Never claim a hop is "easy" without the dependency check and the baseline result.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
