---
name: rails-n-plus-one-performance
description: Find and fix N+1 queries and slow Active Record or Postgres queries in a Rails app - Bullet/Prosopite, includes vs preload vs eager_load, counter caches, indexes, EXPLAIN ANALYZE, and query-count regression tests. Use when a page or endpoint is slow, the logs show repeated queries, or the user asks for a performance audit.
---

# N+1 and query performance audit

**Task input:** whatever the user supplied with the request (endpoint or controller#action). If nothing was given, use the default described below, or ask the user.

Never optimize by guessing. Measure, change one thing, measure again. Target: the endpoint the user named; if none, ask for the slowest endpoint, or find candidates with the log method below).

## 1. Reproduce and measure
0. Make sure there is representative data first: on an empty development database every list page runs a constant, tiny number of queries and hides N+1s. Seed records (factories in `rails runner`, or `db:seed`) so lists have dozens of rows, and note how many.
1. Pick the request. In development, hit it and read `log/development.log`: the `Completed 200 OK in Xms (Views: A | ActiveRecord: B)` line splits view time from DB time, and the SQL lines show the query count. A repeated query that differs only by id (`WHERE "comments"."post_id" = ?` many times) is an N+1.
2. Count queries precisely with the helper in [query-count-spec.md](query-count-spec.md) so before/after is a number, not a feeling.
3. In production, find candidates from data, not intuition: Sentry/Datadog/Skylight/AppSignal slow transactions, or `pg_stat_statements` ordered by `total_exec_time` (see [postgres-queries.md](postgres-queries.md)).
4. Record: baseline query count, total DB ms, p50/p95 if available.

## 2. Detect N+1s
- Add (dev/test only) `bullet` or `prosopite` and read their output: Bullet reports N+1, unused eager loading, and missing counter caches. Prosopite raises on N+1 in tests and has fewer false positives; use `Prosopite.raise = true` in test env.
- `strict_loading`: `config.active_record.strict_loading_by_default = true` in test/dev, or per association/query (`.strict_loading`) to make lazy loads raise. Great on new code.
- Grep views and serializers, N+1s hide in partials, `to_json`/`as_json` blocks, ActiveModel::Serializers, Jbuilder, helpers, and policy scopes.

## 3. Fix in the right way
| Situation | Use |
|---|---|
| Need the association rows, and no filter on it | `preload(:comments)` (separate query) |
| Filter/order by the association's columns | `eager_load(:comments)` + `where(comments: {...})` (single LEFT JOIN) |
| Not sure | `includes` (Rails chooses; becomes a JOIN when you filter with a hash condition on the association or call `.references(:comments)`; a string `where` alone does not switch it) |
| Only need a count | `counter_cache: true` (add column + backfill) or `group(:post_id).count` in one query; avoid `post.comments.count` in a loop |
| Only need one or two columns | `pluck(:id, :name)` / `select` instead of loading models |
| Existence check | `exists?` (or `any?`/`empty?`, which run the same `SELECT 1 ... LIMIT 1` on an unloaded relation), not `count > 0`; on an already loaded collection `any?` uses the loaded records |
| Nested | `includes(comments: [:author, { reactions: :user }])` |
| Polymorphic | `includes` works but is one query per type; check it |
| Large iteration | `find_each` / `in_batches` (+ eager load inside the block) |
| "Latest child per parent" | window function or `DISTINCT ON` SQL, or a denormalized `latest_x_id` column |

Rules of thumb:
- `size` uses the loaded collection or a COUNT; `count` always queries; `length` loads everything. Choose deliberately.
- Don't eager-load what the view doesn't use (Bullet "unused eager loading"), loading 10k extra rows costs more than the N+1 it replaced.
- Pagination first (`pagy`, `kaminari`): never render unbounded lists.
- Memoize repeated lookups inside a request (`@current_account ||= ...`), and avoid `Current.user.something.reload` in loops.
- Put the fix at the **query/scope** (a named scope like `Post.with_listing_data`), not scattered `includes` in controllers.

## 4. Database side (when the query count is fine but DB time is high)
1. Get the SQL and run `EXPLAIN (ANALYZE, BUFFERS)` on production-like data (see [postgres-queries.md](postgres-queries.md)). Look for Seq Scan on large tables, big gaps between estimated and actual rows, sorts spilling to disk, and nested loops over many rows.
2. Add the index that matches the WHERE + ORDER BY (equality columns first, then range/sort). Partial indexes for hot subsets (`where: "deleted_at IS NULL"`). Create indexes **concurrently** (see rails-safe-migrations).
3. Foreign keys without indexes are the most common miss: `add_reference` adds an index by default; old schemas may not have them.
4. Avoid `OFFSET` for deep pagination, use keyset (`where("id < ?", last_id).limit(n)`).
5. Don't add indexes blindly: each one slows writes and takes space. Verify with EXPLAIN that it is used, and drop unused ones (`pg_stat_user_indexes.idx_scan = 0` over weeks of traffic).

## 5. Lock it in
- Add a query-count regression test for the endpoint (template in [query-count-spec.md](query-count-spec.md)).
- Leave Bullet/Prosopite on in CI where practical.
- Report: before/after query count and DB ms, what changed, and any trade-off (memory, write cost).

## Anti-patterns to flag in review
- `.all.each { |x| x.association.something }`
- `Model.where(...).map(&:association)`
- `after_save` callbacks that query per record in bulk imports (use `insert_all`/`upsert_all`, which skip callbacks, on purpose, and document it)
- `includes` + `joins` + `distinct` + `order` combos that explode rows; test the SQL.
- Caching as a first resort: fix the query before adding a cache (see rails-caching-strategy).

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
