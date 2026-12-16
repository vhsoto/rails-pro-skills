---
name: rails-refactor-fat-model
description: Refactor fat models and fat controllers in Rails safely - characterization tests first, then extract query objects, service/command objects, form objects, concerns, and value objects with small reversible commits. Use when a model or controller is hundreds of lines, callbacks are tangled, or the user asks to clean up or restructure Rails code.
---

# Refactoring fat Rails code safely

**Task input:** whatever the user supplied with the request (file or class to refactor). If nothing was given, use the default described below, or ask the user.

Target: the file or class the user named. Refactoring means **behavior stays identical**. If behavior must change, that is a separate commit.

## 0. Safety net (no tests, no refactor)
1. Run the existing tests for the target; record the result.
2. Measure the problem: lines, number of callbacks, number of public methods, distinct responsibilities (`wc -l`, `grep -c "before_\|after_" file`, `bundle exec rubocop --only Metrics`).
3. If coverage of the behavior you will touch is thin, write **characterization tests** first: call the existing code with realistic inputs and assert what it does today (even if odd). Include the callbacks' side effects (emails, jobs, counters, timestamps).
4. Commit the tests alone.

## 1. Diagnose which smell it is
| Smell | Extraction |
|---|---|
| Long chains of `where`/`joins`/`scope` definitions, report-like queries | **Query object** (`Orders::OverdueQuery.new(relation).call`) or well-named scopes |
| A controller action orchestrating several models, transactions, emails | **Service / command object** (`Orders::Place.call(user:, cart:)`) returning a result object |
| Form with fields from several models, or validations that depend on context | **Form object** (`ActiveModel::Model` + `ActiveModel::Attributes`) |
| Callbacks that send emails, call APIs, or update other models | Move to the service that owns the workflow; keep only data-integrity callbacks (normalization, defaults) in the model |
| Related group of attributes with behavior (money, address, date range) | **Value object** (`Data.define` or a PORO), optionally `composed_of`/`attribute` type |
| 400 lines of unrelated methods in one class | Split by **role** into concerns *only if each concern is cohesive and testable alone*; otherwise extract a collaborator object. A concern that just moves lines out is a smell, not a fix |
| Presentation logic in models (`formatted_price`, `status_badge`) | Presenter/decorator or ViewComponent / helper |
| State flags and transition logic (`status` strings, `if status ==`) | enum + explicit transition methods, or a state machine gem if the team already uses one |
| Permissions logic inline | Policy objects |

## 2. Refactor in tiny steps (each commit green)
1. Extract Method inside the class (names from the domain, not the implementation).
2. Move the method to the new object, keep the old method delegating (`delegate :x, to: :service`) so callers don't change yet.
3. Update callers one by one; remove the delegating shim last.
4. Run the tests after **every** step. If a step turns red and the cause isn't obvious in 2 minutes, revert that step and take a smaller one.
5. Don't mix in renames across the codebase, formatting sweeps, or gem upgrades.

## Service object conventions (keep it boring)
```ruby
module Orders
  class Place
    Result = Data.define(:success?, :order, :error)

    def self.call(...) = new(...).call

    def initialize(user:, cart:, payment_gateway: Payments::Gateway.new)
      @user, @cart, @payment_gateway = user, cart, payment_gateway
    end

    def call
      order = nil
      Order.transaction do
        order = @user.orders.create!(items: @cart.items, total_cents: @cart.total_cents)
        @cart.clear!
      end
      OrderMailer.confirmation(order).deliver_later          # after the transaction
      Result.new(success?: true, order: order, error: nil)
    rescue ActiveRecord::RecordInvalid => e
      Result.new(success?: false, order: nil, error: e.message)
    end
  end
end
```
- One public method (`call`), explicit dependencies in the initializer, returns a result (not a boolean plus side effects), no hidden global state, side effects outside the DB transaction.
- Don't create a service for a one-line `save`. Rule of thumb: extract when the workflow touches 2+ records/systems or has non-trivial branching.
- Avoid generic names (`Manager`, `Handler`, `Helper`, `Processor`): name the business action.

## Callbacks: what stays, what goes
Keep: normalizing attributes (`before_validation`), setting defaults, maintaining integrity within the same record. Move out: anything that talks to another system, sends messages, or touches other aggregates. Use `after_commit` (never `after_save`) when a callback must enqueue work.

## What to avoid
- "God concern" shuffling, metaprogramming to DRY up two similar classes, generic base classes with one subclass, and deep inheritance.
- Premature abstraction: two duplications are not a pattern. Wait for the third.
- Changing public interfaces used by other apps/engines/jobs without checking `grep -rn` across `app lib config spec` and background job arguments already enqueued.

## Report
Before/after metrics (lines per class, callbacks, public methods), the list of extracted objects with their one-line responsibility, tests run, and anything deliberately left for later.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
