# Plan review

A plan review - also called a design review, a DR or a plan CR - judges a
plan - a shape plan, a full plan, or a plan in another shape - before
anything is built on it: whether to start, fix the plan first, run an
experiment first, or go back to design. It
is the plan's version of a code review, modelled on the design reviews of
mature projects - a reviewer who did not write the design, a fixed list of
what to check, and a call that ends it, as Kubernetes runs its
[production readiness review](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md).

`plan-shape.md`, beside this file, is the shape a full plan is held to; a
shape plan is held to the headings it was sent under. The FINDINGS line,
the MUST HAVE and NICE TO HAVE sections, the blockers and the Design,
bycatch and To do tables are `code-review.md`'s, and the colours, the 🧪
UNTESTED finding and "Rules that keep the tags honest" are
`code-review-grading.md`'s; all hold here as written there, and this file says what changes when the thing judged is a plan instead
of a branch.

## A plan in another shape

**A plan review judges any plan, whoever wrote it and in whatever shape** -
a teammate's design doc, an RFC, a plan another tool wrote. A plan is
laid out to `plan-shape.md` when the plan itself shows it: a full plan
whose sections follow that file's list, in its order and under the names
it gives, the divider included, or a shape plan under the headings it was
sent under. Who wrote it, or what tool, never decides it, and such a plan
that lacks one of those sections is still laid out to it, the missing
section a finding as that file makes it. It is held to that file as the
rest of this review gives it. Every other plan is in another shape, and is
held to `plan-shape.md` in three parts:

- **What a plan must say is checked wherever the plan says it**: every rule
  of `plan-shape.md` that asks the plan to state, decide or check something,
  such as the problem, the goals and their checks, the contract, ready-made
  software and the architecture, security, availability and operability,
  the incidents it fixes, a number's query, an inference flagged. A rule it
  breaks is a finding at the colour the same break has in a plan laid out
  to `plan-shape.md`.
- **What costs any reader is checked too**: each rule of "Every line is for
  a human reader" in `plan-shape.md` it breaks is a 🟡.
- **Every section `plan-shape.md` lists that the plan does not have is a
  finding**, so its author sees each one. A section with a check behind it,
  whose content the plan says nowhere, is that check's finding; a section
  with no check behind it, such as the glossary or the divider, is a 🟡,
  and so is one whose content the plan carries under another heading, named
  where it sits.

No other rule of how `plan-shape.md` lays a plan out - the order of its
sections, the format of its commit sections, its notation - is checked in a
plan in another shape: those are that file's own choices, not a reader's
need.

## A cold read

**The reviewer reads the plan file and the code it describes, never the
conversation that produced them.** A plan is read by people who were not in
its discussion, and the review stands in for them. A line that only makes
sense to someone who was there is a finding: 🟡 when the design holds without
it, 🟠 when a decision rests on it.

**A shape plan is read from a saved copy.** It lives only in chat, so the
session writes its text, word for word, to a file in its scratch directory
before the review starts, and the review reads that file - the same copy a
fresh agent is handed.

## Claims are checked, not trusted

**A plan's facts are run, the way a commit's runtime claims are.** Before the
plan's call:

- **Every number**: its query is run again against its data source. A number
  that no longer comes out is a finding; one with no query beside it is too.
- **Every incident status**: Solved and Mitigated are checked against the
  mechanism and the test the plan names, in the code once it exists and in
  the fix's design before it does. A Solved with no mechanism behind it is 🟠.
- **Every "not a problem"**: checked the way the plan says it was.
- **Every promise and every goal**, as `plan-shape.md` asks: each API
  behaviour, each failure the API promises and each invariant names the
  test that pins it, or is written as unpinned; each goal names the check
  that proves it - a test, or a run or a read when no test can - or is
  written as unchecked. Each of these is a 🟠:
  - a promise or a goal left silent;
  - one written as unpinned or unchecked, or proved by a run or a read,
    where a test could pin or prove it;
  - a test or a check no commit section lists.
- **Every invariant's list of paths, and every new record's life**, as
  `plan-shape.md` asks: the reviewer runs the plan's search again, and
  one of its own for the same decision under other names. Each of these
  is a 🟠:
  - an invariant with no list of the paths that can break it, or a list
    with no search beside it;
  - a path the search finds that the list leaves out, or gives neither an
    enforcement nor a reason;
  - a new record whose delete, or the delete of what it refers to, the
    plan leaves silent.

  A shape plan is checked for the list of paths under its invariants and
  for each new record's life, since its contract heading asks for both.
- **The suites the plan names**: a plan that names no suite that already
  exercises what it changes, or names a long one with no time budget, is
  a 🟡.
- **Every new refusal**: one the plan did not read against rollback,
  delete, scale-down and turning the feature off, as the operability
  questions of `plan-shape.md` ask, is a 🟠.
- **Every new responsibility**: has its owner, state, interface and
  departures, as "Responsibilities" in `clean-code.md` gives them - a shape
  plan's bullets give the owner, the state and any departure - with its
  owner checked against the code that owner already holds. Each break is a
  finding on the section that holds the fix and a row of the Design table:
  a responsibility with no owner or a missing field is **DS1**, an owner
  with two reasons to change **DS2**, a piece of state with two writers
  **DS11**, and a departure nobody named the row of the rule it breaks.
- **Every link to a known architecture or to ready-made software**:
  opened, and read for whether it says what the plan says it does.
- **Every product that does the job or comes close**: the reviewer searches
  for ready-made software too, as `plan-shape.md` asks the writer to. Each is
  a 🟠:
  - a plan that says nothing of what it searched;
  - a product that does the job, or its core, that the plan does not name;
  - one it names with no decision recorded on it - adopt it whole, build on
    top of it, borrow only its design, or build our own - and its reason.

  A product that only comes close, and that the plan does not name or names
  with no decision recorded, is a 🟡 in the same way, never a 🟠: "close
  enough" is a judgement, and a 🟠 holds the plan.

**What a shape plan leaves out by design** - numbers, incidents, commits
and tests - is no finding; its headings are checked for what they do say.

A claim the reviewer cannot check itself - a query against a system it
cannot reach, a behaviour only a prototype shows - is 🧪 UNTESTED, with the
three lines `code-review-grading.md` gives every 🧪. A doubt it can name is
a 🟠 RISK (UNVERIFIED), as there.

## What each colour means in a plan

| Tag | In a plan |
|-----|-----------|
| 🔴 **BUG** | The design as written fails a concrete scenario: the state, the sequence, the wrong outcome. |
| 🟠 **RISK** | A check of `plan-shape.md` missing or answered with no reason, a promise or a goal the "Every promise and every goal" check makes 🟠, a product that does the job the "Every product that does the job" check makes 🟠, a status with no mechanism, a decision with no architecture behind it, a number that does not reproduce. |
| 🟡 **QUALITY** | The design holds, but the plan breaks its shape: a section out of place, a line for nobody, a value that goes stale, a TBD entry the plan depends on - or, in a plan in another shape, a rule of "Every line is for a human reader" it breaks, or a section it lacks with no check behind it or whose content it carries elsewhere. |
| ⚪ **NIT** | Wording, ordering, formatting. |

## A finding goes on the section its fix edits

**Each finding sits under the plan section whose edit closes it**, as a CR
puts a finding on the commit that should carry the fix. A problem that spans
sections - an invariant the contract states and no test pins - goes on the
section the fix edits, never on every section it touches. **A finding whose
fix adds what no section of the plan holds** - a section it lacks, a check
it never makes - goes on **S0 · The plan as a whole**.

## The shape of a plan review

**A plan review has a CR's shape, its sections named for a plan**, so the
two read the same from top to bottom. Each section sits under its own
top-level heading, in this order, below the title
`# Repo <repo> plan <plan> plan review` - `<plan>` the plan's file name, or
`shape plan <its topic>` for a shape plan, and the repo named as a CR's
title names it:

1. `# Overview` - what the plan does, in the bullets a CR's overview gives,
   and the Given line: the plan's file, or the saved copy of a shape plan.
2. `# Design` - the table `code-review.md` gives, each row held against the
   planned design, each Work cell naming the plan section that carries the
   fix, as **S6**. There is no Implementation table: a plan has no lines.
3. `# Sections` - `## In short`, one row per heading of the plan, in its
   own order, and `## In detail`, each section with a finding under
   `### S<n> · Section <n> of <total>: <its heading>`, or
   `### S0 · The plan as a whole`, with its FINDINGS
   line and then the MUST HAVE, UNTESTED and NICE TO HAVE sections as
   `code-review.md` gives a commit. One line after the last names the
   sections with no finding and what was checked in them.
4. `# 🎣 Bycatch` - the table `code-review.md` gives, for what the review
   turned up in the code it read that the plan neither changes nor depends
   on.
5. `# To do` - as `code-review.md` gives it, with `## Before it is built` in
   place of `## Before it merges`; a row that edits the plan reads
   `🔧 Fix (plan)` in its Who cell.
6. `# Summary` - the section calls table for Design and Sections; the plan
   call, its bracket naming what holds the build as a branch call's does;
   the plan's FINDINGS line, counting every section's findings, and its
   Full Assessment in the frame of `assessment.md` - the plan's call as the
   Call, a **Plan** Profile, the plan as it stands with Evidence that its
   design does what it claims, and the Fix Profiles and the `Test 🧪`
   Profile `code-review.md` gives a commit.

The In short table:

```
## In short

| # | What the section says | Findings | Call | Blocker |
|---|---|---|---|---|
| **S6** | The fix: a client timeout on the router's pool | 🟠 1 · 🧪 1 | 🔧 Needs fix (two sources for the timeout) | ⛔ Hard: design |
| | **Evidence:** LIKELY · **Size:** medium · **Difficulty:** easy | **Fix 🟠:** one source for the timeout · **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy | | |
```

- **Its rows are the plan's own headings**, numbered **S1**, **S2** in
  plan order: a full plan's sections, as `plan-shape.md` lists them, the
  headings a shape plan was sent under, or the headings of a plan in another
  shape. **S0 · The plan as a whole** comes first when a finding sits on
  it. The second row of each holds the section's Profile and its Fix and
  Test Profiles, as a commit's does.
- **The section calls**, each with its reason in a few words:
  - **✅ Holds** - nothing in the section holds the build.
  - **🔧 Needs fix (<what>)** - a 🔴 or 🟠 an edit to the section fixes.
  - **🧪 Needs a spike (<the run>)** - no 🔴 or 🟠, and a 🧪 only a run or a
    prototype settles.
  - **❌ Back to design (<why>)** - the section's design fails a concrete
    scenario no edit fixes.
- **A blocker in a plan review** is `⛔ Hard: design` for a break whose fix
  edits the planned design, and the kind of what the fix touches otherwise -
  `no test` for a test or a check the plan must add or list under a commit
  section, `doc` for its wording - at the level "Hard and soft merge
  blockers" in `code-review.md` gives.

## The plan's call

**When a full plan's call is ✅ Build it, I can believe it on tests:**
every promise and every goal passes the "Every promise and every goal"
check in "Claims are checked, not trusted". A shape plan names no tests,
so its call promises nothing about them.

The worst finding decides it, in the order ❌, 🔧, 🧪, ✅:

| Call | When |
|---|---|
| `✅ Build it` | no 🔴, 🟠 or 🧪 |
| `🔧 Build after fixes (<the sections>)` | a 🔴 or 🟠 that an edit to the plan fixes |
| `🧪 Build after a spike (<the run or the experiment>)` | no 🔴 or 🟠, and a 🧪: a claim only a run the reviewer could not make, or a prototype, settles |
| `❌ Back to design (<the problem or the architecture>)` | the problem is the wrong one, or the architecture fails a concrete scenario no edit fixes |

**(🍰 No brainer)** may follow ✅ Build it and ❌ Back to design, on the
judgement `assessment.md` gives. **A Plan Profile whose Evidence reads
DOUBTFUL, REFUTED or UNKNOWN never gets ✅ Build it**, as no such Profile
gets a go-ahead in a CR.
