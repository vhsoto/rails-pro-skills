---
name: rails-caching-strategy
description: Design and debug caching in Rails - fragment and Russian-doll caching, low-level Rails.cache.fetch, HTTP caching with ETags, Solid Cache or Redis stores, cache keys and invalidation, stampede protection, and measuring hit rates. Use when a page is slow after the queries are fixed, when stale data appears, or when choosing a cache store.
---

# Caching strategy for Rails

**Rule 1: fix the query first** (rails-n-plus-one-performance). Caching hides slowness, adds invalidation bugs, and is hard to debug. Cache what is expensive *after* it is efficient.
**Rule 2: measure.** Know the baseline (render ms, DB ms), the expected hit rate, and how you will see the cache working (`Rails.cache.stats`, store metrics, or log lines).

## Choose the layer (cheapest to most complex)
1. **HTTP caching**: `fresh_when(@post)` / `stale?(@post)` in controllers return 304 when the ETag/last-modified match, skipping rendering. Public assets and CDN: `expires_in 1.hour, public: true` only for truly public content.
2. **Fragment caching** in views: `<% cache @post do %> ... <% end %>`. The key includes the record's id and `updated_at` (cache_key_with_version) **and a digest of the template**, so changing the template busts the cache automatically.
3. **Russian doll**: nested `cache` blocks; children `touch: true` their parent (`belongs_to :post, touch: true`) so the outer fragment expires when an inner record changes. Caches rendered collections efficiently: `render partial: "comments/comment", collection: @comments, cached: true` (multi-fetch).
4. **Low-level**: `Rails.cache.fetch(["stats", account.cache_key_with_version], expires_in: 15.minutes) { expensive }` for computed values, API responses, aggregates.
5. **Counter/aggregate columns** (`counter_cache`, materialized view, summary table) are often better than caching a COUNT.

## Keys and invalidation (where bugs live)
- Prefer **versioned keys derived from data** (`record.cache_key_with_version`, `[record, current_user.role]`) so stale entries are simply never read again; avoid manual `delete` calls scattered across the app.
- Anything that changes the output must be in the key: **user, role, locale, time zone, tenant, feature flags, params**. Caching per-user content under a shared key is a data leak, review this explicitly.
- Collections: use a key with the max `updated_at` and count: `cache [@posts.cache_key_with_version]` or `cache ["posts-index", Post.maximum(:updated_at), Post.count]` (watch the cost of computing the key).
- Time-based expiry (`expires_in`) for data where staleness is acceptable; explicit invalidation for data users edit and expect to see immediately.
- Don't cache nil/errors by accident: `fetch` caches `nil` unless you pass `skip_nil: true`. Never cache failed HTTP responses without a short TTL.
- Cache objects that serialize safely (plain hashes, arrays, strings). Caching ActiveRecord objects couples the cache to model structure and class loading, so store ids or attributes instead.

## Stampedes (many processes recompute at once)
- `Rails.cache.fetch(key, expires_in: 10.minutes, race_condition_ttl: 10.seconds)`: one process recomputes while others briefly serve the stale value.
- For expensive recomputation, refresh in a background job on a schedule and serve the cached value (warm cache), rather than computing on cache miss in a request.

## Stores
| Store | Use when | Notes |
|---|---|---|
| Solid Cache (Rails 8 default) | no Redis, big cache on disk is fine, simple ops | DB-backed (`config.cache_store = :solid_cache_store`, `config/cache.yml`, own database in generator). Larger and cheaper than RAM; slightly slower reads |
| Redis/Valkey (`:redis_cache_store`) | very high hit rates and low latency, existing Redis | set `maxmemory-policy allkeys-lru` for the cache instance (different from the Sidekiq Redis, which needs `noeviction`!); use separate instances |
| Memcached (`:mem_cache_store`) | classic, simple, fast | no persistence |
| Memory store | tests/dev, single process only | never in multi-process production |
| File store | small single-server, no shared needs | |
Enable caching in development to test: `bin/rails dev:cache`. In tests keep `:null_store` and write explicit cache tests with `ActiveSupport::Cache::MemoryStore`.

## Debugging stale or missing cache
1. Log lines: `Read fragment views/posts/_post:abc123 (0.3ms)` and `Write fragment`. Constant "Write" means the key changes every request (a `Time.now` or object inspect in the key) or caching is disabled.
2. Print the key you built: `Rails.cache.read(key)` in console with the same key parts.
3. Stale: which attribute changed without updating `updated_at`? `update_column`/`update_all`/`insert_all` skip timestamps and callbacks; add `touch` or version the key.
4. "Works for me" (leaky): per-user content in shared key; fix key, flush the namespace after deploying the fix.
5. Rolling deploy mismatch (old and new code share the cache with different formats): include a version in the key (`["v2", ...]`) when the cached structure changes.

## Test
```ruby
it "serves the cached value on the second call" do
  allow(Rails).to receive(:cache).and_return(ActiveSupport::Cache::MemoryStore.new)
  expect(Report).to receive(:compute).once.and_return({ total: 3 })
  2.times { Reports::Summary.fetch(account) }
end
```
Also test invalidation: update the record, then assert the new value shows.

## Report
State what is cached, the key components, TTL/invalidation, expected hit rate, measured before/after numbers, and the one thing most likely to go stale.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
