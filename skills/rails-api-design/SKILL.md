---
name: rails-api-design
description: Design and build JSON APIs in Rails - routing and versioning, authentication with tokens, serializers, error format, pagination, rate limiting, idempotency keys, webhooks, OpenAPI docs, and request specs. Use when adding or reviewing API endpoints, mobile or third-party integrations, or exposing webhooks.
---

# JSON API design in Rails

Match what exists first (`config/routes.rb`, `app/controllers/api`, serializer gem: Jbuilder, Alba, Blueprinter, ActiveModel::Serializers). New code follows the established pattern unless the user asks otherwise.

## Structure
- Namespaced and versioned routes: `namespace :api do namespace :v1 do resources :projects end end`; base controller `Api::V1::BaseController < ActionController::API` (or `ApplicationController` with `protect_from_forgery with: :null_session` **only** for token-authenticated endpoints; never disable CSRF protection on cookie-authenticated routes).
- Resources and standard verbs; plural nouns; nested only one level; actions beyond CRUD as sub-resources (`POST /orders/:id/cancellation`) rather than verbs in paths.
- Status codes: 200/201 (`Location` header on create)/204, 400 malformed, 401 unauthenticated, 403 forbidden, 404 not found **(also for other tenants' records)**, 409 conflict, 422 validation, 429 rate-limited. Never 200 with an error body.
- Version only for breaking changes; prefer additive changes (new optional fields) and document deprecations with a sunset date header.

## Authentication
- First-party SPA/mobile: session cookie (with CSRF) or short-lived tokens; third-party: API keys or OAuth2 (`doorkeeper`). Store only token digests, support rotation/revocation, scopes, `last_used_at`.
- Authenticate in a `before_action` on the base controller; authorize per action (see rails-auth-authorization).
- Send tokens in `Authorization: Bearer`, never in URLs (they end up in logs).

## Request handling
- Strong params with `params.expect` (Rails 8) or `require/permit`; reject unknown/invalid types with 422 and a clear message.
- Validate in models/form objects; render errors in one consistent shape:
```json
{ "error": { "code": "validation_failed", "message": "Name can't be blank",
             "details": { "name": ["can't be blank"] }, "request_id": "..." } }
```
Implement once with `rescue_from ActiveRecord::RecordNotFound`, `ActiveRecord::RecordInvalid`, `ActionController::ParameterMissing`, `Pundit::NotAuthorizedError` in the base controller; unexpected errors return a generic 500 body and are reported to the error tracker; never leak stack traces.
- **Pagination** on every list: cursor-based (`?after=<id>&limit=50`, max limit enforced) for large or changing data; page/offset only for small sets. Return pagination metadata or `Link` headers. Gems: pagy.
- Filtering/sorting: allow-list fields (`order(params[:sort])` is an injection risk); document them.
- Timestamps ISO 8601 in UTC; ids as strings if clients are JS (avoid precision loss in 64-bit ints); money as integer minor units plus currency code.

## Serialization
- Explicit allow-list of attributes per resource; never `render json: record` (leaks every column, including future ones). Include related data via explicit includes with eager loading (rails-n-plus-one-performance).
- Use a stable envelope only if you need metadata: `{ "data": [...], "meta": {...} }`.

## Reliability
- **Idempotency keys** for POSTs that create money-moving or side-effecting resources: client sends `Idempotency-Key`; store key + request hash + response in a table with a unique index; replay the stored response on retry, 409/422 if the same key is used with a different payload.
- **Rate limiting**: Rails 7.2+ `rate_limit to: 100, within: 1.minute, by: -> { current_token.id }` or Rack::Attack; return 429 with `Retry-After`.
- Timeouts on outgoing calls; slow work goes to jobs and the API returns 202 with a status URL.
- Conditional GET (`stale?`) for cacheable resources.
- Optimistic locking (`lock_version`) and `If-Match` for concurrent edits when needed.

## Webhooks
Outgoing: sign payloads (HMAC SHA-256 over timestamp + body), include event id and timestamp, retry with backoff in a job, expose delivery logs. Incoming: verify signature with constant-time compare (`ActiveSupport::SecurityUtils.secure_compare`) **before** parsing, reject old timestamps, store event ids to deduplicate (at-least-once delivery), respond 2xx quickly and process in a job.

## Docs and contract
Generate OpenAPI from request specs (`rswag`) or maintain a spec file validated in CI (`committee` or `openapi_first`). Docs must include auth, errors, pagination, rate limits, and examples.

## Request spec template
```ruby
RSpec.describe "API v1 projects", type: :request do
  let(:user)  { create(:user) }
  let(:token) { create(:api_token, user: user).raw_token }
  let(:headers) { { "Authorization" => "Bearer #{token}", "Accept" => "application/json" } }

  it "lists only my projects, paginated" do
    mine = create_list(:project, 3, owner: user); create(:project)
    get "/api/v1/projects", params: { limit: 2 }, headers: headers
    expect(response).to have_http_status(:ok)
    expect(response.parsed_body["data"].size).to eq(2)
  end

  it "rejects missing token with 401 and JSON body" do
    get "/api/v1/projects"
    expect(response).to have_http_status(:unauthorized)
    expect(response.parsed_body.dig("error", "code")).to eq("unauthenticated")
  end

  it "returns 404 for another user's project" do
    get "/api/v1/projects/#{create(:project).id}", headers: headers
    expect(response).to have_http_status(:not_found)
  end
end
```

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
