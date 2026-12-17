---
name: rails-safe-migrations
description: Write and review zero-downtime Postgres migrations for Rails with strong_migrations - concurrent indexes, adding columns and constraints safely, backfilling in batches, renaming and removing columns, changing types, and large tables. Use when creating or reviewing any db/migrate file, or when a migration is blocked by strong_migrations.
---

# Safe Postgres migrations for Rails

**Task input:** whatever the user supplied with the request (migration file or change description). If nothing was given, use the default described below, or ask the user.

Assume production has real traffic, many rows, and a rolling deploy where **old code and new code run at the same time against the new schema**. A migration is safe only if (1) it takes no long lock, and (2) both code versions work before and after it.

Review: the migration(s) the user named; if none, review every migration changed on this branch: `git diff --name-only origin/main -- db/migrate`.

## Before you run anything
- `rails generate migration` stamps `Migration[<version of the Rails that is loaded>]`. Under dual boot (`BUNDLE_GEMFILE=Gemfile.next`) check which Gemfile is active, and keep the version of the Rails that production runs.
- `db:rollback` reverts the last migration applied to the database, which is not necessarily the file you just generated. Check `bin/rails db:migrate:status` first, and use `db:migrate:down VERSION=...` for a specific migration.
- If the project has no `strong_migrations`, say so in the review and recommend adding it; do not add gems without asking.

## Setup
- Add `gem "strong_migrations"` and run `bin/rails generate strong_migrations:install`. It blocks unsafe operations with a message that explains the safe alternative. Do **not** reach for `safety_assured` until you understand the message; when you do use it, add a comment explaining why it is safe (small table, verified lock-free, etc.).
- Set a `lock_timeout` and `statement_timeout` for migrations (strong_migrations `StrongMigrations.lock_timeout = 10.seconds` / `statement_timeout = 1.hour`) so a blocked DDL fails fast instead of queueing behind a long transaction and freezing every request.
- Keep `db/structure.sql` or `db/schema.rb` committed and in sync.

## Cookbook (each is a separate migration/deploy where noted)

**Add an index** (Postgres)
```ruby
class AddIndexToOrdersOnUserId < ActiveRecord::Migration[8.0]
  disable_ddl_transaction!
  def change
    add_index :orders, :user_id, algorithm: :concurrently, if_not_exists: true
  end
end
```
A failed concurrent build leaves an INVALID index: drop it (`DROP INDEX CONCURRENTLY`) and retry.

**Add a column**
- Nullable, or with a constant default: safe on Postgres 11+ (no rewrite). A volatile default (`now()`, `gen_random_uuid()`) rewrites the table: add nullable, backfill, then set the default.
- **NOT NULL on an existing column**: add a check constraint first, validate it separately, then set NOT NULL:
```ruby
add_check_constraint :users, "email IS NOT NULL", name: "users_email_null", validate: false   # migration 1
validate_check_constraint :users, name: "users_email_null"                                     # migration 2 (separate migration)
change_column_null :users, :email, false                                                       # migration 3: PG 12+ uses the validated constraint, no full scan
remove_check_constraint :users, name: "users_email_null"                                       # migration 3
```

**Add a foreign key**
```ruby
add_reference :comments, :post, index: { algorithm: :concurrently }, foreign_key: { validate: false }
# next migration:
validate_foreign_key :comments, :posts
```
(Use `disable_ddl_transaction!` when adding the index concurrently.)

**Backfill data**: never inside the schema migration, and never one giant `update_all`.
- Separate migration or a one-off job/rake task, in batches (`in_batches(of: 1_000) { |b| b.update_all(...) }`), with `sleep` or throttling, resumable, idempotent (`where(new_col: nil)`). Disable ddl transaction if run as migration. See [backfill-template.md](backfill-template.md). Libraries: `maintenance_tasks` (Shopify) gives a UI, pause/resume, and progress; `online_migrations` has helpers.

**Remove a column** (3 deploys)
1. Deploy code that stops using it and sets `self.ignored_columns += ["old_col"]` in the model.
2. Deploy the migration `remove_column :users, :old_col` (strong_migrations tells you to do step 1 first).
3. Remove the `ignored_columns` line.

**Rename a column or table**: don't. Add the new column, dual-write (callback or DB trigger), backfill, switch reads, stop writing the old, then drop it (as above). `rename_column` breaks running old code instantly.

**Change a column type**: usually rewrites the table. Add a new column of the new type, dual-write, backfill in batches, swap reads, drop the old one. Exceptions on Postgres: widening `varchar(n)` to a larger limit or to `text` is metadata-only (no rewrite; strong_migrations allows it). `int`→`bigint` **does** rewrite; plan it as a new-column copy for big tables (and do it **before** hitting 2.1 billion ids).

**Add a unique index to existing data**: first find and resolve duplicates; build concurrently; consider `add_unique_constraint ..., using_index:` (Rails 7.1+).

**Enum / lookup changes**: adding a value to a Postgres enum is safe (on PG < 12 `ALTER TYPE ... ADD VALUE` cannot run inside a transaction, so use `disable_ddl_transaction!`; on any version the new value cannot be used in the same transaction); removing is not. Prefer string columns with a check constraint or an application enum for flexibility.

**Drop a table**: remove all references, wait a full deploy cycle, then drop.

**Truncate / delete large data**: batches; avoid long transactions that hold locks and block vacuum.

## Other rules
- One logical change per migration; reversible (`change` with reversible operations, or explicit `up`/`down`); data changes use plain SQL or lightweight in-migration models (`class User < ApplicationRecord; end`) because application models change later.
- Avoid `Model.find_each` with app callbacks inside migrations.
- Make DDL idempotent where cheap (`if_not_exists`, `if_exists`).
- Don't create a table and backfill in a single transaction for large data.
- Migrations that must run before the code (add column) and after the code (remove column) are different deploy phases. State the order in the PR description.
- Test rollbacks in development (`bin/rails db:migrate:redo`) and run the migration against a copy of production-sized data (or at least check table size with `SELECT pg_size_pretty(pg_total_relation_size('orders'))`).

## Review output
For each migration: **verdict** (safe / safe with changes / unsafe), the lock it takes, estimated duration on the largest table touched, the rewrite risk, the compatibility of old code with the new schema, and the corrected migration code.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
