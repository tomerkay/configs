# A goal on a plan

**When I ask for a goal on a plan file - "give me a goal on <plan>.md",
or a goal picked from the offer "Offering the next stage" in `SKILL.md`
gives - build it as `goal-run.md` says, with this file as the work's
part.** A goal is nightly only when I ask for a nightly goal or pick one
from that offer; any other is a live one. "Executing a plan" in
`SKILL.md` holds for a live goal exactly as it holds by day, its stop
included: a hole stops the run and is asked. In a nightly goal it holds
but for that stop: nobody is there to answer it.

## Before the goal is written

1. **The plan's commit guide is the work**, its order a recommendation.
2. **Hunt for holes while I am awake, when I took the hunt** - it is one
   of the slow checks `goal-run.md` puts to me. Declined, a hole the run
   meets is taken as "What the run adds" says, and one it never meets -
   a path the plan's list leaves out, which nobody builds - stays
   unseen. A fresh subagent invokes this skill first and reads the plan
   against the code, looking for what "Executing a plan" stops for. It
   also runs again, against the code, the search the plan names under
   each invariant of its contract, and one of its own for the same
   decision under other names: a path the plan's list leaves out is a
   hole. It gets the plan and the repo, and nothing of this
   session's reasoning. What it finds is put to me before the goal, and the
   goal comes once each is settled.
3. **The `/goal` line opens with the word `LFG!`**, before everything
   `goal-run.md` puts in it: `/goal LFG! <the rest of the line>`.

## What the run adds

- **Follow the commit guide as a guide**, each section with the tests it
  lists. When the work shows its order or cut is wrong, reorder, merge or
  split the commits not yet made as "Executing a plan" says, and never
  force a commit to fit the written order: a section may also land as
  more than one commit - a refactor ahead of it, or its work split in
  two. Each departure is a decision made without asking, never a stop,
  recorded in the plan's commit guide and in "Decided while executing".
- **Hold a desired target the same way**: when the code shows an
  artifact the plan names as a target wrong in any way, build what the
  code calls for and record the departure in "Decided while executing",
  never a stop.
- **A hole "Executing a plan" would stop for is a choice left to me.**
  Write it into the plan with its scenario, options and recommendation. A
  live goal asks me and waits. A nightly goal takes it as `goal-run.md`
  says a nightly goal takes a choice left to me: the sections that do not
  depend on it are built first, then the recommended option and every
  section resting on it, as one range of commits at the top, each named in
  "Decided while executing". Only a choice no revert can undo stops the
  sections that need it.
- **The list of decisions made without asking is the plan's "Decided while
  executing"**, and every CR subagent also gets the plan, to check each
  decision against the architecture it follows.
