# Batched backfill templates

## One-off rake task / script (resumable, idempotent)
```ruby
# lib/tasks/backfill.rake
namespace :backfill do
  desc "Populate users.normalized_email in batches"
  task normalized_email: :environment do
    scope = User.where(normalized_email: nil)
    total = scope.count
    done = 0
    scope.in_batches(of: 1_000) do |batch|
      batch.update_all("normalized_email = lower(email)")   # set-based SQL, no callbacks
      done += batch.size
      puts "backfilled #{done}/#{total}"
      sleep 0.1   # leave room for production traffic and replication
    end
  end
end
```
Safe to re-run: the `where(normalized_email: nil)` filter skips finished rows. For a table that gets new rows during the backfill, ship the dual-write first.

## Maintenance Tasks (Shopify gem): pause/resume UI, progress, throttling
```ruby
# app/tasks/maintenance/backfill_normalized_email_task.rb
module Maintenance
  class BackfillNormalizedEmailTask < MaintenanceTasks::Task
    def collection = User.where(normalized_email: nil)
    def process(user) = user.update_columns(normalized_email: user.email.downcase)
  end
end
```

## Dual-write for a rename
```ruby
class User < ApplicationRecord
  before_save { self.full_name = name if name_changed? }   # new column mirrors old
end
```
Order: add new column → deploy dual-write → backfill old rows → switch reads → stop writing old → drop old (3-step removal).

## Verify before dropping the old column
```sql
SELECT count(*) FROM users WHERE name IS DISTINCT FROM full_name;  -- expect 0
```
