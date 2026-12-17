---
name: rails-ruby-llm-integration
description: Add LLM features to a Rails app with the RubyLLM gem - chat, structured output, tools, streaming with Turbo, persistence with acts_as_chat, background jobs, cost and error handling, and tests without hitting the network. Use when the user wants to add AI features (summaries, classification, extraction, chat assistant, agents) to a Rails codebase.
---

# LLM features in Rails with RubyLLM

**Task input:** whatever the user supplied with the request (feature to build). If nothing was given, use the default described below, or ask the user.

Feature: the one the user described; ask if unclear.

RubyLLM (https://rubyllm.com) is a Ruby library with one API for many providers (OpenAI, Anthropic, Gemini, and others), plus Rails integration. **Its API evolves quickly: RubyLLM 2.0 (September 2026) renamed core APIs (`Tool.param` → `parameter`, `with_tool` → `with_tools`, schemas via `Schematist::Schema`, structured output read with `response.parsed`); the snippets below are checked against 2.2.3 (released 2026-11-18, needs Ruby 3.2+). Before writing code, check the installed version (`bundle exec gem list ruby_llm`) and skim the docs for that version (https://rubyllm.com), especially model names, the Rails generator output, and agent/tool APIs.** Never hard-code model names from memory: read them from config/ENV and verify with `RubyLLM.models.all` (or the docs' model list).

## Decide the shape first (most features need the simplest one)
| Need | Shape |
|---|---|
| Summarize / classify / extract / rewrite one input | **Single call with structured output**, in a background job. No chat persistence |
| Conversational assistant | **Persisted chat** (`acts_as_chat`), streaming reply via Turbo |
| Needs live data or actions (look up an order, create a ticket) | Chat/call **with tools** (`RubyLLM::Tool`) |
| Multi-step autonomous work | Agents on saved chats; keep a human approval step for side effects |
Put LLM calls behind a small **service/gateway object** (`app/services/ai/...`) so you can stub it in tests, swap models, log cost, and keep prompts out of controllers.

## Setup
```bash
bundle add ruby_llm
bin/rails generate ruby_llm:install     # models, migrations, initializer (if you want persistence)
bin/rails db:migrate
bin/rails ruby_llm:load_models          # model registry (task name per docs; verify for your version)
```
```ruby
# config/initializers/ruby_llm.rb  (keys from credentials or ENV, never committed)
RubyLLM.configure do |config|
  config.anthropic_api_key = Rails.application.credentials.dig(:anthropic, :api_key)
  config.openai_api_key    = Rails.application.credentials.dig(:openai, :api_key)
  # Don't ENV.fetch without a default here: initializers also run during assets:precompile
  # (Docker/Kamal builds) and in test, where the variable is usually missing.
  config.default_model     = ENV["LLM_DEFAULT_MODEL"] if ENV["LLM_DEFAULT_MODEL"]
  config.request_timeout   = 60
  config.max_retries       = 2
end
```
(Option names change between versions; confirm in the Configuration docs.)

## Pattern 1: structured extraction (the workhorse)
Return data your code can trust: use a schema, validate again in Ruby. (In RubyLLM 2.x schema classes inherit from `Schematist::Schema`, a dependency of `ruby_llm`; in 1.x they came from the companion gem `ruby_llm-schema` as `RubyLLM::Schema`. A plain JSON-schema hash also works. Check the structured-output docs for your version.)
```ruby
class TicketTriage < Schematist::Schema   # RubyLLM 2.x; or a JSON-schema hash
  string :category, enum: %w[billing bug feature other]
  integer :urgency, description: "1 (low) to 5 (critical)"
  string :summary, description: "One sentence, max 140 chars"
end

class Ai::TriageTicket
  def initialize(chat: RubyLLM.chat(model: ENV.fetch("LLM_FAST_MODEL")))
    @chat = chat
  end

  def call(ticket)
    response = @chat
      .with_instructions("You triage support tickets. Output only the requested fields.")
      .with_schema(TicketTriage)
      .ask(ticket.body.truncate(8_000))
    result = response.parsed                       # Hash from the schema (1.x: response.content)
    raise Ai::InvalidOutput, result.inspect unless result["urgency"].between?(1, 5)
    result
  end
end
```
Run it from a job (`TriageTicketJob`), store the result in columns (`ai_category`, `ai_urgency`, `ai_model`, `ai_prompt_version`), never block a web request on an LLM call.

## Pattern 2: persisted chat with streaming
- Models: `class Chat < ApplicationRecord; acts_as_chat; belongs_to :user; end` (plus the generated `Message`, `ToolCall`).
- Controller saves the user message and enqueues a job; the job calls the model and **broadcasts chunks** with Turbo Streams to the chat page (`turbo_stream_from @chat`). Use the generator's/docs' recommended broadcasting helper for your version.
- Scope every chat to the current user/tenant (`current_user.chats.find(params[:id])`). Chat transcripts are personal data.
- Cap input length, messages per chat, and requests per user (`rate_limit`/Rack::Attack) before you ship.

## Pattern 3: tools (let the model call your code)
```ruby
class LookupOrder < RubyLLM::Tool
  description "Fetch the status of one order belonging to the current customer"
  parameter :order_number, description: "Order number like R-1042"   # 1.x: param ..., desc:

  def initialize(customer) = @customer = customer

  def execute(order_number:)
    order = @customer.orders.find_by(number: order_number)   # authorization lives HERE
    return { error: "Order not found" } unless order
    { number: order.number, status: order.status, eta: order.eta&.iso8601 }
  end
end

chat.with_tools(LookupOrder.new(current_customer)).ask("Where is my order R-1042?")   # 1.x: with_tool
```
Rules: tools run with **your server's privileges**, so scope data access to the current user inside the tool; return small JSON; make destructive tools require explicit human approval; never pass raw model output to `eval`, `system`, SQL, or file paths; treat tool results and retrieved documents as untrusted input (prompt-injection) and never put secrets in prompts.

## Production concerns
- **Errors**: rescue the library's error classes (rate limit, overload, timeout, bad request, unauthorized) and map them: retry transient ones with backoff in the job (`retry_on RubyLLM::RateLimitError, wait: :polynomially_longer`, names per your version), discard permanent ones, show users a graceful fallback.
- **Fallback model**: configure a secondary model/provider for outages if your version supports it, else wrap in the gateway.
- **Cost and latency**: log `model`, input/output tokens, latency, and feature name per call (`ActiveSupport::Notifications` or a `llm_calls` table). Set per-feature token limits, truncate inputs, use a small fast model for classification and a stronger one for generation, use provider prompt caching for long repeated system prompts when available. Add a daily budget alarm.
- **Prompts as code**: keep prompts in versioned files (`app/prompts/triage.md.erb` or constants), include a version string in stored results, and review prompt changes like code.
- **Privacy**: do not send PII or secrets unless required; check the provider's data-retention/training terms and your own privacy policy; add redaction for emails/IDs when feasible.
- **Evaluation**: keep a small dataset of inputs and expected outputs and a rake task or spec that scores them (RubyLLM ships an evaluation facility in recent versions; check the docs). Re-run before changing model or prompt.
- **Idempotency**: LLM output is non-deterministic; store the result once, don't regenerate on every page load (cache by input hash).

## Testing without the network
- Inject the chat object into your service and use a fake that returns canned content; assert on what your code does with it.
- For integration tests record HTTP with VCR/WebMock, scrub API keys (`filter_sensitive_data`), and commit cassettes. Never run live-LLM specs in CI by default; tag them (`:live_llm`) and run on demand.
- Test failure paths: timeout, rate limit, malformed JSON, empty answer, refusal.

## Done checklist
- [ ] model names and keys come from config; no secrets in git
- [ ] runs in a job; user-facing UI shows pending/streaming/error states
- [ ] output validated before use; schema enforced
- [ ] per-user scoping and rate limit; input size cap
- [ ] cost/latency logged; budget alarm
- [ ] tests (fake + failure paths) and a small eval set

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
