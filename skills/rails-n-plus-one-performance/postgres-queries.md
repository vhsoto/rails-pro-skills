# Postgres queries for performance work

## Slowest queries (needs the pg_stat_statements extension)
```sql
SELECT round(total_exec_time::numeric, 0) AS total_ms,
       calls,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       rows,
       left(query, 120) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;
```

## Explain a query
```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
```
In Rails: `Post.where(...).explain(:analyze, :buffers)` (Rails 7.1+ accepts options; otherwise `.explain`). ANALYZE **executes** the query: wrap writes in a transaction you roll back, never ANALYZE a destructive statement on production.

Read it bottom-up. Red flags: `Seq Scan` on a big table with a selective filter, `Rows Removed by Filter` in the millions, `Sort Method: external merge Disk`, estimated rows far from actual (run `ANALYZE table`), `Nested Loop` with a large outer side.

## Missing foreign-key indexes
```sql
SELECT c.conrelid::regclass AS table_name, a.attname AS column_name
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
WHERE c.contype = 'f'
  AND NOT EXISTS (
    SELECT 1 FROM pg_index i
    WHERE i.indrelid = c.conrelid AND a.attnum = ANY (i.indkey[0:0])
  );
```

## Unused indexes (check after weeks of production traffic, never on a fresh restart)
```sql
SELECT schemaname, relname AS table, indexrelname AS index, idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
JOIN pg_index USING (indexrelid)
WHERE idx_scan = 0 AND NOT indisunique
ORDER BY pg_relation_size(indexrelid) DESC;
```

## Table bloat / dead tuples
```sql
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 20;
```
