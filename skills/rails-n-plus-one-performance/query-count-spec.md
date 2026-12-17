# Query-count regression test

## Helper (spec/support/query_counter.rb)
```ruby
module QueryCounter
  IGNORED = /\A(?:BEGIN|COMMIT|SAVEPOINT|RELEASE SAVEPOINT|ROLLBACK)|SCHEMA|pg_|sqlite_/i

  def count_queries(&block)
    queries = []
    callback = lambda do |_name, _start, _finish, _id, payload|
      next if payload[:cached] || payload[:name] == "SCHEMA"
      next if payload[:sql].match?(IGNORED)
      queries << payload[:sql]
    end
    ActiveSupport::Notifications.subscribed(callback, "sql.active_record", &block)
    queries
  end
end

RSpec.configure { |c| c.include QueryCounter }
```

## Test: constant query count regardless of data size
```ruby
RSpec.describe "GET /posts", type: :request do
  it "does not run N+1 queries" do
    user = create(:user)
    sign_in user

    create_list(:post, 2, :with_comments, author: user)
    small = count_queries { get posts_path }.size

    create_list(:post, 8, :with_comments, author: user)
    large = count_queries { get posts_path }.size

    expect(large).to eq(small) # same number of queries for 2 and 10 posts
  end
end
```

Minitest version: wrap the same subscription in a helper and use `assert_equal small, large`.
Comparing small vs large is more robust than asserting an absolute number. Cached queries are skipped (`payload[:cached]`), so a query repeated inside the block with the query cache on counts once.

## Prosopite in test env
```ruby
# config/environments/test.rb
config.after_initialize do
  Prosopite.rails_logger = true
  Prosopite.raise = true
end
# spec/rails_helper.rb
config.before { Prosopite.scan }
config.after  { Prosopite.finish }
```
