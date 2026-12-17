# Hop notes: Rails 4.2 → 8.1

Checklist per hop, summarised from the official guide https://guides.rubyonrails.org/upgrading_ruby_on_rails.html (section numbers in brackets) plus issues found while testing this pack. **Always read the guide section for the hop and the release notes of the target version before editing**: the guide does not list every change, and gems break too.

## Ruby minimums (confirm in the release notes)
| Rails | Minimum Ruby |
|---|---|
| 4.2 | 1.9.3 |
| 5.0 / 5.1 / 5.2 | 2.2.2 [11.1] |
| 6.0 / 6.1 | 2.5 |
| 7.0 / 7.1 | 2.7 |
| 7.2 | 3.1 |
| 8.0 / 8.1 | 3.2 |

Do each Ruby bump as its own step on the current Rails. Ruby 2.7 → 3.0 is the hard one (keyword argument separation: `warning: Using the last argument as keyword parameters is deprecated` in 2.7 logs becomes an error in 3.0), and 3.0 → 3.1 changes Psych/YAML loading defaults.

## 4.2 → 5.0 [11]
- Ruby 2.2.2+ required.
- New models inherit from `ApplicationRecord` (existing `ActiveRecord::Base` subclasses keep working).
- Callback chains: returning `false` no longer halts; use `throw :abort`.
- `assigns` and `assert_template` moved to the `rails-controller-testing` gem.
- Autoloading disabled after boot in production: constants referenced only at runtime must be eager-loadable.
- `ActionController::Parameters` no longer inherits from `HashWithIndifferentAccess`: `params` passed where a Hash is expected breaks.
- `protect_from_forgery` defaults to `prepend: false`.
- `protected_attributes` and `activerecord-deprecated_finders` gems no longer supported: finish strong parameters first.
- `record_tag_helper` moved to a gem.
- New defaults (in 5.0 they live in the generated `config/initializers/new_framework_defaults.rb`; `config.load_defaults` exists from 5.1): `belongs_to` required by default (add `optional: true` where nil is valid), per-form CSRF tokens, forgery origin check.
- Legacy `mysql` adapter removed (use `mysql2`).

## 5.0 → 5.1 [10]
- Top-level `HashWithIndifferentAccess` soft-deprecated.
- `Rails.application.secrets` keys loaded as symbols.
- `render :text` / `render nothing:` and `redirect_to :back` removed.
- Controller `*_filter` methods (`before_filter`, `skip_before_filter`, ...) removed: use `*_action`.
- `config.load_defaults` introduced: set it to the version the app's defaults actually match (5.0 if it ran with the 5.0 defaults initializer), not to 5.1 straight away.

## 5.1 → 5.2 [9]
- Bootsnap added by default (optional for existing apps; check `config/boot.rb`).
- Expiry of signed/encrypted cookies embedded in the cookie value.
- Credentials (`credentials.yml.enc`) introduced; `secrets.yml` still works. Migrate secrets later, as a separate change.

## 5.2 → 6.0 [8]
- **Zeitwerk autoloading** becomes the default with `load_defaults 6.0` (with older defaults the app stays in classic mode until you opt in with `config.autoloader = :zeitwerk`). Run `bin/rails zeitwerk:check`. Failures: file name vs constant name (acronyms), one file defining several top-level constants, `require_dependency`, concerns, `app/` in autoload paths. Temporary escape hatch `config.autoloader = :classic` (removed in 7.0).
- Webpacker: usage notes; npm packages moved to the `@rails` scope (`@rails/actioncable`, `@rails/ujs`, `@rails/activestorage`).
- `force_ssl` behaviour, signed/encrypted cookies embed purpose and expiry metadata (cookie rotation across deploy).
- New `config.hosts` setting (development host authorization).
- Action Cable JS API changes; Active Storage assignment behaviour change.
- Requires Ruby 2.5+.
- Found while testing this hop on publiclab/plots2 (5.2.8.1 → 6.0.6.1), all fixed with changes that also work on 5.2:
  - `authlogic` 4.4 requires `activerecord < 5.3`; 5.x supports 5.2–6.0. Authlogic 5 removed `Authlogic::Regex`, the `validates_format_of_login_field_options` option, the `password_confirmation` accessor and its built-in email format validation: replace them with plain constants and Rails validations.
  - `rails-i18n` 5.1 requires `railties < 6`; use 6.0.x.
  - Unpinned gems jump to their newest major during `bundle update` (`sentry-rails` 7.x, `sidekiq` 7.x, `omniauth-google-oauth2` 1.x): pin them to the current major before resolving.
  - `concurrent-ruby` ≥ 1.3.5 breaks Rails < 7.1 at boot (`uninitialized constant ActiveSupport::LoggerThreadSafeLevel::Logger`): pin `concurrent-ruby` 1.3.4.
  - Test gems: `mocha` 1.x and `minitest-reporters` 1.5 reference the removed `MiniTest` constant (minitest 5.19+), and app code using `MiniTest::Reporters` must say `Minitest::Reporters`; bump mocha to 2.x.
  - MySQL/MariaDB fixtures: Rails 6 enables `STRICT_ALL_TABLES`, so fixture rows that omit a `NOT NULL` column without default fail (`Column 'timestamp' cannot be null`), and a string in an integer column becomes NULL. Fill those fixture values.
  - `nokogiri` ≥ 1.14 serializes backslashes in attribute URLs differently (`\_` instead of `%5C_`), which can fail HTML assertions.

## 6.0 → 6.1 [7]
- `Rails.application.config_for` no longer supports String keys.
- Response Content-Type with `respond_to` `any`.
- `helper` class method in controllers uses `String#constantize`.
- HTTP → HTTPS redirects use 308.
- Active Storage requires the `image_processing` gem.
- New `ActiveModel::Error` class (code that inspects `errors` internals or `errors.messages` shapes can change).

## 6.1 → 7.0 [6]
- **Zeitwerk required**: "Applications need to run in zeitwerk mode"; `config.autoloader=` deleted; `ActiveSupport::Dependencies` private API deleted.
- Spring: if the app uses it, upgrade to `spring` ≥ 3.0.0 (otherwise ``undefined method `mechanism='``), or remove it.
- **Sprockets is now an optional dependency**: add `sprockets-rails` explicitly if the app uses the asset pipeline.
- `button_to` changed behaviour (renders a `<button>`; check CSS/tests).
- Autoloading reloadable constants (`app/`) during initialization raises: wrap that code in `Rails.application.config.to_prepare` or move it out of initializers.
- Key generator digest change requires a **cookie rotator** during deploy; `ActiveSupport::Digest` moves to SHA256; new cache serialization format.
- Active Storage variant processor defaults to `:vips` (install libvips or keep mini_magick).
- Schema dump includes the Rails version.
- Requires Ruby 2.7+.

## 7.0 → 7.1 [5]
- `tmp/development_secret.txt` renamed to `tmp/local_secret.txt` (dev/test sessions invalidated otherwise).
- New cache serialization format (rolling deploy note).
- Autoloaded paths no longer in `$LOAD_PATH`; `config.autoload_lib`.
- `MemCacheStore`/`RedisCacheStore` use connection pooling.
- `bin/rails test` runs `test:prepare`.
- `Rails.logger` returns `ActiveSupport::BroadcastLogger`.
- Active Record encryption algorithm changes; SQLite strict strings mode.
- Controller/integration tests: new exception handling.

## 7.1 → 7.2 [4]
- **`Rails.application.secrets` is removed** (deprecated in 7.1, together with `secrets:show`/`secrets:edit`). Move every `secrets.yml` / `Rails.application.secrets` use to credentials or ENV **before** this hop, on the current Rails; grep `app config lib` for `secrets`.
- All tests respect `active_job.queue_adapter`.
- `alias_attribute` bypasses custom methods on the original attribute.
- Requires Ruby 3.1+.
- Test gems: `database_cleaner-active_record` < 2.2 calls `connection.schema_migration` → `NoMethodError: undefined method 'schema_migration'` in a `before(:suite)` hook. Bump to ≥ 2.2. **(verified: growstuff 7.1.3 → 7.2.4)**

## 7.2 → 8.0 [3]
- The guide lists no specific upgrade notes in this section; read the Rails 8.0 release notes. Requires Ruby 3.2+.
- **Breaking removals to fix before the hop** (they were deprecations in 7.2): `enum` defined with keyword arguments (`enum status: { ... }`) is removed: change to `enum :status, { ... }` on 7.2 first (works on both); `config.read_encrypted_secrets` is removed. Read the release notes' Removals sections for every framework.
- Propshaft, Solid Queue/Cache/Cable and the authentication generator are defaults for **new** apps only: adopt them separately from the framework hop.

## 8.0 → 8.1 [2]
- Columns in `schema.rb` are sorted alphabetically (expect a one-time large schema diff).
- Active Job: setting `enqueue_after_transaction_commit` to `:never`, `:always` or `:default` and the global `config.active_job.enqueue_after_transaction_commit` are removed; it is now a per-job boolean (default `false`).
- Active Job's built-in Sidekiq adapter is deprecated: use the adapter shipped by the `sidekiq` gem (bump Sidekiq first; check its changelog for the version).
- Requires Ruby 3.2+ (same as 8.0).
