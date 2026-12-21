# Fixing what a review found

**When I hand you a review to fix - a CR, an MR's review threads, a bot's
summary - the target is a correct branch, never a clean review.** A fix that
brings a bug of its own is worse than the finding it closed: the finding was
named and visible, the new bug is neither.

## What gets fixed

- **A review with a To do list is worked from it, top to bottom**, and
  nothing beyond it, each row by its mark: a row marked blocking or
  optional is fixed, as the finding it points to writes the fix out, or
  written as the new commit it names; a row that asks for a run, not a
  code change, is run and its result reported; a row marked as needing my
  decision - a decision, a large run, a run that needs what only I have -
  is asked as a question, with the review's options and its
  recommendation, and waits for my answer - never picked for me. A
  review names in one line, above its To do, which section or column is
  which mark; a row that is both counts as needing my decision. The list
  already holds the set the next bullet gives, with what is not built yet
  and the runs.
- **Any other review - an MR's threads, a bot's summary - is fixed for
  what it says blocks the merge, and the cheap rest**, unless I name a
  narrower set: every optional finding whose fix is cheap; every finding
  outside the change that the review offers a fix for, fixed when its fix
  is rated at least LIKELY, easy or super easy and medium or smaller, and
  otherwise asked as "fix it now or leave it?" - a large or hard one is
  always mine; every finding outside the change that asks for a check,
  run when the check is rated small or medium and otherwise asked as "run
  it now or leave it?" - a large one, or one that needs what only I have,
  is always mine; and every one the review leaves for later whose fix, or
  whose check, is cheap.
  **A fix is cheap when the review rates it super easy, or small and easy,
  with evidence at least CONFIDENT**: an optional fix the review only
  believes would work is not made untried, and not asked about either.
  **A check is cheap when the review rates it super easy, or small and
  easy, and it needs nothing only I have.** A fix or a check the review
  gives no rating for is asked about, never assumed cheap.
  Anything else optional is left unfixed, listed, and fixed only when I
  ask for it: every extra fix is one more chance at a new bug. A fix for a
  finding outside the change is a commit of its own.
- **Each finding is checked before it is fixed.** One the code shows is
  wrong, or whose fix would not close it, is left unfixed and named, with
  why.
- **A review that does not say which findings block is asked about, never
  guessed.**
- **A design choice where both sides are valid, and anything that may be
  intentional, is shown and waits**, even when I said to fix the blockers: a
  finding that questions a choice does not settle it.

## How each fix is made

- **A finding's written-out fix is where you start, not an order.** It is
  checked against the two questions below before it is applied.
- **Every fix is the smallest, plainest change that closes its finding** -
  delete, reorder, rename, add the missing guard or the missing call: a
  change a reader verifies at a glance. One that needs a new mechanism, a new
  code path or a restructure, or that touches code the finding never named,
  is shown and waits.
- **A fix that gives a piece of state a second writer, or adds state of
  its own, is a new mechanism, however small its diff and whoever wrote
  it out** - the reviewer included. What it shows includes who writes the
  state today, who would after the fix, and what happens when the two
  write from reads taken at different moments.
- **Every fix answers two questions as it is made: does it do what it claims,
  and did it break anything around it?** Trace what it touches - its callers,
  the paths beside it, the rest of the branch - and run what can be run.
  Striking the finding answers neither.
- **A fix that fails either question gets one easy fix of its own, or it
  stops**: name the finding, what the fix failed to do or broke, and the
  options as you see them. A hard fix is never stacked on top of it.
- **A finding closes only because the code got better.** Never close one by
  arguing it down, softening its severity, or deleting the test, check or log
  that exposed the problem.

Which commit each fix belongs in is `commit-boundaries.md`'s.
