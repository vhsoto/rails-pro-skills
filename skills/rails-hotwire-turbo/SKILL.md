---
name: rails-hotwire-turbo
description: Build and debug Hotwire features in Rails - Turbo Drive, Turbo Frames, Turbo Streams (including broadcasts), Turbo morphing page refreshes, and Stimulus controllers - with correct HTTP status codes and testing. Use when adding interactive UI without writing a SPA, when forms or frames misbehave, or when migrating jQuery/React widgets to Hotwire.
---

# Hotwire (Turbo + Stimulus) in Rails

Default stance: server-rendered HTML first. Add Turbo behavior with the least machinery that works, in this order: **plain links/forms (Turbo Drive) → Turbo Frame → Turbo Stream → morph refresh → Stimulus for client-only behavior**. Reach for a JS framework only for truly client-heavy widgets.

## Turbo Drive: the non-negotiable rules
- Form submissions must respond with a **redirect** on success and **422 when re-rendering the form with errors** (`status: :unprocessable_content` on Rack 3.1+; `:unprocessable_entity` on older Rack, which Rack 3.1+ still accepts with a deprecation warning); otherwise Turbo ignores the response or shows nothing. The Turbo handbook expects a **303** after a non-GET submission, but `redirect_to` answers **302 by default**: pass `status: :see_other`, at least after `PATCH`/`PUT`/`DELETE` as the Rails 8.1 scaffold does for `update` and `destroy` (a 302 after a real `DELETE` request makes `fetch` repeat the `DELETE` on the redirect target). Custom controllers often forget both.
  ```ruby
  if @post.update(post_params) then redirect_to @post, status: :see_other else render :edit, status: :unprocessable_content end
  ```
- Use `data: { turbo_confirm: "Sure?" }` and `button_to ... method: :delete` instead of custom JS for confirms and non-GET links.
- Opt out per element when needed: `data: { turbo: false }` (file downloads, third-party OAuth redirects).
- Scripts that must run on every navigation belong in Stimulus controllers, not `DOMContentLoaded`.
- Preserve elements across navigations with `data-turbo-permanent` (needs a stable id), e.g. audio players.

## Turbo Frames: scoped navigation and lazy loading
- A `<%= turbo_frame_tag dom_id(@post) do %>` region updates itself when a link/form inside it is followed; the response must contain a frame with the **same id** (extra page chrome is discarded).
- Lazy load: `turbo_frame_tag "comments", src: post_comments_path(@post), loading: :lazy` with an inline placeholder.
- Break out: `data: { turbo_frame: "_top" }` on the link/form to navigate the whole page; target another frame by id with `data: { turbo_frame: "details" }`.
- "Content missing" error = response lacked a matching frame id. Check the id and that the layout isn't swallowing it.
- Inline edit pattern: show partial wrapped in a frame, `edit` view renders the same frame with the form, `update` redirects back to `show`.

## Turbo Streams: multi-target updates after a form submit or from the server
Respond to a form with streams (`format.turbo_stream` or `create.turbo_stream.erb`):
```erb
<%= turbo_stream.prepend "comments", @comment %>
<%= turbo_stream.update "comment_count", html: pluralize(@post.comments.count, "comment") %>
<%= turbo_stream.replace dom_id(Comment.new, :form), partial: "comments/form", locals: { comment: Comment.new } %>
```
Actions: append, prepend, replace, update, remove, before, after, refresh. Always keep an HTML fallback (`format.html { redirect_to @post }`).
Broadcasting over WebSockets/SSE (Action Cable, Solid Cable in Rails 8):
- View: `<%= turbo_stream_from @post %>` (the stream name is **signed**; don't build names from user input).
- Model: `broadcasts_to ->(comment) { comment.post }`, or `after_create_commit -> { broadcast_prepend_later_to post, target: "comments" }`. Use the `_later` variants so rendering happens in a job, not in the request.
- Broadcast **per-user-sensitive** content only to streams scoped by the signed identifier of the user/tenant; partials rendered in jobs have no `current_user`, so pass data explicitly.

## Morphing page refreshes (Turbo 8)
```erb
<%# layout head %>
<%= turbo_refreshes_with method: :morph, scroll: :preserve %>
```
- Model: `broadcasts_refreshes` (or `broadcasts_refreshes_to`) → clients re-fetch the page and morph the DOM, preserving scroll and focus, with almost no per-action stream code. Great for dashboards and lists.
- Exclude volatile client state from morphing with `data-turbo-permanent` (stable id needed); `data-turbo-track` is for asset reloads, not morphing. Refresh debounce is built in.
- Prefer morph refresh when many parts of a page change; prefer targeted streams when one small part changes and the page is heavy.

## Stimulus: small, reusable behavior
- One controller per behavior (`app/javascript/controllers/clipboard_controller.js`), named by what it does. Wire with `data-controller`, `data-action="click->clipboard#copy"`, `data-clipboard-target="source"`, values (`data-clipboard-delay-value="500"`), CSS classes API, outlets for cross-controller calls.
- Always clean up in `disconnect()` (timers, observers, third-party widgets): Turbo caches and re-connects controllers.
- No global state, no direct DOM queries outside the element's scope, no fetching HTML manually when a Frame/Stream can do it.
- Skeleton:
```js
import { Controller } from "@hotwired/stimulus"
export default class extends Controller {
  static targets = ["source", "button"]
  static values = { delay: { type: Number, default: 1500 } }
  copy() {
    navigator.clipboard.writeText(this.sourceTarget.value)
    this.buttonTarget.disabled = true
    this.timeout = setTimeout(() => (this.buttonTarget.disabled = false), this.delayValue)
  }
  disconnect() { clearTimeout(this.timeout) }
}
```

## Debugging checklist
1. Network tab: is the response status 200/303/422 as expected? Is the content type `text/vnd.turbo-stream.html` for streams?
2. Frame problems: matching ids, `data-turbo-frame` target, layout wrapping.
3. Stream not arriving: `turbo_stream_from` rendered on the page? Cable adapter configured for production (`config/cable.yml`: solid_cable or redis, not async)? Is the job queue running (the `_later` broadcasts)?
4. Double submits: `data: { turbo_submits_with: "Saving..." }` and disabled buttons.
5. JS not firing after navigation: move to Stimulus; check `turbo:load` vs `connect()`.
6. Console: `Turbo.session.drive = false` temporarily to see if Drive is the cause.

## Testing
- Request specs: `post comments_path, params: ..., as: :turbo_stream` → assert `response.media_type == Mime[:turbo_stream]` and the stream tags in `response.body`.
- Broadcasts: `assert_turbo_stream_broadcasts` (turbo-rails test helpers) or assert the job enqueued.
- System tests (Capybara): assert user-visible results with waiting matchers; never assert on animation timing.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.
