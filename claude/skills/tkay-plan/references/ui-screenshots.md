# Screenshots of UI work show every state the change touches

**Screenshots of UI work - asked for by me, or taken by a run whose work
changes a UI - give every state whose rendering the change touches a
screenshot of its own**: each variant of a changed component, and each
condition it renders differently in: empty, loading, error, populated,
disabled, expanded, a value long enough to wrap or truncate. Find them in
the diff before the first shot: every branch the change adds or edits in
what renders - a condition, a variant, a prop - is a state, and a style it
edits touches every state that style applies to. A state the change leaves
as it was gets none.

- **Each screenshot is captioned with the state it shows**, so a missing
  state shows in the list of captions.
- **What the change touched is boxed in red**, so a reader sees at a glance
  where to look. Before the shot, outline each changed element on the page
  itself - `outline: 3px solid red` with an `outline-offset`, which moves
  nothing on the page - and take the outline off after; a UI that is not a
  web page gets the box drawn on the image. A box goes on what the change
  added or altered, never on the whole screen.
- **When the work has a mockup to match, each caption also names the
  mockup's state it answers**, and a state the build renders differently
  from the mockup says how and why. What is compared is what each state
  holds, never its pixels: the look follows the real code.
- **A state you cannot reach is named, never skipped** - no data that
  triggers it, a backend you cannot make fail: say which state has no
  screenshot and what it takes to reach it.
