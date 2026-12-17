# Dual boot setup snippets

## Gemfile
```ruby
# Gemfile
source "https://rubygems.org"

gem "next_rails" # keep at top level (not inside a group) so next? is available everywhere

# The next? helper is added by `next_rails --init`; it is equivalent to:
def next?
  File.basename(__FILE__) == "Gemfile.next"
end

ruby file: ".ruby-version"

if next?
  gem "rails", "~> 8.1.0"
else
  gem "rails", "~> 8.0.0"
end

# Gems that need different versions per Rails version:
# gem "some_gem", next? ? "~> 3.0" : "~> 2.9"
```

## Commands
```bash
next_rails --init                           # creates Gemfile.next symlink + helper
BUNDLE_GEMFILE=Gemfile.next bundle install   # or: next bundle install (the gem's `next` executable)
BUNDLE_GEMFILE=Gemfile.next bin/rails runner 'puts Rails.version'
BUNDLE_GEMFILE=Gemfile.next bundle exec rspec   # or rails test
BUNDLE_GEMFILE=Gemfile.next bundle update rails --conservative
```

If the symlink does not work on your platform or CI, copy the Gemfile and keep both in sync.
`next <command>` passes its arguments to `bundle exec` unquoted: for arguments with spaces use `BUNDLE_GEMFILE=Gemfile.next <command>`.

## GitHub Actions matrix
```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        gemfile: [Gemfile, Gemfile.next]
    env:
      BUNDLE_GEMFILE: ${{ github.workspace }}/${{ matrix.gemfile }}
    continue-on-error: ${{ matrix.gemfile == 'Gemfile.next' }} # remove once green
    steps:
      - uses: actions/checkout@v4
      - uses: ruby/setup-ruby@v1
        with:
          bundler-cache: true # respects BUNDLE_GEMFILE
      - run: bin/rails db:test:prepare
      - run: bundle exec rspec
```

## Version-specific code
```ruby
if NextRails.next?
  # new way (target version)
else
  # current way
end
```
Delete every branch of this kind when dual boot ends. Search with `grep -rn "NextRails\|next?" app lib config`.

## Dependency triage table (copy into the PR description)
| Gem | Current | Next-compatible version | Action |
|---|---|---|---|
| | | | bump on current first / replace / pin / drop |
