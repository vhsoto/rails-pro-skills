---
name: rails-auth-authorization
description: Implement or review authentication and authorization in Rails - the Rails 8 authentication generator, Devise, sessions and password resets, Pundit policies, multi-tenant scoping, roles, and request specs that prove access control. Use when adding login, roles/permissions, an admin area, API tokens, or when fixing "users can see each other's data".
---

# Authentication and authorization in Rails

**Task input:** whatever the user supplied with the request (what to build or review). If nothing was given, use the default described below, or ask the user.

Task: what the user asked to build or review. First detect what exists (`grep -n "devise\|pundit\|cancancan\|action_policy\|has_secure_password\|rodauth" Gemfile`, `app/controllers/concerns/authentication.rb`) and **extend it rather than adding a second system**.

## Authentication (who are you?)

**Greenfield, Rails 8+**: use the built-in generator: `bin/rails generate authentication`. It creates `User` (`has_secure_password`), `Session`, `Current`, `SessionsController`, `PasswordsController` (+ mailer), and an `Authentication` concern. Behavior: all controllers require authentication by default; opt out per action with `allow_unauthenticated_access only: %i[new create]`; the current user is `Current.user`. Already generated (checked on Rails 8.1): `rate_limit to: 10, within: 3.minutes, only: :create` on sessions and password resets, email normalization (`normalizes :email_address, with: ->(e) { e.strip.downcase }`), a unique index on `email_address`, and password reset tokens from `has_secure_password` (`find_by_password_reset_token!`, 15-minute expiry, invalid once the password changes). Add on top: password length validation, sign-up, and email verification if you need them. Don't re-add what the generator already wrote.

**Devise** (existing apps, or when you need OmniAuth, lockable, confirmable, 2FA integrations): keep Devise defaults for hashing and token handling; enable `:lockable`, `:confirmable` as needed; set `config.paranoid = true` to avoid account enumeration; customize via controllers/params sanitizer rather than monkeypatching. Never build a parallel login path.

Checklist for any auth system:
- [ ] Passwords: bcrypt via `has_secure_password`; min length 12 recommended; no custom hashing, no password truncation surprises (bcrypt 72-byte limit).
- [ ] `reset_session` (or the generator's new session record) on login to prevent fixation; sign-out destroys the server-side session.
- [ ] Password reset/magic-link tokens: on Rails 8 use the reset token `has_secure_password` provides; otherwise `generates_token_for` (Rails 7.1+) **with a block** that embeds data the reset changes, e.g. `generates_token_for(:password_reset, expires_in: 15.minutes) { password_salt&.last(10) }`. Without the block the token stays valid until it expires, even after the password was changed with it (verified). Single use; same response whether the email exists or not.
- [ ] Rate limit login, reset, signup, and OTP endpoints (`rate_limit` or Rack::Attack, throttle by IP **and** by email).
- [ ] Cookies: `secure`, `httponly`, `same_site: :lax`; `config.force_ssl = true`.
- [ ] 2FA for admins (`rotp` + recovery codes, or passkeys via WebAuthn).
- [ ] Sensitive actions (change email/password, API key creation) re-ask the password.
- [ ] Audit log of sign-ins and permission changes for B2B apps.
- [ ] API tokens: store only a digest (`has_secure_token` gives a raw token; hash it with SHA-256 for lookup), scope them, allow rotation and revocation, compare in constant time.

## Authorization (what may you do?)
Two layers, always both:
1. **Scoping**: you can only *reach* your records. Query through the owner: `current_account.projects.find(params[:id])`. This makes IDOR impossible by construction and returns 404 for others' records.
2. **Policy**: even among reachable records, which actions are allowed (admin vs member vs viewer).

### Pundit pattern
```ruby
# app/controllers/application_controller.rb
class ApplicationController < ActionController::Base
  include Pundit::Authorization
  after_action :verify_authorized,     except: :index, unless: :skip_pundit?
  after_action :verify_policy_scoped,  only:   :index, unless: :skip_pundit?
  rescue_from Pundit::NotAuthorizedError do
    respond_to do |f|
      f.html { redirect_back fallback_location: root_path, alert: "Not allowed." }
      f.json { head :forbidden }
    end
  end
  # Devise controllers skip Pundit. With the Rails 8 authentication generator, add
  # `skip_after_action :verify_authorized` in SessionsController and PasswordsController instead.
  private def skip_pundit? = respond_to?(:devise_controller?, true) && devise_controller?
end

# app/policies/project_policy.rb
class ProjectPolicy < ApplicationPolicy
  def show?    = member?
  def update?  = admin_or_owner?
  def destroy? = owner?
  class Scope < Scope
    def resolve = scope.where(account_id: user.account_ids)   # one scoping rule, reused everywhere
  end
  private
  def member? = record.account.memberships.exists?(user: user)
  def admin_or_owner? = record.account.memberships.exists?(user: user, role: %w[admin owner])
  def owner? = record.account.memberships.exists?(user: user, role: "owner")
end

# controller
def show;   @project = policy_scope(Project).find(params[:id]); authorize @project; end
def update; @project = policy_scope(Project).find(params[:id]); authorize @project; ...; end
```
Notes: default-deny in `ApplicationPolicy` (all methods return false); permit attributes via policy (`permitted_attributes`) when roles can edit different fields; avoid N+1 in policies (preload memberships); policies are plain Ruby: test them directly.

CanCanCan/Action Policy are fine if already present. Don't mix.

### Roles
Start simple: a `role` string/enum on the membership (`owner/admin/member/viewer`), not a global `admin` boolean on users. Only introduce a permission matrix or Rolify when there are real requirements. Never trust role values from params (see rails-security-audit).

### Multi-tenancy
- Single DB with `account_id` on every tenant table, indexed, with a `NOT NULL` constraint; set `Current.account` from the subdomain/path in a `before_action` and scope by it. Consider the `acts_as_tenant` gem or a default scope used **consistently**; remember default scopes don't protect raw SQL, joins, jobs, or channels.
- Pass the tenant id to jobs and re-load within the tenant scope. Check Active Storage blobs and cache keys include the tenant.
- Add a CI test that iterates tenant models and asserts presence of `account_id`.

## Testing access control (non-negotiable)
For every resource, request specs for: anonymous (redirect/401), user of another tenant (404), member without permission (403), allowed role (200/302). Policy specs for role × action matrix:
```ruby
RSpec.describe ProjectPolicy do
  subject { described_class.new(user, project) }
  context "as a viewer" do
    let(:user) { create(:user) }; let(:project) { create(:project) }
    before { create(:membership, user: user, account: project.account, role: "viewer") }
    it { is_expected.to permit_actions(%i[show]) }
    it { is_expected.to forbid_actions(%i[update destroy]) }
  end
end
```
(`permit_actions` comes from pundit-matchers.)

## Review output
List each controller action with: authenticated? scoped? authorized? tested? Flag every "no". Propose the smallest fix first (scoping), then policies.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
