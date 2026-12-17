# Rails security checklist (copy, tick, attach to the report)

## Authorization
- [ ] Every controller action either authorizes (Pundit/CanCan/Action Policy) or scopes through current_user/tenant
- [ ] `verify_authorized` / `verify_policy_scoped` enabled, skips listed and justified
- [ ] Nested resource ownership verified (parent and child)
- [ ] Background jobs, channels, mailer previews, and rake tasks respect tenant scoping
- [ ] Admin area behind a role check, not only "logged in"
- [ ] Request specs exist for "user B cannot read/update/delete user A's record"

## Input handling
- [ ] No `permit!`; sensitive attributes (`role`, `admin`, `*_id` foreign keys, `plan`) not permitted from params
- [ ] `order`, `group`, `pluck` with user input are allow-listed
- [ ] No string interpolation in SQL fragments
- [ ] No `html_safe`/`raw` on user-controlled data; Markdown sanitized
- [ ] No `constantize`/`send`/`Marshal.load`/`YAML.load` on user input
- [ ] Redirect targets validated

## Sessions and auth
- [ ] Passwords hashed with bcrypt (`has_secure_password`) or Devise defaults; minimum length enforced
- [ ] Reset and invite tokens are single-use, expiring, and compared safely
- [ ] `reset_session` on sign-in; sign-out invalidates server-side
- [ ] Rate limits on sign-in, password reset, OTP, signup
- [ ] 2FA available for admins

## Transport and headers
- [ ] `config.force_ssl = true` and HSTS
- [ ] `config.hosts` configured
- [ ] CSP enabled (start in report-only if needed)
- [ ] Cookies: secure, httponly, same_site lax or strict

## Secrets and data
- [ ] `master.key`/`.env` untracked; history checked for leaked secrets (rotate if leaked)
- [ ] `filter_parameters` includes password, token, secret, api_key, card, ssn
- [ ] Sensitive columns encrypted (`encrypts :field` with Active Record Encryption) where required
- [ ] Logs and error trackers scrub PII

## Dependencies and platform
- [ ] Brakeman clean or each ignore justified
- [ ] bundler-audit clean (and every ignore in `config/bundler-audit.yml` justified)
- [ ] JS audit clean
- [ ] Ruby/Rails on supported versions
- [ ] Dockerfile runs as non-root; no secrets baked into image layers

## Uploads and external calls
- [ ] Upload content-type and size validated; dangerous types served as attachment
- [ ] Outbound HTTP to user-supplied URLs goes through an SSRF guard (block private IP ranges, redirects limited)
- [ ] Webhooks verify signatures
