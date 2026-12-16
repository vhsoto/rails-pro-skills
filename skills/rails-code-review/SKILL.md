---
name: rails-code-review
description: Review a Rails pull request or local diff like a senior engineer - correctness, security, authorization, database and migration safety, N+1s, tests, naming, and Rails conventions - and output prioritized, actionable comments. Use when the user asks to review a PR, a branch, a diff, or their own changes before opening a PR.
---

# Rails code review

**Task input:** whatever the user supplied with the request (PR number, branch, or empty for current branch vs main). If nothing was given, use the default described below, or ask the user.

Review target: the PR number or branch the user named; default: current branch against the default branch).

## Gather context (do this before judging)
1. Get the change: `gh pr view <n> --json title,body,files` and `gh pr diff <n>`, or `git diff --stat origin/main...HEAD` then `git diff origin/main...HEAD`. Read the PR description and linked issue to learn the **intent**; review whether the code achieves it, not whether you would have written it differently.
2. Read the surrounding code of every changed file (callers, the model/policy/job it touches), not only the diff hunks. Check `db/schema.rb` or `structure.sql` for table sizes/indexes mentioned.
3. Skim the tests that changed or should have changed.

## Review order (stop and report early on blockers)
1. **Correctness**: does it do what is intended? Edge cases: nil, empty, duplicates, concurrent requests, time zones, DST, rounding of money (use `decimal`/integers of cents, never floats), idempotency of retried work, partial failure after a transaction boundary.
2. **Security and authorization** (see rails-security-audit): every new action is authenticated and authorized/scoped to the current user or tenant; strong params; no SQL interpolation; no `html_safe` on user data; no secrets; webhooks verified; redirects validated; mass-assignment of privileged attributes.
3. **Data and migrations** (see rails-safe-migrations): locks on big tables, concurrent indexes, NOT NULL/default handling, backfills in batches, reversible, **old code compatible with new schema during rolling deploy**, `ignored_columns` before column removal, indexes on new foreign keys, uniqueness enforced by DB not only by validation.
4. **Performance**: N+1 in views/serializers/loops, unbounded queries and missing pagination, `count` on large tables, work in the request that belongs in a job, `after_save` callbacks doing network I/O, missing timeouts on HTTP calls.
5. **Transactions and callbacks**: external side effects (emails, jobs, API calls) inside transactions; use `after_commit`. Callback chains that hide business logic; prefer explicit service/command objects for multi-step workflows.
6. **Tests**: failing test would have existed before the fix? Behavior covered at the right level, edge cases, authorization negative test, no time/network flakiness, no tests that only assert mocks.
7. **Design and readability**: fat controller/model (see rails-refactor-fat-model), duplicated logic, naming that matches the domain, dead code, comments explaining *why*, YAGNI abstractions, public API surface, consistency with the codebase's existing patterns.
8. **Operations**: logging without PII, new env vars/credentials documented, feature flag for risky rollout, error handling that reports rather than swallows (`rescue => e; nil`), observability for new background jobs, docs/README/CHANGELOG updated.
9. **Style**: leave to RuboCop/standard; only mention what the linter cannot catch. Never nitpick formatting in prose.

## Comment rules
- Every comment has a **severity**: 🔴 **Blocker** (bug, security, data loss, migration risk), 🟡 **Should fix** (maintainability, perf, missing test), 🟢 **Nit/optional**, 💬 **Question**, 👍 **Praise** (be specific; reviews that only criticize get ignored).
- Reference **file:line**, explain the *impact* in one sentence, and give a concrete suggestion or a code snippet. "This is confusing" is not actionable; "rename `process` to `charge_pending_invoices` since it only handles invoices" is.
- Distinguish facts you verified (you read the code/ran the test) from guesses. If you are unsure, ask a question.
- Don't request changes outside the PR scope; suggest a follow-up ticket instead.
- Run the relevant tests/linters when possible (`bundle exec rubocop <files>`, `bundle exec brakeman -q` for security-sensitive changes) and report results rather than assuming.

## Output format
```
## Summary
One paragraph: what the PR does, overall verdict (Approve / Approve with comments / Request changes), biggest risk.

## Blockers
1. [file:line] ...

## Should fix
## Nits
## Questions
## What I liked
## Verification
Commands run and results. What I could not verify.
```
Keep it short enough to be read: merge duplicates, group by theme, and if there are more than ~15 comments, lead with the top five.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
