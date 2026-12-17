---
name: rails-testing-tdd
description: Write and fix Rails tests with RSpec or Minitest using red-green-refactor - request specs, model specs, system tests, factories, time and HTTP stubbing, job and mailer assertions, and flaky-test triage. Use when adding a feature test-first, writing tests for existing code, or when the suite is slow or flaky.
---

# Rails testing and TDD

**Task input:** whatever the user supplied with the request (feature, file, or failing test). If nothing was given, use the default described below, or ask the user.

Detect the framework first: `ls spec test`, check the Gemfile for `rspec-rails`, `factory_bot_rails`, `shoulda-matchers`, `capybara`, `webmock`, `vcr`, `timecop`. **Follow the project's existing conventions**; do not introduce a second framework or fixture style.

## Red → Green → Refactor (the loop to follow when building features)
1. **Red**: write the smallest failing test that states the behavior from the outside (request/system level for user-visible behavior, model/service level for rules). Run it; **confirm it fails for the right reason** (a missing route is not the same as a wrong value).
2. **Green**: write the minimum code to pass. Resist designing ahead.
3. **Refactor**: with tests green, clean up (extract, rename, remove duplication). Run the whole relevant suite.
4. Commit in small steps. One behavior per test; the test name reads as a sentence.

When asked to write tests for existing code: first read the code and its callers, list the behaviors and edge cases (nil, empty, boundaries, permissions, errors), then write characterization tests before refactoring.

## What to test at which level
| Level | Use for | Tools |
|---|---|---|
| Model/unit | validations with real rules, scopes, domain methods, state machines | RSpec `describe`, factories; avoid testing Rails itself (`validates :name, presence` alone) |
| Service / PORO | business logic | plain object tests; inject collaborators |
| Request (preferred over controller specs) | routing, params, auth, status, JSON/HTML, redirects, authorization | `type: :request` / `ActionDispatch::IntegrationTest` |
| System | critical user journeys only (signup, checkout), JS/Turbo behavior | Capybara + headless Chrome; keep few |
| Job / mailer | enqueue and perform behavior | `have_enqueued_job`, `perform_enqueued_jobs`, `ActionMailer::Base.deliveries` |
| Policy | authorization matrix | Pundit policy specs, one per role |

Pyramid: many fast unit/request tests, a handful of system tests.

## Patterns that make tests good
- **Arrange-Act-Assert**, visible in the test. Prefer explicit setup in the test over deep `let` chains and `before` blocks you must scroll to understand.
- Factories: minimal valid default, **traits** for variants (`create(:order, :paid)`), `build_stubbed` when persistence isn't needed, never rely on seeds. Don't create more records than the test needs.
- Assert behavior, not implementation: check response, DB state, enqueued jobs, sent emails; avoid `expect(obj).to receive(:private_helper)` unless it is a boundary (external API client).
- Boundaries only for mocks: external HTTP (WebMock, VCR cassettes scrubbed of secrets), clock (`travel_to`/`freeze_time`), randomness. Never mock the database or the model under test.
- Authorization: for every endpoint test the happy path **and** a different user (or anonymous) getting 403/404/redirect.
- Time: always `travel_to` for anything with dates; never `sleep` in tests.
- Request spec skeleton:
```ruby
RSpec.describe "Projects", type: :request do
  let(:user) { create(:user) }
  before { sign_in user }

  describe "POST /projects" do
    it "creates the project for the current user" do
      expect {
        post projects_path, params: { project: { name: "Atlas" } }
      }.to change { user.projects.count }.by(1)
      expect(response).to redirect_to(project_path(Project.last))
    end

    it "re-renders with errors (422) when invalid" do
      post projects_path, params: { project: { name: "" } }
      expect(response).to have_http_status(:unprocessable_content) # :unprocessable_entity on Rack < 3.1
    end

    it "does not let user B read user A's project" do
      other = create(:project)
      get project_path(other)
      expect(response).to have_http_status(:not_found)
    end
  end
end
```
- Minitest equivalent: `ActionDispatch::IntegrationTest`, fixtures or factories per project convention, `assert_difference`, `assert_enqueued_with`, `assert_response :unprocessable_content` (`:unprocessable_entity` on Rack < 3.1).

## Flaky and slow test triage
Flaky: (1) run the single test 50 times (`for i in $(seq 50); do bundle exec rspec path:LINE || break; done`), (2) run with the same seed (`--seed N`) and bisect order dependence (`rspec --bisect`), (3) usual suspects: time (`Time.now` without freezing), ordering (`.first` without `order`), shared state/globals/class attributes/`Current`, async JS in system tests (use Capybara's waiting matchers like `expect(page).to have_content` instead of `sleep` or `find` without wait), leaked WebMock stubs, parallel DB collisions, unique-constraint collisions from sequences.
Slow: `--profile 10` to list slowest examples; replace `create` with `build_stubbed`, reduce system tests, avoid loading the whole graph in factories, use `before(:all)` only for read-only data, enable parallel tests (`parallelize(workers: :number_of_processors)` in Minitest, `parallel_tests` for RSpec), and stub external calls.

## Done criteria
- Failing test first was observed (state it in your summary).
- Full affected spec files pass; run the broader suite if models/routes/shared code changed.
- No `skip`/`pending` left behind, no focused `fit`/`:focus`/`it.only` equivalents, no commented-out tests.
- Report: tests added (names), commands run, result, coverage gaps you chose not to cover and why.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
