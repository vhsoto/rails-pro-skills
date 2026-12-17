---
name: rails-production-debugging
description: Debug a production Rails problem methodically from logs, Sentry/error-tracker events, and metrics - trace a request by request_id, form hypotheses, reproduce with a failing test, find the regression with git bisect, and ship a verified fix with a postmortem note. Use when there is a 500, a slow endpoint, a stuck job, a memory leak, or "it works locally".
---

# Production debugging for Rails

**Task input:** whatever the user supplied with the request (error message, URL, or Sentry issue link). If nothing was given, use the default described below, or ask the user.

You are investigating a live system. **Read first, change nothing in production.** No data mutation, no destructive console commands, no `update_all`, no replaying jobs, without explicit user approval. Problem: as described by the user (error message, URL, or error-tracker issue link)

## 0. Frame the incident (2 minutes)
Write down: symptom, first seen (time, deploy, traffic change?), scope (all users, one tenant, one endpoint, one job), severity, and what changed recently (`git log --since="2 days ago" --oneline`, deploys, gem bumps, config/env changes, migrations, feature flags, third-party status). The most likely cause is the most recent change that overlaps the start time.
If users are being hurt now: propose the safest mitigation first (rollback with `kamal rollback`, disable a feature flag, scale workers), then investigate.

## 1. Collect evidence
**Error tracker (Sentry/Honeybadger/Rollbar/AppSignal)**: open the issue; read stack trace (first frame inside `app/`), exception message, release/commit, environment, user/tenant tags, request URL and params (filtered), breadcrumbs (SQL, HTTP calls before the error), first/last seen, event count trend, affected users. Compare an event before and after the release. If a Sentry MCP/CLI is connected, use it to pull the latest event and similar issues instead of pasting screenshots.

**Logs**: find a failing request and follow it by id.
```bash
kamal app logs --since 30m --grep "ERROR\|Completed 500"      # or heroku logs, journalctl, or your log platform
kamal app logs --since 30m --grep "<request_id>"                # one request end to end
```
Rails logs each request with `request_id` (use lograge or JSON logs with `tags: [:request_id]` so it is searchable). Read: route + params, SQL timings (`ActiveRecord: Xms`), render time, status, queue/redis timings.

**Metrics**: p95 latency, error rate, queue latency/depth, DB connections and CPU, memory per container, Redis memory, external API latency. Correlate by time with the deploy marker.

**Database (read-only)**: `EXPLAIN` suspicious SQL; check locks (`SELECT pid, state, wait_event_type, query FROM pg_stat_activity WHERE state <> 'idle' ORDER BY query_start`); blocked queries; connection count vs pool.

## 2. Hypothesize, then test cheaply
List 3 candidate causes ranked by likelihood and by test cost. For each, name the **observation that would rule it out**. Test the cheapest first.

| Symptom | First suspects |
|---|---|
| NoMethodError on nil | missing data for a segment of users, a removed column/enum value, race with a job |
| 500s start after deploy | the diff; missing env var/secret; migration not run; asset/JS mismatch |
| Works locally, fails in prod | env differences (`RAILS_ENV`, credentials, feature flags), data shape, eager loading/autoload (`config.eager_load` in prod catches constant errors), time zones, file system/permissions, case-sensitive paths |
| Intermittent errors | concurrency (race, missing lock/unique index), connection pool exhaustion, upstream API timeouts, deploys rotating containers |
| Slow endpoint | N+1 or missing index (see rails-n-plus-one-performance), cache stampede, slow external call without timeout, large payload |
| Memory growth / OOM | unbounded query loading, caching in memory, large file processing in request, ActiveStorage variants in-process; compare container memory vs request count; use `memory_profiler`/`derailed_benchmarks` in staging |
| Stuck jobs | worker not running, queue not listened to, thread/DB pool starvation, long job blocking, Redis eviction (see rails-background-jobs) |
| `PG::ConnectionBad`/timeouts | pool size vs threads, DB failover, idle connections killed by proxy, long transactions |

## 3. Production console rules (only if needed and approved)
- Open a **sandboxed or read-only** console: `bin/rails console --sandbox` rolls back database changes on exit, but it is **not** harmless in production: it keeps one transaction open for the whole session, so any write takes row locks that block live requests until you exit, and side effects outside the database (emails, jobs pushed to Redis/Sidekiq, API calls, files) are not rolled back. Never write in it on production; prefer read-only access. For read-only access: `ActiveRecord::Base.connected_to(role: :reading) { ... }` when replicas exist, or a read-only DB user.
- Query narrowly (`find`, `where(...).limit(20)`), print only needed columns, never dump PII into chat or tickets.
- Prefer reproducing with a copy of the data (anonymized staging) over poking production.

## 4. Reproduce, then fix
1. Turn the failure into a **failing automated test** with the smallest data that triggers it (the stack trace and request params give the inputs). If you can't reproduce, say so and add temporary structured logging or a Sentry breadcrumb/context (`Sentry.set_context`) behind a flag, rather than guessing a fix.
2. Regression hunt when the cause is "it used to work": `git bisect start <bad> <good>` then `git bisect run bundle exec rspec spec/path_spec.rb:LINE`.
3. Fix the root cause, not the symptom: a `rescue => e` that hides the error or a `try`/safe-navigation sprinkle is not a fix unless the nil is a legitimate state.
4. Keep the patch minimal and shippable now; park refactors.

## 5. Verify and close
- Test passes; full related suite passes; deploy; watch the error rate and the specific Sentry issue for at least one full traffic cycle; resolve the issue "in next release" so regressions reopen it.
- Data cleanup (rows left in a bad state) as a separate, reviewed, idempotent script with a dry-run mode. Get approval before running it.
- Post an incident note using [postmortem-template.md](postmortem-template.md): timeline, root cause, impact, fix, what prevents recurrence (test, alert, monitor, constraint).

## Add observability if you were blind
Missing request_id in logs, no tenant/user tags in Sentry, no slow-query alert, no queue-latency alert, no deploy markers: each is a follow-up ticket. The best fix for the next incident is one you can diagnose in 5 minutes.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
