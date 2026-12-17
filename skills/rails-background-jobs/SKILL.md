---
name: rails-background-jobs
description: Design, review, and debug Rails background jobs on Sidekiq or Solid Queue - idempotency, retries, queues, transactions and after_commit, scheduling, unique jobs, and testing. Use when adding or fixing a job, when jobs are duplicated, stuck, or retried forever, or when moving from Sidekiq to Solid Queue (or the reverse).
---

# Rails background jobs (Sidekiq and Solid Queue)

First detect the stack: `grep -n "queue_adapter\|sidekiq\|solid_queue" Gemfile config/**/*.rb` and look for `config/sidekiq.yml`, `config/queue.yml`, `config/recurring.yml`. Do not mix the two idioms. Prefer **Active Job** as the interface (`ApplicationJob`) unless Sidekiq-specific features are required (e.g. batches, Pro/Enterprise middleware). On Rails 8.1 the Active Job adapter built into Rails for Sidekiq is deprecated in favour of the one shipped by the `sidekiq` gem: keep Sidekiq current and check its changelog.

## The five rules of a good job
1. **Idempotent.** The job may run twice (retry after a timeout, worker killed mid-way, duplicate enqueue). Running it again must not double-charge, double-email, or double-insert. Use a state check at the top (`return if order.paid?`), a unique DB constraint, an idempotency key sent to the external API, or an `update_all` with a guarded WHERE.
2. **Small arguments.** Pass ids and primitives, never records or large payloads. With Active Job, GlobalID serializes records, but a deleted record raises `ActiveJob::DeserializationError`; handle it with `discard_on ActiveJob::DeserializationError` when the record disappearing is a valid outcome. For Sidekiq-native jobs, arguments must be JSON types (strings, integers, hashes with string keys).
3. **Enqueue after commit.** Enqueuing inside a transaction can run the job before the row is visible. Use `after_commit` callbacks, or Active Job's `enqueue_after_transaction_commit` (Rails 7.2+). Its shape changed: 7.2 accepted `:never`/`:always`/`:default` and a global config; 8.0 deprecated those and 8.1 removed them, so on 8.x set it per job (`self.enqueue_after_transaction_commit = true` in `ApplicationJob` or a specific job; default `false`, verified on 8.1). Check the installed version before writing it. Sidekiq-native: `after_commit { MyJob.perform_async(id) }`.
4. **Bounded retries with the right policy per error.** Retry transient errors (timeouts, 429, 5xx, deadlocks), discard permanent ones (404/422 from an API, record gone), and alert on exhaustion. Never retry forever.
5. **One job, one responsibility, short.** Long work is split into batches: a parent job enqueues children by id range (`find_in_batches` → `perform_all_later` in Rails 7.1+). Anything over a few minutes needs checkpoints.

## Active Job template
```ruby
class SyncInvoiceJob < ApplicationJob
  queue_as :integrations
  retry_on Faraday::TimeoutError, Faraday::ConnectionFailed,
           wait: :polynomially_longer, attempts: 8   # Rails 7.1+ (:exponentially_longer before)
  retry_on ActiveRecord::Deadlocked, wait: 5.seconds, attempts: 3
  discard_on ActiveJob::DeserializationError
  discard_on Billing::Client::NotFound   # permanent: log it, do not retry

  def perform(invoice_id)
    invoice = Invoice.find(invoice_id)
    return if invoice.synced?              # idempotency guard

    Billing::Client.upsert_invoice(invoice, idempotency_key: "invoice-#{invoice.id}-v#{invoice.lock_version}")
    invoice.update!(synced_at: Time.current)
  end
end
```
Add `rescue_from`/`after_discard` hooks to report permanent failures to the error tracker with context (job id, args).

## Sidekiq specifics
- `sidekiq_options queue: "critical", retry: 5, backtrace: 10`; `sidekiq_retries_exhausted` for the dead-job hook; `sidekiq_retry_in` for custom backoff.
- Concurrency vs DB pool: `concurrency` (`config/sidekiq.yml`) must be **less than or equal to** the Active Record pool size on the worker (`RAILS_MAX_THREADS`), or jobs fail with connection timeouts.
- Queues weighted by priority (`- [critical, 6]`, `- [default, 3]`, `- [low, 1]`) or strict order. Separate slow third-party calls from fast jobs so one slow vendor cannot starve the rest.
- Uniqueness is **not** built in (Enterprise has it). For OSS use a DB unique index, a Redis lock with TTL (`Redis#set(key, 1, nx: true, ex: ttl)`), or the `sidekiq-unique-jobs` gem knowing its caveats.
- Redis must not evict keys: `maxmemory-policy noeviction`.
- Sidekiq Web mounted only behind admin auth; scheduled and retry sets are an operational dashboard.
- Graceful shutdown: `timeout` (default 25s) must be shorter than the platform's kill timeout (Kamal `drain_timeout`, systemd `TimeoutStopSec`); jobs killed mid-way are re-run, which is why rule 1 exists.

## Solid Queue specifics (Rails 8 default, database-backed)
- `config.active_job.queue_adapter = :solid_queue`; the queue tables live in a separate database in the Rails 8 generator (`config.solid_queue.connects_to = { database: { writing: :queue } }` and `config/database.yml` entry). Make sure `bin/rails db:prepare` loads `db/queue_schema.rb` in every environment, and that the queue DB is part of backups when you need job durability.
- Workers/dispatchers/scheduler are configured in `config/queue.yml` (queues, threads, processes, polling interval). Run with `bin/jobs`, or inside Puma with `SOLID_QUEUE_IN_PUMA=1` for single-server setups (Rails 8 + Kamal default). Move to a dedicated job host when job load competes with web.
- Recurring jobs in `config/recurring.yml` (cron-like syntax or natural language such as "every hour") keyed per environment.
- Concurrency controls: `limits_concurrency to: 1, key: ->(order) { order.account_id }, duration: 15.minutes` prevents parallel runs for the same key (not a strict unique-enqueue guarantee).
- Use Mission Control Jobs (`mission_control-jobs`) for failed-job inspection and retry; put it behind authentication.
- Threads per process vs DB pool: pool must cover threads + 1-2 overhead.

## Diagnosing
| Symptom | Likely cause | Check |
|---|---|---|
| Job runs, record "not found" | enqueued inside transaction | enqueue after commit |
| Same job runs twice | at-least-once delivery, no idempotency | add guard, DB unique index |
| Jobs pile up in one queue | worker not listening to that queue; slow jobs hogging threads | queue config, split queues |
| `ConnectionTimeoutError` in jobs | threads greater than DB pool | pool size, concurrency |
| Retries forever | `attempts: :unlimited` or custom rescue swallowing errors | retry policy |
| Memory grows | loading large relations in one job | `find_each`, batch jobs |
| Scheduled job missing after deploy | Sidekiq cron/Scheduler not loaded; Solid Queue recurring not configured for env | initializer / recurring.yml |

## Testing
- Unit test `perform` directly: call `described_class.perform_now(id)` and assert effects, plus a **second call to prove idempotency**.
- Enqueue tests: RSpec `have_enqueued_job(SyncInvoiceJob).with(invoice.id)`, Minitest `assert_enqueued_with(job: SyncInvoiceJob, args: [invoice.id])`. In integration tests use `perform_enqueued_jobs { ... }`.
- Test the failure path: stub the client to raise the transient error and assert `retry_job` behavior (`assert_enqueued_jobs 1`) and the permanent error being discarded.
- For external APIs use WebMock/VCR; never hit the network.

## Review checklist
- [ ] idempotent; double-run test exists
- [ ] ids only, deserialization failure handled
- [ ] enqueued after commit
- [ ] retry/discard policy explicit per error class; exhaustion is reported
- [ ] queue name and priority chosen on purpose; pool/concurrency consistent
- [ ] no secrets or PII in args (they appear in dashboards and logs)
- [ ] timeouts on every network call inside the job

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
