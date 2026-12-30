# Code Review Standards

**Read `severity.md` before the first finding, and `clean-code.md` and
`security.md` too in every review but a doc review.** The last two define
clean code, and `severity.md` how bad a departure is; this file says how
to report one.

**`code-review-grading.md`, beside this file, is read before the code, in
every review**: it says how a finding is graded and what to inspect.
**`code-review-cases.md` is read when one of its cases applies**: a CR
over several repos, a CR asked for on a link, a repeat
CR, or a CR after an earlier one's fixes.

## How I Want Code Reviews Done

A code review (CR) is of production code: report every problem you find, plainly and at its real severity.

## The branch is what ships, not the commits

**The target of a review is the final outcome: the tree at the top of the
branch, merged into its base.** Commits are how that outcome is reached and
read, never a target of their own: the worst review is every commit
marked `✅ Ship it` while the branch as a whole is broken.

- **Read the whole branch first, as one change**: `git diff
  <merge-base>..HEAD`, before judging any commit's part in it.
- **Judge the outcome at HEAD**: does the merged result work, does every piece
  the branch adds join up, does it do what the branch set out to do. A defect
  that lives in no single commit - two commits that pass alone and break
  together, a change no later commit finishes - is still a finding, on the
  commit that should carry the fix, so that commit's call blocks. One that
  lives between two repos is a seam finding instead, as "A CR over several
  repos" in `code-review-cases.md` says.
- **The commit calls never read greener than the outcome.** If the branch
  at HEAD is broken, at least one row of the In short table is none of
  `✅ Ship it`, `👌 Fixed later`, `🪓 Split`, `📝 Reword`,
  `📭 Missing description` and `🔀 Squash into`: a fix that HEAD does not
  hold is no fix. A break at a seam is the exception: it holds the repo
  through its change row, and the commits keep the calls their own
  findings give them.
- **Squash when it makes the outcome clearer.** When reading the commits apart
  hides what the branch does - steps that only make sense together, a commit
  that is broken until a later one lands, a split that leaves the reader to
  assemble the change in their head - recommend `🔀 Squash into` even when no
  commit got anything wrong. A commit earns its place by making the outcome
  easier to understand or to bisect. The review recommends
  every squash and split.

## The CR's sections

**Every CR has the same sections, in this order, each under its own
top-level heading, below the title "The overview" gives, whatever the
branch and whatever it was given:**

1. `# Overview` - what the branch does; see "The overview".
2. `# Changes` - one row per thing the branch does, judged as it lands;
   see "The changes".
3. `# Goals` - whether the branch delivers the outcomes its spec asked
   for; see "The spec tables".
4. `# Contract`, `# Readiness`, `# Incidents` - whether it keeps the
   promises its spec makes for the running software; see "The spec
   tables". *Judges running code.*
5. `# Design` and `# Implementation` - every rule of `clean-code.md`, and
   the commits as a whole, held against the branch at the level its break
   lives; see "The Design and Implementation tables". *Judges running
   code.*
6. `# Commits` - `## In short`, each commit in one line, then `## In
   detail`, each commit's review; see "The commits".
7. `# 🎣 Bycatch` - what the review turned up on the way; see "The bycatch
   table".
8. `# To do` - every piece of work the CR asks for, in `## Before it merges`
   and `## Optional`; see "To do".
9. `# Summary` - the section calls, the branch call, and the 🏓 line when
   To do holds a row; see "The ending".

**A section tagged *judges running code* is one the doc review leaves
out**, as `doc-review.md` says. A new section is tagged here when what it
judges exists only in software that runs - an API, a running system, the
code's structure - and an untagged one is in the doc review too.

**Every CR also checks the docs in its change**, as "Docs in the change"
in `code-review-grading.md` says: a change with no doc has nothing for
those checks to find.

**The sections above `# Commits` judge the branch as a whole, never one
commit.** Each of their rows is about the branch at HEAD, and its **Work**
cell ties it back to the commits: the commits it lives in (`**C2**,
**C3**`), the commit whose finding carries its fix (`**C3**, its 🔴`), or
what is not built yet (`not built: <what the new commit adds>`). The detail
of every finding - the file, how it fails, the fix written out - lives in
its commit's review under `## In detail`, and a row only points there.

**Every section is always there.** A section with nothing to say says why,
in one line, so an empty section never reads as one the review skipped:
"No spec given - nothing to check the branch against.", "The spec states
no incidents.", "Couldn't tell: <why> (checked: <what was read>).", "No
bycatch.", "Nothing to do."

**The CR stands on its own.** It names what it was given once, on the
overview's Given line, and takes from the spec whatever it judges, in its
own words: no row points into the spec ("Section 4"), so the CR reads the
same with the spec closed.

**Every number names what it numbers by its letter, in bold, counting
from 1 in its section**, so a reply names a row and nothing else: each
section gives its letters, those of `code-review-cases.md` included, and
**SC** numbers the section calls the
CR ends with. **B** goes on from the session's count of bycatch, and
**F**, a finding, counts through the whole review, never again from 1 in
the next commit, so **F3** is one finding wherever it is named.

**No letter is made up**: a review numbers its rows and findings with the
letters this standard gives, even when its scope is cut to one question.

A CR written here anyway, after the question `separate-sessions.md` asks,
opens with the ⚠️ line it gives, above everything else.

### The calls and Profiles of a CR

Every call and Profile in a CR is written in the frame of `assessment.md`, with these calls and Profiles added for what a review
judges.

**When the branch call is ✅ Merge it, I can believe it on tests:** every
test a claim of the branch rests on ran and passed, and the branch carries
no 🟠 of the test rule in "Rules that keep the tags honest" in
`code-review-grading.md`. A 🟡 of that rule can sit under ✅ Merge it, and
the CR names each one. A "No test" 🟠
I merge past on my word keeps the call below ✅ Merge it, named as waved.
In a CR told to read the code only, the call rests on the read alone, and
the overview's Tests line says so.

**The Profiles.** In the row under a commit's In short row:

- **Commit**, in a CR: the commit as it is - the Evidence that it does
  what it claims at HEAD, apart from its findings, and how big and hard it
  is. Then one Fix Profile per fix, as `severity.md` gives it, its label
  naming only the colours its findings have - `Fix ⚪` for a fix of nits
  alone: the blocking fix is what
  unblocks the merge, the clean-up fix what is left to my judgement. A
  bycatch row's Profiles are `bycatch.md`'s. A commit with a 🧪 UNTESTED
  finding adds the `Test 🧪` Profile `severity.md` gives after them, its
  check the run.

**Every row of every table in a CR carries a Findings cell and a Call
cell**, so each table reads the same: what was found on the row, then
what to do with it.

- **Findings** - one of three:
  - **`✨ Gucci`** - nothing to do: no finding and no mark on the row.
  - **The count of each mark on the row**, in the order 🔴 🟠 🟡 ⚪,
    then 🧪 for a claim only a run proves, ⏳ for work not built yet, and
    🙋 for a decision of mine the merge waits on: `🔴 1 · 🟡 2 · 🙋 1`.
    Anything the row still needs done is a finding or a mark here: a
    commit to squash, drop or reword carries the 🟡 of the history rule,
    **IM11**, and a goal not built carries its ⏳. A 🙋 goes beside a 🔴
    or 🟠 whose fix is my choice, on a ⚖️ Close call change, and on a
    commit where something should hold the merge and no other mark fits
    it. A question that holds nothing - on a 🟡, a ⚪ or a bycatch row -
    gets none.
  - **`➖ Irrelevant`** - the row does not apply: a rule the branch's
    code never touches, a section of the Summary the spec says nothing
    about.
- **Call** - what to do with the row, from its table's own calls below.
  A green call can sit beside 🟡 and ⚪, which never hold the merge. A
  row whose Findings read `➖ Irrelevant` has `-` for its call.

**The calls.** Each opens with its emoji, wherever it is written:

**A commit** under review takes one of the calls of the table in "The
commits", which says when each is picked.

**A branch** under review, on the Branch call line that ends the CR. It
follows from every section but the bycatch, the worst row deciding, in
the order ❌, ⚖️, ⏳, 🙋, 🔧, 🧪, ✅:

- **✅ Merge it** - every change is ✅ Keep it or ✂️ Carve out, and every
  row of the spec tables is ✅ Met or ✅ Additive.
- **🧪 Merge after tests** - a change is 🧪 Needs test or a spec row 🧪 Met
  untested, and every other is ✅ or ✂️.
- **🔧 Merge after fixes** - a change is 🔧 Needs fixes, and none is ❌ or
  🙋.
- **🙋 Merge after your call** - a decision only I can make holds the
  branch, and no ⏳, ⚖️ or ❌ outranks it.
- **⏳ Finish the work first** - a row of a spec table is ⏳ Not reached.
- **⚖️ Close call** - a change is ⚖️ Close call and it decides the branch.
- **❌ Don't merge** - a change is ❌ Drop it, the branch's purpose is
  wrong, or a spec row is ❌ Missed and no fix inside the work delivers it.

**A change** - one thing a branch under review does, as it lands:

- **✅ Keep it** - the change is right and every commit it lives in is
  ✅ Ship it, 👌 Fixed later, 🪓 Split, 📝 Reword, 📭 Missing description,
  🔀 Squash into, or a 🗑 Drop with no 🔴, 🟠 or 🧪 - the calls whose code
  is right, which differ only in what the commit needs.
- **🔧 Needs fixes** - the change is right, and a commit it lives in must
  change first; the brackets name the commit and what it needs.
- **🧪 Needs test** - the change is right as far as the code shows, and a
  commit it lives in waits for a run; the brackets name the run.
- **🙋 Needs your call** - a commit it lives in waits on a decision only I
  can make; the brackets name it.
- **⚖️ Close call** - keeping and dropping it are both defensible; the text
  around the call says which way you lean and why.
- **✂️ Carve out** - the work is sound and has nothing to do with the rest
  of the branch. It is advice and holds nothing: a branch may carry work
  it was not opened for, and moving it to a branch of its own is mine to
  decide.
- **❌ Drop it** - the change itself is wrong, whatever its commits are
  called, and the work goes away. A 🔴 or 🟠 says why; being out of scope
  is never the reason.

**A row of a spec table** - a goal, a contract row, a readiness claim or
an incident - judged at HEAD:

- **✅ Met** - the branch delivers it, checked the way the spec says a
  reader checks it.
- **🔧 Met after fixes (<the commit>)** - the branch delivers it, and a
  commit it lives in has a 🔴 or 🟠.
- **🧪 Met untested (<the run>)** - the code delivers it as far as the
  review traced, and only a run the review could not make proves it.
- **⏳ Not reached (<what is missing>)** - what delivers it is not on the
  branch yet.
- **❌ Missed (<why>)** - what delivers it is on the branch, and it does
  not hold.

An **A** row is there with or without a spec, one for every API the
branch adds, changes or removes, so a break shows whether or not anyone
promised otherwise. It has two calls more, for the question no spec has
to ask - does an existing caller keep working:

- **✅ Additive** - nothing that exists today changes: a new endpoint, an
  optional field.
- **❌ Breaks callers (<who>)** - an existing caller stops working; it is
  also a 🔴 or 🟠 finding. A break the spec asks for is ✅ Met once every
  caller has moved off; a caller still on it is the finding.

With no spec, one of these two is its call; with a spec, an A row gets
both questions, and the worse answer is its call.

**A row of the Design or Implementation table**, its Findings the
findings that break the rule:

- **✅ Holds** - nothing on the row holds the merge: no finding, or only
  🟡 and ⚪.
- **🔧 Needs fix (<the commit>)** - a 🔴 or 🟠 breaks it, and the commit
  named carries the fix.
- **🙋 Needs your call (<the decision>)** - a 🔴 or 🟠 breaks it whose fix
  is a choice only I can make, written out as "🙋 Your call" says.
- **🧪 Needs test (<the run>)** - no 🔴 or 🟠, and a 🧪 only a run settles.

A row the branch's code never touches reads `➖ Irrelevant` in Findings,
with "How we know" saying why. **IM11**, the Git row, takes a call of its
own, as its rule below says.

**🙋 Your call** - a finding that needs a decision only I can make, not a
fix a session can apply: a break that may be intended, a design choice
where both sides are valid, a fix that would change the contract or
reverse something decided. Under the finding, the question and its
options, with the one you recommend:

```
🙋 **Your call:** keep `retry_budget` required, or give it a default?
- **a)** default it to 0 - no caller breaks, and retries stay off until set
- **b)** keep it required - both services must change before this merges
- I'd pick **a)**: nothing breaks, and **b)** can still follow.
```

A session handed the CR asks me each one; it never picks for me.

**What fits no other mark is asked, never given a mark for "other"**: the
🙋 goes on the commit it concerns, and the question, under that commit's
`Checked:` line, says what should hold the merge and why no other mark
fits.

**🎣 Bycatch** - something found on the way that is not part of what is being
judged: its calls are `bycatch.md`'s.

**(🍰 No brainer)** may follow every commit, change and bycatch call, on the
same judgement `assessment.md` gives for a change. A branch's call carries it
only when every change does.

**(🙌 Stops harm)** may follow a commit, change or branch call, on the
same judgement `assessment.md` gives for a change, so the merge should
not wait in a queue. A plain bug fix does not earn it; harm still
happening does. It never follows 🗑 Drop, ❌ Drop it or ❌ Don't merge. A
branch's call carries it when a change does. **(😱 Does harm)** is never
on a CR call: harm a commit does is a 🔴 finding. The shape:

```
🧪 Needs test (a run on a live cluster) (🚧 Soft blocker: untested) (🙌 Stops harm)   a hotfix for a live leak, traced, not yet run
```

**The go-ahead floor.**

- **A commit, bycatch or change whose Profile reads DOUBTFUL,
  REFUTED or UNKNOWN never gets a go-ahead call**, and neither does the change
  or the branch it decides: never ✅ Ship it, 👌 Fixed later, 🪓 Split, 📝 Reword,
  📭 Missing description, 🔀 Squash into, ✅ Merge it, 🔧 Merge after fixes, ✅ Keep it,
  🔧 Needs fixes, ✂️ Carve out or 🔧 Add fix.

### Hard and soft merge blockers

**Whatever holds the merge is a hard blocker or a soft one, by whether my
word can clear it, and its kind says what it is:**

- **⛔ Hard blocker** - something wrong ships, or a choice only I can make
  is still open. Only its fix or my decision clears it.
- **🚧 Soft blocker** - what ships is right, and something is still owed: a
  test or a run. It clears when the work is done, or when I say to merge
  past it; until then it stays on the branch call. A session handed the CR does the work either way.

The usual level, the kind, and when the level moves:

| What holds the merge | Usual | Kind | Moves when |
|---|---|---|---|
| a 🔴 or 🟠 in product code | ⛔ | code | never |
| a 🔴 or 🟠 in anything else | ⛔ | what it is in: bad test, doc or commit message | never |
| a spec row not delivered | ⛔ | what is missing: code, doc, or no test when it is a test | never |
| a 🔴 or 🟠 in a plan's design, in a plan review | ⛔ | design | never |
| a 🙋 | ⛔ | decision | 🚧 when either answer can still be taken after the merge, and neither leaves what merged wrong |
| a 🟠 "No test" finding of the test rule in "Rules that keep the tags honest" in `code-review-grading.md`, or a 🟠 of the "Every promise and every goal" check in `plan-review.md` | 🚧 | no test | ⛔ when its breaking would do harm nothing undoes |
| a 🧪 UNTESTED claim | 🚧 | untested | ⛔ when the claim is what the branch exists for, and its failing would do harm |

A 🟠 the `no test` row holds is that row's alone: no row of a 🔴 or 🟠
counts it.

- **Each kind, in one line:**
  - **`code`** - product code that is wrong or missing.
  - **`bad test`** - a test that is wrong or a hazard: it passes on the
    bug it guards, fails on correct code, or breaks on a change it does
    not test.
  - **`doc`** - wording that is wrong or missing: a doc that makes its
    reader do harm, a plan's wording, or a doc the spec asks for.
  - **`commit message`** - a message that claims what its commit does not
    do.
  - **`design`** - a plan's design that is wrong, in a plan review.
  - **`decision`** - a choice only I can make, still open.
  - **`no test`** - a test still owed: a promise, a goal or a spec row
    that no test pins.
  - **`untested`** - a claim only a run can prove, with the run not made.
- **Product code is whatever ships and runs**: the code, a chart, a
  dashboard, config, and a name or a label inside any of them. Test code, a
  doc and a commit message are not. The kind `code` is product code alone.
- **The level is judged by the definition, never picked**: the table gives
  the usual answer, and a level moves only in the case its row names, with
  the reason after the kind: `⛔ Hard: untested, its failing loses data`.
- **The kind is one of the table's words, never improvised.**
- **The blocker is deduced, never judged on its own**: it is read off the
  row's Findings. A row with a 🔴, 🟠, 🧪, ⏳ or 🙋 holds the merge, and
  one with none of them holds nothing, so a blocker never disagrees with
  the findings it comes from. Each gives the level and the kind the table
  above gives what it is about, and a 🔴 or 🟠 whose fix waits on a 🙋 is
  a `decision`, in place of its own kind. A 👌 Fixed later commit is the one
  exception: its 🔴 or 🟠 stays counted on its row, and the later commit
  that fixes it holds the merge in its place.
- **In a table, the blocker is a column of its own, `Blocker`, always the
  last**: `⛔ Hard: code`, or `-` on a row that holds nothing. The header
  names the blocker, so the cell leaves the word out.
- **Outside a table, the call carries it as a badge**, after the reason in
  brackets and before any other badge: `🔧 Needs change (crashes on an
  empty list) (⛔ Hard blocker: code)`. A call with no badge holds nothing.
- **A row or a call that closes more than one blocker carries the worst
  level, ⛔ before 🚧, then every kind at that level**: `⛔ Hard: code,
  decision`.
- **A soft blocker I wave no longer holds the merge**: it reads `🚧 Soft:
  untested, waved`, or `(🚧 Soft blocker: untested, waved)` as a badge, and
  a 🧪 I accept untested is waved. A branch whose blockers are all soft
  merges on my word.

### Mandatory output shape per commit

Each commit's review sits under `## In detail`, headed `### C<n> · Commit <n> of <total>: <its subject line>`, so its number is the one the In short table and every Work cell give it. Its call, its Findings and its Profiles are its In short row's, and are never written again here. It holds two things, in this order:

- **1.** **The `Checked:` line**, always: what the review read, ran or traced on this commit, and what each showed - the tests by name and whether they passed, the callers grepped, the writers listed. It is the proof that a commit with no finding was looked at, so it says what was checked, never that correctness is proven. A commit with no finding is its heading and this line alone, with the question of a 🙋 under it when it carries one.
- **2.** **One `####` heading per finding**, worst first - 🔴, 🟠, 🧪, 🟡, ⚪ - its number, its tag's emoji and word, then its claim: `#### F<n> · 🔴 BUG: <one-line claim>`. The numbers follow the order the findings stand in the file. Under it, a list item per label, in this order, by its tag:

| # | Tag | Its labels |
|---|---|---|
| **1** | 🔴 BUG | **Where:** · **Fails when:** · **What goes wrong:** · **Traced:** · **Fix:** |
| **2** | 🟠 RISK | **Where:** · **Triggers when:** · **What goes wrong:** · **Traced:** · **Fix:** |
| **3** | 🧪 UNTESTED | **Where:** · **Why untested:** · **Run:** · **Sure without it:** · **Sure with it:** |
| **4** | 🟡 QUALITY, ⚪ NIT | **Where:** · **Why:** · **Fix:** |

- **Where** - the `file:line` and what sits there, or a commit's SHA for a finding on the commit itself.
- **Fails when** and **Triggers when** - the condition alone, ending there; **What goes wrong** is its own line, never joined to it by an arrow.
- **Traced** - how the claim was traced or run, and what showed it, named apart from a Profile's Evidence level; a 🔴 or 🟠 that could not be is marked UNVERIFIED, and ends on the **Run:**, **Sure without it:** and **Sure with it:** labels a 🧪 carries, as "Rules that keep the tags honest" in `code-review-grading.md` says.
- **Fix** - the fix in a sentence, with a code block under the list when the fix is code: the code as it is, then as fixed. **Run** is the run that proves a 🧪, with what it counts.

**Every finding has a fix that changes something.** A finding whose fix would be to leave the code as it is is not a finding: drop it, never write it with a Fix that says to leave it. A bycatch row's `⏸ Leave for now` is different: its fix exists, and the call defers it. A 🧪 UNTESTED finding is different too: its run is its fix, and the run changes what is known.

**A way the change can go wrong is a finding, never a cost.** A cost is what the change does when it works as written, and it goes in the "What it costs" cell of its change; a case where it gives a wrong result is a hazard, coloured as `severity.md` says, with the condition that triggers it. A hazard the review can name and could not reach - no test builds it, the sequence of events was not traced to its end - is a 🟠 RISK (UNVERIFIED). The case that taught it: a review wrote as a cost that a change "relies on" a value another process can rewrite between a check and its effect, and "I could not reach the case, so it is a cost and not a finding"; the case was real.

### The overview — the first section, every CR

What the branch does as a whole at HEAD and what the CR was given, in
plain words a teammate reading release notes would follow - no
file, function, flag or SHA. Under the CR's title, which names the repo
and the branch by its full name:

```
# Repo <repo> branch <branch> CR

# Overview

**What the branch does:**

- **1.** <what someone who never opens the diff gets when it merges>
- **2.** <the next thing they get>

**Given:** <each source, one per line, or "the branch only - no spec">

- **Tests:** not run, as asked - every call here rests on reading the code

**Letters:** **F** is a finding, a problem this review found · **TD** is a To do row · <each other letter the review uses, the same way>
```

- **The title names the repo, never the folder the review ran in.** The
  repo's name is the folder that holds the git directory every checkout of
  it shares, which `git rev-parse --path-format=absolute --git-common-dir`
  prints - or, for a bare repo, that directory's own name without `.git`.
  A review that ran in a worktree - a checkout whose own `--git-dir` is not
  that shared directory - adds its folder in a bracket, `# Repo <repo>
  (worktree <folder>) branch <branch> CR`.
- **What the branch does comes first**, the most important first. A
  branch that does one thing gets one bullet, still numbered. The
  bullets judge nothing: the calls are the sections'.
- **Given** names what the CR was handed besides the branch: a plan, a
  ticket, a request or hand-off file, an MR link, a chat thread, a test
  record or a goal run's report, one per line. It is the one place the
  CR names its spec, and what it read recorded runs from. A spec source
  that states nothing the spec tables take is named all the same, with
  "nothing to check in it". Whether it
  runs tests, and what it was not handed, are asked before the review
  starts, as `separate-sessions.md` says.
- **Tests** is there only in a CR told to read the code only, and is the
  one place it says so, as "A CR told to read the code only" in
  `code-review-grading.md` says. When it read recorded runs, the line
  names them: "not run, as asked - the calls rest on reading the code and
  on <n> recorded runs".
- **Letters** says in a few plain words what each letter in front of a
  number stands for, for a reader who has never seen this standard: every
  letter the review uses, and none it does not.

### The changes — after the overview, every CR

One row per distinct thing the branch does, judged as it lands. A
branch that does one thing gets one row; several changes get one each,
never folded into one row where a weak part hides behind a strong one.

```
# Changes

| # | What the change does | What it costs | Work | Findings | Call | Blocker |
|---|---|---|---|---|---|---|
| **CH1** | <one thing the branch does, in plain words> | <what it costs when it works as written, or none> | **C2**, **C3**, its 🔴 | 🔴 1 · 🟡 1 | 🔧 Needs fixes (**C3**'s 🔴) | ⛔ Hard: code |
| | **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy | | | | | |
```

- **Two rows per change**, as a commit has: the change, then its Change
  Profile under "What the change does", the other cells of that row
  empty.
- **What it costs** - what the change does to anyone when it works as
  written: behaviour it introduces, alerts it shifts, doors it closes;
  `none` when it costs nothing. A way it can go wrong is never a cost: it
  is a finding, as "Mandatory output shape per commit" says.
- **Findings** - every finding and mark still open at HEAD on the commits
  its Work cell names, and on its seam findings, then the change's own
  🙋: a finding a later commit fixed is no longer counted.
- **Each change carries a call on it as it stands at HEAD**, one of the
  change calls of "The calls and Profiles of a CR": what to do with this
  part, never whether the branch merges. The call carries nothing but its
  bracket, which says what the change needs, and a 🙌 or 🍰 badge when it
  earns one.
- **The Change Profile judges the change as it lands**: whether it works
  once every commit it lives in is in, how much it touches and how hard it
  is to get right. A commit's Profile judges the commit alone, and what a
  fix costs is in the commit's row.
- **The call follows the commits and the seam findings it names**: a seam
  finding in its Work cell counts as a finding on one of its commits, as
  "A CR over several repos" in `code-review-cases.md` says. `✅ Keep it`
  only when every one of them is a call the change's entry in "The calls and
  Profiles of a CR" lists; `🧪 Needs test` when one or more is
  `🧪 Needs test` and the rest are among those; `🙋 Needs your call` when
  one is; any other commit call makes it `🔧 Needs fixes`, unless the
  change itself earns `⚖️ Close call` or `❌ Drop it`. `✂️ Carve out`
  takes the place of `✅ Keep it` alone, so it never hides a call that
  holds the merge. A change never
  reads greener than a commit it lives in, even when that commit changes
  nothing in the tree.
- **The Work cell names every commit the change lives in**, in branch
  order, with the finding that carries its fix where one does. A commit
  that serves two changes is in both cells.
- **These rows judge the outcome, so a broken branch shows up here.** A
  `❌ Drop it`, or a Change Profile whose Evidence is below `CONFIDENT`,
  under commits of nothing but `✅ Ship it` means the commits are missing
  a finding: find it on the commits the row names and put
  it on the one that should carry it.

### The spec tables — Goals, Contract, Readiness, Incidents, every CR

**A CR's spec is everything it is handed that says what the branch is
for**: a plan, a ticket, a request or hand-off file, the description of
the MR or PR a CR is asked for on, a chat thread, notes in the request
itself - a plan goal's CR subagent gets its plan with the repo. **A CR
asked for on a branch reads the description of the branch's open MR or
PR too**, found by its source branch on the repo's host - `glab mr list
--source-branch <branch>` on GitLab, `gh pr list --head <branch>` on
GitHub; when none is open, or the host cannot be read, the Given line
says so in one line. **Each source is read for what the four tables
below take, and gives rows only for what it states**: whether it states
a goal is the reviewer's judgement of what it says, never of what kind
of source it is. Two sources that state one goal give it one row. What
the spec promises is judged on its own, in four tables:

| # | Section | Its rows, numbered | Taken from the spec's |
|---|---|---|---|
| **1** | `# Goals` | **G** - one per outcome | goals: a plan's "Goals and non-goals", or each outcome any other source asks for, or each step when it lists steps, judged done or not |
| **2** | `# Contract` | **A** - an API the branch adds, changes or removes; **IV** - a constraint or invariant | contract: its API, its constraints and invariants |
| **3** | `# Readiness` | **SE**, **HA**, **OP** - one per security, high-availability or operability claim | answers on security, high availability and operability |
| **4** | `# Incidents` | **IN** - one per known incident | known incidents, each with the status the spec gives it |

Every table has the same columns:

```
# Goals

| # | Goal | How we know | Work | Findings | Call | Blocker |
|---|---|---|---|---|---|---|
| **G1** | <the goal, in plain words> | - | not built: <what the new commit adds> | ⏳ 1 | ⏳ Not reached (<what is missing>) | ⛔ Hard: code |
```

`# Contract` heads its second column "The promise", `# Readiness` "The
claim", and `# Incidents` "Incident", with a column after it, "The spec
says", holding the status the spec claims.

- **How we know** - what showed the call: a test the review ran, a run, a
  read of the code at HEAD, or a run read from the test record or CI,
  named as read from there. A dash when nothing on
  the branch could be checked.
- **Findings** - the findings still open at HEAD that bear on the row,
  and a ⏳ when what delivers it is not built: a ✅ Met or ✅ Additive row
  reads `✨ Gucci`, a 🧪 Met untested row its 🧪.
- **A non-goal gets no row.** A branch that does one is a change that does
  not belong: ✂️ Carve out.
- **A row that does not hold is also a finding**: ❌ Missed and ❌ Breaks
  callers are a 🔴 or 🟠 on the commit that should carry the fix, so its
  call blocks. An **SM** or **VM** row's finding is its seam finding
  instead. One under commits of nothing but `✅ Ship it` means the
  commits are missing that finding. An incident the spec calls Solved,
  whose mechanism the branch does not hold, is ❌ Missed.
- **A row not met holds the branch**, as the branch calls say. A spec
  merged in stages moves what a stage does not deliver to its TBD first.
- **A row the branch delivers, whose test the spec names and the branch
  does not have**, is 🔧 Met after fixes, never ✅ Met. The missing test
  is a "No test" finding of the test rule in "Rules that keep the tags
  honest" in `code-review-grading.md`, on the commit that should carry it.
  A row whose code is missing as well is ⏳ Not reached or ❌ Missed, as their calls say.
- **A table the spec has nothing for says so**, in one line: "No spec
  given - nothing to check the branch against." when no source was
  given, "The spec states no <rows>." when every source given is silent
  there. The Contract table keeps its API rows above either line.

### The Design and Implementation tables — before the commits, every CR

**Every rule of `clean-code.md`, and the branch's git history as IM11,
get a row at the level its break lives, in the same order in every CR**.
`# Design` judges the structure - who owns what, what state is kept and
who writes it, how the parts call each other - and `# Implementation`
judges the lines:

```
# Design

| # | Rule | How we know | Work | Findings | Call | Blocker |
|---|---|---|---|---|---|---|
| **DS11** | one owner for each piece of state and config | read of where the timeout is set: the config and the client both own it | **C2**, its 🟠 | 🟠 1 | 🔧 Needs fix (**C2**) | ⛔ Hard: code |

# Implementation

| # | Rule | How we know | Work | Findings | Call | Blocker |
|---|---|---|---|---|---|---|
| **IM4** | comments say only what the code cannot | read of every comment the branch adds | **C3** | ⚪ 1 | ✅ Holds | - |
```

**The rows, in the order and with the numbers every CR gives them**, each
with the section it judges - of `clean-code.md`, "same name" where the
section is named as its rule is, or for **IM11** of the two commit
standards - its usual colour and when a break of it blocks:

| # | Rule | Section | Usual | Blocks (🟠, or 🔴 when the failure can be shown) when |
|---|---|---|---|---|
| **DS1** | responsibilities | same name | 🟠 | a responsibility with no owner or split across two, or code whose owner, state or interface is not the plan's |
| **DS2** | one reason to change | same name | 🟡 | a change you can name elsewhere would break this code |
| **DS3** | a small interface, a lot behind it | same name | 🟡 | another service or repo will call the interface, and it exposes what a later fix would have to take back |
| **DS4** | solid, not fragile | SOLID vs fragile | 🟡 | a small change you can name elsewhere breaks it far away, or leaves it silently wrong |
| **DS5** | one result, all or nothing | same name | 🟠 | always: a half-done result is corrupt state |
| **DS6** | fail fast, parse at the boundary | Parse at the boundary, and "Fail fast" under Over-engineering | 🟠 | always, once a bad state reaches deep code; 🟡 while nothing reaches it yet |
| **DS7** | asyncio, and one lock at a time | same names | 🟠 | always: a deadlock, a blocked event loop, or a value gone stale across an `await` |
| **DS8** | self healing | same name | 🟠 | a copy a lost event or a crash leaves wrong, with nothing to bring it back |
| **DS9** | every wait has a bound | same name | 🟠 | always: a wait with no bound holds a worker with nothing to free it |
| **DS10** | no mechanism nobody asked for | Over-engineering | 🟡 | never: the code works, it is only bigger than needed |
| **DS11** | one owner for each piece of state and config | One source of truth | 🟡 | the copies already disagree, or one will drift with nothing to catch it |
| **DS12** | public names say what is true | A name means one thing, literally | 🟡 | a label or status value false for some case, not shipped yet |
| **DS13** | a value someone must change without a build is a knob, and only that | Knobs | 🟡 | an operator will need to change the value during an incident, and only a new build can |
| **DS14** | a check is judged by what writes what it reads | A check that reads state another process writes | 🟠 | always: a write between the check's read and the act can leave the act wrong for good |
| **DS15** | no halfway state | same name | 🟡 / 🟠 | judged for the case: an action taken while a change is halfway can leave the state wrong, or the change has no way out |
| **IM1** | no option, parameter or abstraction nobody asked for | Over-engineering | 🟡 | never, as **DS10** |
| **IM2** | no value or logic written twice | One source of truth | 🟡 | as **DS11** |
| **IM3** | internal names mean one thing, literally | A name means one thing, literally | 🟡 | never: only the next reader pays |
| **IM4** | comments say only what the code cannot | Comments in code | 🟡 / ⚪ | never |
| **IM5** | the plain version wins | same name | 🟡 | never |
| **IM6** | every bad path is counted, then logged | same name | 🟠 | always: a failure nobody can see |
| **IM7** | a check costs what its answer is worth | same name | 🟡 | it sits on a hot path |
| **IM8** | tests check the contract, not the code | same name | 🟡 | a 🟠 of the test rule in "Rules that keep the tags honest" in `code-review-grading.md` |
| **IM9** | enums over strings | same name | 🟡 | a string value already misspelled somewhere |
| **IM10** | on a hot path, a measurement decides the cost, both ways | Performance: the measurement decides, both ways | 🟠 | the code is on a hot path and builds costly state per call, or its cost grows faster than its input |
| **IM11** | clean git history | `commit-boundaries.md`, and "Verifying a commit message" in `commits.md` | 🟡 / ⚪ | never |
| **IM12** | a chosen value says where it came from | A number says where it came from | 🟡 | the value bounds a failure under real traffic - a timeout, a limit, or a threshold an alert or a retry acts on - and nothing backs it |

- **A section that holds at both levels gives a row in each**, worded for
  that level: Over-engineering (**DS10**, **IM1**), One source of truth
  (**DS11**, **IM2**) and A name means one thing (**DS12**, **IM3**). A break
  goes in the row of the level it lives at, never in both: a cache nobody
  asked for is **DS10**, an unused parameter **IM1**.
- **A knob that fails the test of "Knobs" is a break of DS13**, never of
  **DS10** or **IM1**, which keep every other mechanism and option nobody
  asked for.
- **DS1 judges each responsibility the branch adds.** Reading the code is
  enough to check that each has exactly one owner: none is left without
  one, and none is split across two. Against a plan, it also checks that
  the code's owner, state and interface are the plan's; with no plan
  given, "How we know" says that check was skipped.
- **IM10 judges each function on a hot path, as `clean-code.md`'s
  Performance section defines one, whose per-call work the branch adds
  or changes.** "How we know" names what one call builds and how its
  cost grows with the input, read from the code; when a one-off
  measurement is cheap, the review runs it and gives the numbers, as it
  runs tests. A commit that claims a cost carries the measurement in its
  body, which the review reads against the code. An optimisation that
  adds complexity with no measurement behind it is a 🟡 break of
  **IM10**, never of **IM5**.
- **IM11 is the Git row: one verdict on the branch's whole history**, so
  whether it is ready to merge as it stands, and what to do to it if not,
  is read on one line. It judges the history against what
  `commit-boundaries.md` and "Verifying a commit message" in `commits.md`
  ask of a commit, and keeps no list of its own: what each commit still
  needs is its call in the In short table, or what that call's reason
  names when it is a 🔧 Needs change or a 🧪 Needs test. Its Findings
  count the history findings of the commits it names. Its Call cell
  opens with `🔀`, the rewrite it recommends, and says, leaving out a
  part with nothing in it:
  - **1.** every commit call other than ✅ Ship it and 👌 Fixed later,
    in the order the rebase would apply them, and a reorder when the
    series is out of the order `commit-boundaries.md` gives a feature -
    a finding on the commit that moves, since no commit call says it;
  - **2.** the re-signs, when the machine running the review is set up
    to sign, as `commits.md` defines one: each commit whose author email
    is that machine's `git config user.email` and whose `git log
    --format=%G?` reads `N`, no signature - a finding on that commit,
    since no commit call says it. Another author's commit is never
    judged, and `E` is a signature the sandbox cannot check, never a
    finding;
  - **3.** how many commits the history ends with once those are done;
  - **4.** the rebase: whether the branch sits on its base, and when it
    does not, whether it still merges cleanly - `git merge-base
    --is-ancestor <base> HEAD` and `git merge-tree --write-tree <base>
    HEAD` answer both without touching the working tree.

  A branch that only needs a rebase has no finding on the row, and the
  call says so. Its Blocker is always `-`. With nothing to do, the call says that too, beside
  `✨ Gucci`: `✅ Holds (every commit meets the commit rules as it is: <n>
  commits; on its base)`. Its Work cell names
  every commit the call names, and each break stays a finding on its
  own commit, whose own call stays in the In short table. It recommends
  the rewrite and never runs it. A full row, for a branch of five commits, three of them
  follow-ups:

  ```
  | **IM11** | clean git history | read of all five commits against their diffs, and of the branch against its base | **C1** to **C5** | 🟡 4 | 🔀 Fold **C3** and **C5** into **C1**, fold **C4** into **C2**, reword **C1** for the hand-over: two commits; no rebase needed, the branch is on its base | - |
  ```
- **IM12 judges each value the branch picks or changes whose right
  number depends on how the system runs**, a knob's default included; a
  protocol number, a wire-format field or a value the algorithm's
  correctness rests on is not judged. "How we know" names each value's
  source as the code, the comment or the commit body gives it. A value
  with no source and no first-guess line is a break. A measurement, a
  shipped default read as it ships, an outside limit and a derivation
  from another value hold the row on their source, and so does a first
  guess named as one, whose commit already says how to measure it. A
  source that rests on a premise nobody observed - a latency assumed, a
  peak guessed - is measured by the review when the run is cheap, as for
  **IM10**; when only a run the review cannot make would measure it, it
  is a 🧪 UNTESTED finding on its commit, with that run as its `Test 🧪`
  Profile.
- **A rule broken is a finding** on the commit that should carry the fix,
  under its colour; the row's Work cell names it. A break no single commit
  owns - two commits that each add a copy of the same logic - goes on the
  later commit, or, when the fix is a refactor of its own, the Work cell
  says what is not built yet.
- **The colour of a break is decided by two questions**, never by the rule:
  can I name the scenario where it hurts a user or an operator, and does
  the fix get more expensive once this merges? A yes to either is
  MUST HAVE - 🔴 when the failure can be shown, 🟠 when only its trigger
  can be named. Two no's is NICE TO HAVE - 🟡, or ⚪ when only the next
  reader's eye pays.

### The commits — In short, then In detail, every CR

`# Commits` holds two parts: `## In short`, one table that gives every
commit in one line, then `## In detail`, every commit's review in the
shape "Mandatory output shape per commit" gives, in branch order.

```
# Commits

## In short

| # | What the commit does | Findings | Call | Blocker |
|---|---|---|---|---|
| **C1** | `<sha>` <one sentence> | 🔴 1 · 🟡 2 | <call> | <blocker> |
| | **Evidence:** <level> · **Size:** <size> · **Difficulty:** <difficulty> | **Fix 🔴🟠:** <the fix> · **Evidence:** <level> · **Size:** <size> · **Difficulty:** <difficulty> · **Fix 🟡⚪:** <the fix> · **Evidence:** <level> · **Size:** <size> · **Difficulty:** <difficulty> | | |
```

- **The head row** is the commit, its findings, its call and its blocker,
  nothing else.
  **The second row** puts the Commit Profile under the commit and the Fix
  Profiles under the findings they answer, and leaves its `#` cell and the
  cells under the call and the blocker empty. The column names what a cell
  holds, so the Commit and Bycatch Profiles drop their label there; the
  two Fix Profiles keep theirs, since they share one cell. A commit with
  no findings leaves that cell empty.
- **#** — **C1**, **C2**, **C3** down the table in branch order, in bold;
  the same number heads the commit's review under `## In detail`.
- **What the commit does** — one sentence on what the diff actually does,
  verified against it. Never the subject line pasted in: the subject may be the
  very claim the review flagged as false.
- **Findings** — the count of each colour and mark on the commit, as "The
  calls and Profiles of a CR" gives the cell:
  `🔴 1 · 🟡 2`, `🧪 1`, or `✨ Gucci` when the commit goes in as it is. A
  commit to squash, drop or reword carries the 🟡 of the history rule, so
  `✨ Gucci` never sits beside one. A finding a later commit fixes stays
  counted on this row, where the rebase reads it, and its call says who
  fixes it. A commit with a 🧪 puts its `Test 🧪` Profile in the cell
  under it, after any Fix Profile.
- **Call** — the commit's call on the head row, with
  the reason in a few words for anything other than ✅ Ship it, which
  carries a bracket only when a commit squashes into it, in the shape of
  `assessment.md`. The commit call is picked by these
  rules:

| Call | When |
|---|---|
| `✅ Ship it` | no 🔴, 🟠, 🧪 or 🙋, and it does one thing |
| `👌 Fixed later (by <sha>)` | its 🔴 or 🟠 are fixed by a later commit on the branch, named in the bracket. Alone it says who fixes it, never that a squash follows; the bracket adds `which squashes in` when one does |
| `🔧 Needs change` | a 🔴 or 🟠 in the code, and amending this commit fixes it. A 🧪 beside it keeps its `Test 🧪` Profile, and the run waits for the fix |
| `🙋 Needs your call (<the decision>)` | a 🔴 or 🟠 whose fix is a choice only I can make, or something no other mark fits, written out as "🙋 Your call" says. It outranks every other call but 🗑 Drop: the other work waits on the answer |
| `🧪 Needs test (<the run>)` | no 🔴 or 🟠, and a 🧪 UNTESTED finding; the run clears it. Once I accept the commit untested, the bracket reads `accepted untested`, and the call stays: the commit is still unrun, and the call is no go-ahead. A commit that also needs 🪓 Split, 📝 Reword or 📭 Missing description keeps this call, and its reason names the other need too. A `🔀 Squash into` or `🗑 Drop` keeps its own call, and the 🧪 moves with a squash to the commit it lands in |
| `🪓 Split (<the parts>)` | no 🔴 or 🟠, but it does more than one thing a reader, a revert or a bisect would want apart - the one-thing test in `commit-boundaries.md`; the bracket names the commits it splits into. A fix the message lists as found on the way, which needs a reason of its own, is the usual sign |
| `📝 Reword (<the reason>)` | no 🔴 or 🟠, but its message does not hold, by the check of "Verifying a commit message" in `commits.md` - a 🟡 in the message with the code right; a new message fixes it. When the message and the code disagree, the review says which side is wrong before it picks the call: the code right and the message not is this call; the message describing what the code should have done and the code not doing it is a 🔴 or 🟠 on the code and `🔧 Needs change`; and no way to tell which was meant is a 🟠 on the commit and `🔧 Needs change (message and code disagree)`, the finding stating both readings, what would settle it, and a fix for each |
| `📭 Missing description` | no 🔴 or 🟠, and its message holds, but it has nothing under its subject line - a 🟡 in the message with the code right; a description fixes it. A message that also does not hold is `📝 Reword`, its reason naming both |
| `🔀 Squash into <sha> (<which message survives>)` | it only exists because another commit on the branch got something wrong or left it half done, or the two read better as one — apart they hide what the branch does — the squash rule in `commit-boundaries.md`. Never a fix for a bug that reached the default branch or a release, which stands alone in either direction |
| `🗑 Drop` | the branch is better without it: nothing needs it, a later commit undoes it, or it is out of scope |

`🪓 Split`, `📝 Reword`, `📭 Missing description`, `🔀 Squash into` and
`🗑 Drop` block nothing by themselves: the branch works with the commit as
it is. A commit that needs a split or a
squash and also has a 🔴 or 🟠 is `🔧 Needs change`, and its reason names
the split or the squash too.

The later commit's call is picked by its own row of this table: carrying the
fix makes it neither a squash nor a ship. It is `🔀 Squash into` the commit
it fixes only when it exists because that one got something wrong, and
`✅ Ship it` when it stands on its own and fixes the earlier one along the way.
The earlier commit's 👌 Fixed later is the same either way.

**Which way a squash goes is the reviewer's pick**: into the commit the
change reads best in, earlier or later. The call sits on the commit that
moves, its SHA names where it lands, and both rows of the pair say so:

- **The commit that moves** says which message survives:
  `🔀 Squash into <sha> (fixes it, keep its message)` when it exists only
  to fix the other, whose message stays as it is, or
  `(one change with it, new message)` when the two are one change and one
  message is written for both.
- **The commit it lands in** adds `(<sha> squashes in)` to its call:
  `✅ Ship it (<sha> squashes in)`, or `👌 Fixed later (by <sha>, which
  squashes in)` when the fix is the commit that moves.

So the In short table reads as the rebase it recommends: ✅ Ship it and
👌 Fixed later a `pick`, 🔀 Squash into a `fixup` or a `squash` beside the
commit it names, 🗑 Drop a `drop`, 📝 Reword and 📭 Missing description a
`reword`, 🪓 Split an `edit`,
and every other call a `pick` once its fix or its run is in.

A single-commit CR still has a two-row table. The sections and the
ending's section calls are the only summaries allowed in a CR: no prose
under a table, but for the one line an empty section gives.

### The bycatch table — after the commits, every CR

The commits are judged under `# Commits`. The bycatch table holds what the review
turned up on the way that the branch neither introduced nor depends on, as
"Who introduced it" in `code-review-grading.md` decides, and that is still
open at HEAD: a pre-existing bug in a file the branch touched, a stale or
false doc next to the change, a trap the diff happened to expose.

The table, its columns, its calls and its Profiles are `bycatch.md`'s,
beside this file, which also says which rows of the session's bycatch file
the table carries as well; it sits under its own `# 🎣 Bycatch` heading. A
repeat CR keeps a carried row's number and gives a new row the next free
one. 🔧 Add fix is a new commit on this branch, once I ask for it - by
name, or by handing the CR over to be fixed, as "To do" says which.

**A problem the branch already fixes is not bycatch.** Its fix is part of
the commit that carries it - a commit of its own, or a fix another commit
carries along, which that commit's message names - and
is reviewed in that commit's findings. It never gets a row, and "fixed" is
never a call - every bycatch call is work still to do. A row the branch fixes
in part keeps only the part still open, worded as though the fixed part
was never there. A repeat CR drops a row the branch has fixed since; the
rows left keep their numbers.

### To do — before the summary, every CR

**Every piece of work the CR asks for, in one section.** A row says what
to do and points to where its detail lives; it never repeats the fix a
finding writes out. The section has two tables: what holds the merge, and
what does not.

```
# To do

## Before it merges

| # | What to do | Where | Findings | Call | Fix Profile | Blocker |
|---|---|---|---|---|---|---|
| **TD1** | decide: <the question> | **C1**, **F2** (A2) | 🟠 1 · 🙋 1 | 🙋 Your call | **Evidence:** <level> · **Size:** <size> · **Difficulty:** <difficulty> | ⛔ Hard: decision |
| **TD2** | <what the fix does> | **C3**, **F4** (G2, IN1) | 🔴 1 | 🔧 Fix (product code) | ... | ⛔ Hard: code |
| **TD3** | run <the run> on the branch | **C2**, **F3** (HA1) | 🧪 1 | 🧪 Run | ... | 🚧 Soft: untested |

## Optional

| # | What to do | Where | Findings | Call | Fix Profile |
|---|---|---|---|---|---|
| **TD4** | <a bycatch fix> | **B1** | 🟡 1 | 🔧 Fix (docs) | ... |
```

- **Before it merges** holds every row that holds the merge: a 🔴 or 🟠, a
  row not built, a run, a decision a 🙋 marks. With none, it is
  one line: "Nothing blocks the merge." A bycatch row never holds the merge, whatever its
  colour: it goes under
  Optional, a 🙋 Your call row included, and Optional is worked through
  like the rest, as "What it holds" below says.
- **Optional** holds the rest. With none, it is one line: "Nothing
  optional."

**When a prompt asks for each To do row marked blocking, optional or
needing a decision, these tables are those marks, and the review says
so in one line above its To do**: a row under Before
it merges is blocking, a row under Optional is optional, and a row whose
Call is 🙋 Your call needs a decision, in either table. Nothing is added
to a row.

**What it holds** is exactly what a session handed the CR to fix does:

- **1.** every 🔴 and 🟠 finding, and every 🙋 with no finding beside it as
  a 🙋 Your call row, its Fix Profile `-`: for a ⚖️ Close call change,
  "keep it or drop it?";
- **2.** every row of a spec table that is not built yet, as a new commit;
- **3.** every 🧪 UNTESTED finding, as its run - a 🧪 Run row when its
  Test Profile's Size is small or medium and it needs nothing only I
  have, a 🙋 Your call row otherwise;
- **4.** every 🟡 and ⚪ finding whose fix is cheap, but a fix that
  rewrites history, which stays on the Git row;
- **5.** every bycatch row whose call is 🔧 Add fix: a 🔧 Fix row when
  its fix's Evidence is at least LIKELY, its Difficulty easy or super
  easy and its Size medium or less; a 🙋 Your call row, "fix it now or
  leave it?", for every other - a large or hard one is always mine;
  and every bycatch row whose call is 🧪 Run it, as item 3 gives the run
  of a 🧪 finding;
- **6.** every ⏸ Leave for now row whose fix is cheap, and every ⏸ Leave
  for now 🧪 row whose check is cheap, as a 🧪 Run row.

**A fix is cheap when its Fix Profile reads super easy, or small and easy,
and its Evidence is at least CONFIDENT.** A NICE TO HAVE or ⏸ Leave for
now fix the review only believes would work - LIKELY or below - is not
cheap, however small. A 🔧 Add fix has the bar of item 5. **A check is
cheap when its `Test 🧪` Profile reads super easy, or small and easy, and
it needs nothing only I have.**

Anything optional beyond that - a 🟡 whose fix is medium, hard or not
CONFIDENT, a ⏸ Leave for now that is not cheap - stays in its own
section: not fixed, not asked about, and fixed only when I ask for it. A
🔧 Add fix or a 🧪 Run it is never left that way: the reviewer recommends
it, so it is fixed, run or asked.

- **#** - **TD1**, **TD2** down both tables in one count: within each,
  🙋 rows first.
- **Where** - the commit, the seam finding, the bycatch row or "new
  commit" that carries the work, then each finding it settles by its
  **F<n>**, and in brackets the rows of the sections above it closes. The
  colour is the Findings cell's, never repeated here.
- **Findings** - the marks of what the row closes: the colours, 🧪 and 🙋
  of its findings, or ⏳ for work not built.
- **Call** - who acts, and how:
  - **🔧 Fix** - a session changes the code, as the finding writes the fix
    out, or writes the new commit the row names. Its bracket says what the
    fix edits, read off the fix as the finding writes it: `(product code)`,
    `(test code)`, `(rename)`, `(docs)`, or `(new commit)` for a row not
    built yet;
  - **🧪 Run** - a session runs what the 🧪 finding names and reports the
    result, when the run is small or medium and needs nothing only I
    have. A large run, or one that needs a cluster, a deploy or a
    credential, is 🙋 Your call, with the exact command for me;
  - **🙋 Your call** - a decision only I can make; the question and its
    options are written out under the finding, as "The calls and Profiles
    of a CR" says.
- **A fix that needs a history rewrite is never a row.** A reword, a
  squash or a split of a commit below HEAD, or a rebase onto a moved
  base, stays where the review already says it: the commit's call, its
  finding, and the Git row, **IM11**. The CR recommends it. That a branch
  is behind its base is no finding; whether it needs a rebase to merge is
  said on the Git row.
- **Fix Profile** - the Evidence that the fix would work, and its Size and
  Difficulty; for a run, Size says how long it takes, not how hard it is.
- **Blocker** - under Before it merges only: what the row closes, as
  "Hard and soft merge blockers" gives it. Optional has no Blocker
  column, since its rows hold nothing.

### The ending — after To do, every CR

**The CR closes on its verdict, stated once, under `# Summary`**: the
section calls, then the branch call, then the 🏓 line when To do holds a
row, so the verdict is the last thing in the file. The file never holds
its own path, as `deliverables.md` says.

```
# Summary

| # | Section | Findings | Call | Blocker |
|---|---|---|---|---|
| **SC1** | <a section's title> | <what is still open in its rows> | <its worst call that holds the merge> | <the worst blocker its rows carry, or -> |

**Branch call:** <the branch's call (what holds the merge, by level and kind) (its badge)>

🏓 <the ask, by the branch call>: for the repeat review, hand me the coder's ping-pong on this review: for each To do row, what was done, where, how it was checked, or why it was left.
```

- **The 🏓 line asks for the coder's answer**, and how hard it asks follows
  the branch call. Its opening, then the rest word for word as above:
  - **Any call but ✅ Merge it**: "I expect a ping-pong" - the branch
    holds on its rows, so the answer is owed.
  - **✅ Merge it**: "Optional, I am not expecting one - you can hand me
    a ping-pong if you want to" - the branch merges as it is, and nothing
    waits on the answer.

  A CR whose To do holds no row leaves the line out. A
  CR over several repos, as `code-review-cases.md` gives it, prints it
  once, after the Overall call, with the opening of the Overall call.

- **The section calls show where the branch call came from**: one row for
  each section whose rows carry a call of "The calls and Profiles of a
  CR", in the order "The CR's sections" gives them, titled as its heading
  is.
  - **Findings** - what is still open at HEAD across the section's rows,
    counted as a row's Findings are: a finding a later commit fixed is no
    longer counted. A section with no rows reads `➖ Irrelevant`, and its
    Call `-`.
  - **Call** - the worst call among the section's rows that holds the
    merge, in the order the branch calls give, so the section shows where
    the branch call came from: `⏳ Not reached` beside `🔴 1` says a goal
    is not built as well. With none that holds it, the section's green
    call: `✅ Ship it`, `✅ Holds`, `✅ Met`.
  - **Blocker** - the worst level a row of the section carries, with
    every kind at that level, as "Hard and soft merge blockers" gives it:
    `⛔ Hard: code, bad test`, and `-` when it has none. Which row it is,
    and what clears it, is To do's to say.
- **The branch call's bracket names what holds the merge, by level and
  kind**: the hard blockers first, then the soft, each kind with its To do rows, the
  kind as their Blocker cell gives it - `hard - code: **TD1**, bad test:
  **TD2** · soft - untested: **TD3**`. The call carries the
  badge of its worst blocker, with every kind at that level, and a ✅ Merge
  it names nothing.

### Review Process

- **For every 🔴, write the concrete failure scenario**: what input/state, what goes wrong, at which `file:line`
- **Write every SHA as its first 10 characters** (`git rev-parse --short=10`), everywhere in the CR
- Be specific: show me the exact line numbers and code
- If something is wrong, say it's wrong - don't sugarcoat, and don't be nice about it: I want to know
- Don't assume I know what you're talking about - show me the code

### Example Review Flow

One commit's review, as it sits under `## In detail`:

````
### C1 · Commit 1 of 4: perf(validator): Reduce validation time by 50%

**Checked:** traced `validate_all()` into the new lookup; ran `test_lookup` and `test_validate_all`, both pass; grepped every caller of `lookup()`: each builds the key the same way.

#### F1 · 🔴 BUG: blacklist lookup crashes on an empty pod list

- **Where:** `validator/hash.py:88`, `pods[0].name` runs before the empty check
- **Fails when:** the gateway returns zero pods, which happens on every cluster cold start.
- **What goes wrong:** an IndexError kills the validator loop, and no pod is validated until a restart.
- **Traced:** from `validate_all()` at `validator/hash.py:40`; nothing guards the call.
- **Fix:** return early on an empty list, before the first index.

#### F2 · 🟠 RISK: the failure metric never fires on the timeout path

- **Where:** `validator/hash.py:123`, logs "pod failed" and never calls `record_failure()`
- **Triggers when:** a pod times out, the most common real failure.
- **What goes wrong:** Grafana shows zero failures during an actual outage.
- **Traced:** read both failure paths; only the error path calls `record_failure()`.
- **Fix:** call `record_failure()` before the log on the timeout path.

#### F3 · 🟡 QUALITY: the message claims a 50% speed-up nothing backs

- **Where:** the commit message, "Reduce validation time by 50%"
- **Why:** the diff swaps hashX for hashY, and nothing in it or in the message measures the time.
- **Fix:** drop the 50%, or add the measurement behind it to the body.
````

### Writing out the fix

**Every fix is written out under its finding and never applied, as
`SKILL.md` says**: the diff you would apply, the new commit message, the
split. Whether a finding is fixed now, ticketed or shipped knowingly is
my call. A fix that gives a piece of state a second writer, or adds state,
is written out with who writes it today, who would after, and what
happens when both write. A fix shown under a finding carries that
finding's tags, never an assessment.

### Bottom Line

**Be unmistakably clear about two things: is it broken, and do I have to fix it now.** Thorough, clearly triaged, and explicit about what blocks the merge. All three, every time.
