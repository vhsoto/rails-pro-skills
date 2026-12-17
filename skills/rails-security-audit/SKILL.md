---
name: rails-security-audit
description: Run a structured security audit of a Rails app - Brakeman, bundler-audit, strong parameters, authorization gaps (IDOR), SQL injection, XSS, CSRF, secrets, uploads, and HTTP hardening - and produce a prioritized findings report with fixes. Use when the user asks for a security review, pen-test prep, Brakeman triage, or before launching.
---

# Rails security audit

Audit in this order. Write findings as you go; do not fix anything until the report is delivered unless the user asked for fixes.

## 1. Automated pass (5 minutes)
1. `bundle exec brakeman -q --no-pager -w2 --format json -o /tmp/brakeman.json` (or `bin/brakeman` if the binstub exists, which new apps have since Rails 7.2). Read every warning; confidence "Weak" still deserves a look when the warning type is SQL, command injection, or mass assignment. If `config/brakeman.ignore` exists, review it: an ignore without a note is a finding.
2. Vulnerable gems: on Rails 8.1+ apps run `bin/bundler-audit check --update` (the binstub adds the ignore list in `config/bundler-audit.yml`; review that list like `brakeman.ignore`: an ignore without a reason is a finding). Otherwise, if `bundler-audit` is in the Gemfile run `bundle exec bundler-audit check --update`; if it is not, `bundle exec` fails, so install it as a tool (`gem install bundler-audit`) and run `bundler-audit check --update` without `bundle exec` (if the shell says `command not found`, run `$(ruby -e 'puts Gem.user_dir')/bin/bundler-audit check --update`). Report advisory counts grouped by gem; on old apps `rack`, `nokogiri`, `actionpack` and `puma` dominate. For JS: `bin/importmap audit`, `npm audit --omit=dev`, `yarn audit` (Yarn 1) or `yarn npm audit` (Yarn 2+).
3. Confirm Ruby and Rails are on supported patch versions. EOL framework = High finding on its own.

## 2. Manual pass: the issues scanners miss
Work through [checklist.md](checklist.md). The highest-yield checks:

**Authorization (IDOR / broken access control), the #1 real-world Rails bug**
- Grep every `find(params[:id])`, `find_by(id: params[...])`, `Model.find` in controllers. Each must be scoped through the current user or tenant (`current_user.projects.find(params[:id])`), or protected by Pundit/CanCan/Action Policy (`authorize @record`, `policy_scope`).
- With Pundit: confirm `after_action :verify_authorized` and `verify_policy_scoped` are on, and list controller actions that skip them.
- Check nested routes: `/accounts/:account_id/invoices/:id` must verify the invoice belongs to that account.
- Admin namespaces and ActiveAdmin/Avo/Administrate: confirm a single authenticated, role-checked base controller.
- Multi-tenant apps: look for any query without the tenant scope (`unscoped`, raw SQL, background jobs, ActionCable channels, Active Storage blobs).

**Strong parameters / mass assignment**
- `params.permit!` or permitting `:role`, `:admin`, `:account_id`, `:user_id` is a finding. Prefer `params.expect(...)` on Rails 8.
- Nested attributes: check `allow_destroy` and that ids cannot point at other users' records.
- Enum and boolean privilege fields set from params.

**Injection**
- SQL: string interpolation in `where`, `order`, `group`, `pluck`, `joins`, `find_by_sql`, `exists?`. Safe: `where("name = ?", x)`, hash conditions, `sanitize_sql_like`. `order(params[:sort])` must be allow-listed.
- Command: backticks, `system`, `exec`, `Open3`, `open(url)` with user input (also SSRF). Use argument arrays, never a string.
- `constantize`, `send`, `public_send`, `Marshal.load`, `YAML.load` on user input.
- XSS: `raw`, `html_safe`, `<%== %>`, `sanitize` with loose allow-lists, `content_tag` with user attributes, JSON embedded in script tags, Markdown rendering without sanitizing.
- Open redirect: `redirect_to params[:return_to]`. Rails raises on external hosts only when `raise_on_open_redirects` is on (default with `load_defaults` 7.0+; check the setting in older or partially upgraded apps), and `allow_other_host: true` turns the check off.
- Path traversal: `send_file`/`File.read` with user-controlled names.

**Authentication and sessions**
- `has_secure_password` or Devise with sane lockout/reset flows; password reset tokens expire (`generates_token_for` in Rails 7.1+); `reset_session` on login; session cookie flags (`secure`, `httponly`, `same_site`); rate limiting on login and reset (`rate_limit` in Rails 7.2+, or rack-attack).
- User enumeration through different error messages or timing on login/reset.

**Config and secrets**
- `config.force_ssl = true` in production (Rails 8.1 generates it, and `config.assume_ssl`, commented out: behind an SSL-terminating proxy such as kamal-proxy enable both); `config.hosts` set; `filter_parameters` covers tokens, secrets, card data; `config/master.key` and `.env` not in git (`git log --all -- config/master.key`); no secrets in `config/*.yml`, JS bundles, or CI logs.
- CSP initializer exists and is not fully commented out. CORS (`rack-cors`) is not `origins "*"` with credentials.
- Debug and admin surfaces: Sidekiq Web, Mission Control Jobs, `/rails/info`, GraphQL introspection, `letter_opener_web`, Flipper UI must sit behind authentication in production.

**File uploads (Active Storage / CarrierWave / Shrine)**
- Validate content type and size server-side; do not trust the filename extension; serve user content from a separate domain or with `Content-Disposition: attachment` for risky types; SVG and HTML uploads are XSS vectors.

**APIs and webhooks**
- CSRF skipped only for token-authenticated JSON endpoints. Webhook endpoints verify signatures with constant-time comparison (`ActiveSupport::SecurityUtils.secure_compare`).
- Rate limits and pagination caps on expensive endpoints. No sensitive fields in serializers by default (allow-list attributes).

## 3. Report format
Deliver a markdown report:

```
# Security audit: <app> (<date>, commit <sha>)
## Summary
Counts by severity. Three-sentence overall assessment.
## Findings
### [High] <title> (file:line)
- Impact: who can do what.
- Evidence: the code or request.
- Fix: minimal diff or code snippet.
- Verified how: test / manual curl.
## Not checked / out of scope
## Quick wins (under 1 hour)
```

Severity: **High** = data of another user/tenant readable or writable, RCE, auth bypass, SQLi. **Medium** = needs a precondition (XSS requiring victim action, weak rate limits, missing CSP). **Low** = hardening. For each High or Medium fix, propose a regression test (a request spec that logs in as user B and tries to read user A's record is the canonical one).

## Rules
- Never run exploit payloads against production or any system the user did not own. Use the local or staging environment.
- Do not paste secrets into the report; reference the file and line.
- Do not mute Brakeman warnings to "clean" the report. If a warning is a false positive, ignore it with a written justification via `brakeman -I`.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
