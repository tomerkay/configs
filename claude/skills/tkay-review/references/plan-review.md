# Plan review

A plan review - also called a design review, a DR or a plan CR - judges a
plan - a shape plan, a full plan, or a plan in another shape - before
anything is built on it: whether to start, fix the plan first, run an
experiment first, or go back to design. It
is the plan's version of a code review, modelled on the design reviews of
mature projects - a reviewer who did not write the design, a fixed list of
what to check, and a call that ends it, as Kubernetes runs its
[production readiness review](https://github.com/kubernetes/community/blob/master/sig-architecture/production-readiness.md).

`plan-shape.md`, beside this file, is the plan template: a full plan is
held to its sections, a shape plan to "The shape plan's headings" in it.
The Findings and Call cells, the detail of each finding, the blockers and
the Design and bycatch tables are `code-review.md`'s, the To do section
is `code-review-todo.md`'s, and the
colours, the 🧪 UNTESTED finding and "Rules that keep the tags honest" are
`code-review-grading.md`'s; all hold here as written there, and this file
says what changes when the thing judged is a plan instead of a branch.

## A plan in another shape

**A plan review judges any plan, whoever wrote it and in whatever shape** -
a teammate's design doc, an RFC, a plan another tool wrote. A plan is
laid out to `plan-shape.md` when the plan itself shows it: a full plan
whose sections follow that file's list, in its order and under the names
it gives, the divider included, or a shape plan under the headings it
gives one. Who wrote it, or what tool, never decides it, and such a plan
that lacks one of those sections or headings is still laid out to it, the
missing one a finding as that file makes it. It is held to that file as
the rest of this review gives it. Every other plan is in another shape,
and is held to `plan-shape.md` in three parts:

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
  with no check behind it, such as the glossary or the divider, is a 🟡.
  A section whose content the plan carries under another heading is one
  it has: the row's `Found:` line names where it sits, and the heading's
  name is no finding.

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
  - a test or a check no commit section lists, in any plan but a shape
    plan, which has no commit sections.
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
- **The suites the plan names**, in any plan but a shape plan, whose
  headings ask for none: a plan that names no suite that already
  exercises what it changes, or names a long one with no time budget, is
  a 🟡.
- **Every new refusal**: one the plan did not read against rollback,
  delete, scale-down and turning the feature off, as the operability
  questions of `plan-shape.md` ask, is a 🟠.
- **Every new responsibility**: has its owner, state, interface and
  departures, as "Responsibilities" in `clean-code.md` gives them - a shape
  plan's bullets give the owner, the state and any departure - with its
  owner checked against the code that owner already holds. Each break is a
  finding on the part that holds the fix and a row of the Design table:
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
and the tests' code - is no finding; its headings are checked for what they
do say, the name of each test its contract asks for included.
**A heading `plan-shape.md` gives a shape plan that it lacks is a
finding**: that check's finding when a check stands behind the heading, and
a 🟡 when none does, as for Risks, Questions and answers, and TBD. One
whose content stands under another heading is one it has.

A claim the reviewer cannot check itself - a query against a system it
cannot reach, a behaviour only a prototype shows - is 🧪 UNTESTED, with the
three lines `code-review-grading.md` gives every 🧪. A doubt it can name is
a 🟠 RISK (UNVERIFIED), as there.

## What each colour means in a plan

| Tag | In a plan |
|-----|-----------|
| 🔴 **BUG** | The design as written fails a concrete scenario: the state, the sequence, the wrong outcome. |
| 🟠 **RISK** | A check of `plan-shape.md` missing or answered with no reason, a promise or a goal the "Every promise and every goal" check makes 🟠, a product that does the job the "Every product that does the job" check makes 🟠, a status with no mechanism, a decision with no architecture behind it, a number that does not reproduce. |
| 🟡 **QUALITY** | The design holds, but the plan breaks its shape: a section out of place, a line for nobody, a value that goes stale, a TBD entry the plan depends on, a section or a heading it lacks with no check behind it - or, in a plan in another shape, a rule of "Every line is for a human reader" it breaks. |
| ⚪ **NIT** | Wording, ordering, formatting. |

## A finding goes on the part its fix edits

**Each finding sits under the part of the plan whose edit closes it** - a
part being one row of "Against the plan template" below - as a CR puts a
finding on the commit that should carry the fix. A problem that spans
parts - an invariant the contract states and no test pins - goes on the
part the fix edits, never on every part it touches. **A finding whose fix
adds a part the plan lacks goes on that part's own row**, which every
review has. **A finding no row holds goes on T0 · The plan as a whole**, a
row written only then.

## The shape of a plan review

**A plan review has a CR's shape, its sections named for a plan**, so the
two read the same from top to bottom. Each section sits under its own
top-level heading, in this order, below the title
`# Repo <repo> plan <plan> plan review` - `<plan>` the plan's file name, or
`shape plan <its topic>` for a shape plan, and the repo named as a CR's
title names it:

1. `# Overview` - what the plan does, in the bullets a CR's overview gives,
   the Given line: the plan's file, or the saved copy of a shape plan, and
   the Letters line.
2. `# Design` - the table `code-review.md` gives, each row held against the
   planned design, each Work cell naming the part that carries the fix,
   as **T7**. There is no Implementation table: a plan has no lines.
3. `# Against the plan template` - `## In short`, one row per part of the
   template, in the template's order, and `## In detail`, every row under
   `### T<n> · <the part>`, or `### T<n>.<letter> · <the item>` for an
   item of a part, and `### T0 · The plan as a whole` when a finding
   sits on it, each with its `Found:` line - the headings of the plan
   that hold it, or "nowhere" - its `Checked:` line and its findings as
   `code-review.md` gives a commit's; T0 has no `Found:` line. A
   finding's **Where** names the plan's heading and quotes the words it
   is about.
4. `# 🎣 Bycatch` - the table `code-review.md` gives, for what the review
   turned up in the code it read that the plan neither changes nor depends
   on.
5. `# To do` - as `code-review-todo.md` gives it, with
   `### Before it is built` in place of `### Before it merges`; a row that
   edits the plan reads `🔧 Fix (plan)` in its Call cell.
6. `# Summary` - the section calls table for Design and Against the plan
   template, then the
   plan's own row, **P1**, in a table of its own: the plan in a sentence,
   what it costs when it works as designed, the Findings of every
   part, the plan call, its bracket naming what holds the build as a
   branch call's does, and its Blocker; under it, the **Plan** Profile -
   the plan as it stands, with Evidence that its design does what it
   claims - and the Fix Profiles and the `Test 🧪` Profile
   `code-review.md` gives a commit:

   ```
   | # | The plan | What it costs | Findings | Call | Blocker |
   |---|---|---|---|---|---|
   | **P1** | <the plan in a sentence> | <what it costs, or none> | 🟠 1 · 🧪 1 | 🔧 Build after fixes (T6) | ⛔ Hard: design |
   | | **Evidence:** LIKELY · **Size:** medium · **Difficulty:** hard | | **Fix 🟠:** <the fix> · **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy | | |
   ```

The In short table:

```
## In short

| # | The part | What the plan says | Findings | Call | Blocker |
|---|---|---|---|---|---|
| **T7** | The fix | A client timeout on the router's pool | 🟠 1 · 🧪 1 | 🔧 Needs fix (two sources for the timeout) | ⛔ Hard: design |
| | | **Evidence:** LIKELY · **Size:** medium · **Difficulty:** easy | **Fix 🟠:** one source for the timeout · **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy | | |
```

- **Its rows are the template's parts**, numbered **T1**, **T2** in the
  template's order, never the plan's own headings, so every review of a
  kind of plan has the same rows. For a shape plan, they are "The shape
  plan's headings" in `plan-shape.md`; for every other plan, the items of
  the numbered list under "Structure" there.
  **T0 · The plan as a whole** comes first when a finding sits on it.
  What the plan says of a part is read wherever the plan says it, under
  one heading or several. A part the plan lacks keeps its row, which
  reads "nothing" under What the plan says and carries the finding. The
  second row of each holds the part's Profile and its Fix and Test
  Profiles, as a commit's does.
- **Five parts get a row for each item under their own** - the goals,
  the problems, the contract's promises, the known incidents and the
  commit sections - numbered **T2.a**, **T2.b**, so each item has its
  own call, and every other part gets one row. The part's own row holds
  what concerns the part as a whole. A shape plan's goals, problems and
  promises get their rows the same way, under the heading that holds them.
- **The part calls**, each with its reason in a few words:
  - **✅ Holds** - nothing in the part holds the build.
  - **🔧 Needs fix (<what>)** - a 🔴 or 🟠 an edit to the part fixes.
  - **🧪 Needs a spike (<the run>)** - no 🔴 or 🟠, and a 🧪 only a run or a
    prototype settles.
  - **❌ Back to design (<why>)** - the part's design fails a concrete
    scenario no edit fixes.
- **A blocker in a plan review** is `⛔ Hard: design` for a break whose fix
  edits the planned design, and the kind of what the fix touches otherwise -
  `no test` for a test or a check the plan must add or list under a commit
  section, `doc` for its wording - at the level "Hard and soft merge
  blockers" in `code-review.md` gives.

## The plan's call

**When a full plan's call is ✅ Build it, I can believe it on tests:**
every promise and every goal passes the "Every promise and every goal"
check in "Claims are checked, not trusted". A shape plan names its tests
but has no commit sections to deliver them, so its call promises nothing
about them.

The worst finding decides it, in the order ❌, 🔧, 🧪, ✅:

| Call | When |
|---|---|
| `✅ Build it` | no 🔴, 🟠 or 🧪 |
| `🔧 Build after fixes (<the parts>)` | a 🔴 or 🟠 that an edit to the plan fixes |
| `🧪 Build after a spike (<the run or the experiment>)` | no 🔴 or 🟠, and a 🧪: a claim only a run the reviewer could not make, or a prototype, settles |
| `❌ Back to design (<the problem or the architecture>)` | the problem is the wrong one, or the architecture fails a concrete scenario no edit fixes |

**(🍰 No brainer)** may follow ✅ Build it and ❌ Back to design, and
**(🐇 Rabbit hole)** may follow every call, both on the judgement
`assessment.md` gives. **A Plan Profile whose Evidence reads DOUBTFUL,
REFUTED or UNKNOWN never gets ✅ Build it**, as no such Profile gets a
go-ahead in a CR.
