This file is read only when one of its cases comes up: a CR over more
than one repo, a view of a CR, a CR asked for on an MR or PR link, a
repeat CR, or a CR after an earlier one's fixes. `code-review.md`, beside
it, is the standard each case changes.

## A CR over several repos: one CR, each section split by repo

**A CR over more than one repo is one CR in one file**, with every section
of "The CR's sections" in `code-review.md` in its order, and **each section split by repo**.
Right under a section's heading - or, in `# Commits` and `# To do`, under
each of their own subheadings, `## In short`, `## In detail`,
`## Before it merges` and `## Optional` - come its parts, one heading
level below it:

- **1.** **`Across repos`** - only what needs more than one repo to hold
  or to fix: a goal the repos meet together, a rule broken between them,
  a To do row whose fix touches two. A section where nothing spans the
  repos leaves this part out.
- **2.** **`Repo <repo>`**, one per repo, in merge order, or in the order
  the title names them when the branches merge independently - only what
  lives in that repo. A repo with nothing in a section says why in one
  line, as an empty section does.

**Each row lives in exactly one part**: `Across repos` when it needs more
than one repo, otherwise its repo's part, never both.

- **Each repo's part of Design and Implementation lists every rule**, as
  a CR of one repo does; `Across repos` lists only a rule broken between
  the repos.
- **Under `## In detail`, a commit's review sits one level down** inside
  its repo's part: every heading "Mandatory output shape per commit" in
  `code-review.md` gives it takes one `#` more.

**Numbers run through the whole section, across its parts**, so a number
names one row with no repo tag - the changes, the goals and the To do
rows. Two kinds of row are numbered within each repo instead: the
commits, **C1** to the last in each repo's branch, and the rows of Design
and Implementation, which keep in every part the numbers every CR gives
them. Inside a repo's
own part a bare **C2** is that repo's; anywhere a reference could mean
either repo - an `Across repos` part, the seam sections, the overall
call - it carries its repo in front, `<repo> **C2**`, `<repo> **DS4**`.

**The title names every repo**: `# Across repo <repo> branch <branch>,
repo <repo> branch <branch> CR`. The overview's `Across repos` part says
what the change does across the repos and holds the Given line; each
repo's part says what its branch does.

**The seams are what only a CR over several repos judges**: what one repo
reads that another writes - an API, a flag, a values key, a metric name.
Four sections hold them, never split by repo, the first three right after
`# Incidents` and the fourth right after `# Commits`:

- **1.** **`# Seams`**: one **SM** row per promise between two repos,
  checked from both sides. Only a pair of repos that touch gets rows.

  ```
  | # | Between | The promise | How we know | Work | Call | Blocker |
  |---|---|---|---|---|---|---|
  | **SM1** | <repo> and <repo> | <what one reads that the other writes> | <the read or run on both sides> | <repo> **C2**, <repo> **C1** | ✅ Met | - |
  ```

- **2.** **`# Version mismatch`**: one **VM** row per seam and side that
  can run new while the other side still runs old - during a rollout, and
  during a rollback.

  ```
  | # | The mix | How we know | Work | Call | Blocker |
  |---|---|---|---|---|---|
  | **VM1** | **SM1**, new <repo>, old <repo>, rollout | <the read or run> | **SF1** | ❌ Missed (<what breaks>) | ⛔ Hard: code |
  ```

- **3.** **`# Order`**: two lines - **Merge:** the order the branches
  merge in, or that they merge independently; **Deploy:** the order they
  go live in, which can differ from the merge order.
- **4.** **`# Seam findings`**: every finding that lives between two
  repos rather than in one, worst colour first, each under `### SF<n> ·
  🔴 BUG between <repo> and <repo>: <what breaks>`, its colour tag as a
  commit's finding gives it, with the file and line on each
  side, how it fails, the fix written out and its Fix Profile, as a
  commit's finding gives them. A seam finding lives here once and is
  never also a finding on a commit.

When the repos share no seam, `# Seams`, `# Version mismatch` and
`# Seam findings` each say so in one line, and `# Order` still gives both
orders.

**SM** and **VM** rows take the calls of a row of a spec table. **A seam
finding's To do row** goes in the part of the repo that makes the fix,
with **SF<n>** in its Where cell, or in `Across repos` when the fix spans
two repos. **SF1** goes on the Work line of the change entry the fix lands
in, beside its commits, and from there counts exactly as the same finding
on one of those commits would: it moves the entry's call, carries the
blocker badge that finding would carry, and its To do row goes in the
table that finding's row would. When a seam finding that would move a
call lands in no change a branch makes, that repo's part of `# Changes`
gets an entry for it, `• **CH<n>** <what the fix adds>` with
`**Work:** not built: <what the fix adds>, **SF1**`, and that entry takes
the call.

**The Summary splits the same way, and ends on one overall call**:
`Across repos` holds the rows of the seam sections and of every section's
`Across repos` part, and each repo's part holds its sections' rows and
ends on that repo's `**Branch call:**`. Below the parts,
`**Overall call:**` is one of the branch calls, following from every
repo's branch call and the `Across repos` rows as a branch call follows
from its sections, the worst deciding.

**A view of a CR over several repos shows each section it holds whole**,
every part of it. A repeat CR keeps the numbers of the **SM**, **VM** and
**SF** rows as it keeps a bycatch row's.

## The views: CR, CR Digest, CR Brief and CR Summary

**A CR comes in these views, each asked for by its name**, and the view
sets what the CR's file holds; chat shows the same few sections whatever
the view, as `SKILL.md` says:

- **CR** - every section.
- **CR Digest** - every section but `## In detail`.
- **CR Brief** - `# Overview`, `# To do` and `# Summary`.
- **CR Summary** - `# Summary` alone.

**A Digest, a Brief or a Summary is only of a CR already done in this session**:

- **This session already reviewed the branch**: the sections are rebuilt
  from that review under "A repeat CR". A commit whose review is carried
  is not written again; a commit that needs a fresh review brings its
  review back under `## In detail`.
- **No CR of the branch in this session**: the view is a full CR. Every
  commit is reviewed, and the file is every section.

**A table is never cut to fit a view.** A section is in a view whole, or
not at all.

## A CR asked for on a link

**When I ask for a CR on an MR or PR link, the link names what to review, not
where the review goes.** A link on its own asks for no review. The review runs
locally, to its file and to chat as `SKILL.md` says:

- **The MR itself is read through its API**: the description, the review
  threads and the pipeline. The description is a spec source, read for
  goals as "The spec tables" in `code-review.md` says.
- **The code is read from git, not from the web diff.** Fetch the MR's head
  with no local destination - `git fetch origin
  refs/merge-requests/<iid>/head` on GitLab, `refs/pull/<n>/head` on GitHub -
  and pin its SHA at once with `git rev-parse FETCH_HEAD`: the next fetch
  overwrites `FETCH_HEAD`, and after a fetch of two refs it resolves to the
  first. Review that SHA with `git log`, `git show` and `git diff` against its
  target branch. Never fetch into a named ref (`<src>:<dst>`): the ref stays
  in the repo after the review. The current branch and the working tree stay
  as they are. If no checkout of that repo is open, ask where it is.
- **Nothing goes back to the link.** No note, no draft note, no inline
  comment, no suggestion, no approval, no resolved thread, no label, and no
  review tool's commenting mode. Each of those runs only when my message
  asks for that one in plain words.

## A repeat CR

**An earlier review of a commit is knowledge the CR starts from, never work
it repeats - even when I ask for the CR "from scratch".** The earlier
review is one still in this session's context, or a CR file the request
hands to the CR. While the commit's code is unchanged, what that review
found on it stands: its code is unchanged when its tree and its parent's
tree are the ones the earlier review saw, which together pin its diff
and everything below it. Carry its findings over, with one line naming
the review they come from, and spend the effort on what changed. Compare
`git rev-parse '<sha>^{tree}' '<sha>~1^{tree}'` for each commit with the
same for the commit in its place in the earlier CR's In short table.

**A ping-pong handed with the earlier review is read as "Was it fixed?"
says.**

**What is carried is the findings; the call is decided again.** A commit
judged on its own does not change, but the branch around it does: a later
commit that fixes its 🔴 or 🟠 turns its call to 👌 Fixed later (by
`<sha>`), and a later commit that breaks it gives it a new finding. Its
section is rewritten only where the call moved.

- **The same tip is that review.** When HEAD is the commit an earlier
  review's In short table ends on, and nothing else the CR is judged
  against - the plan it was given, a list of decisions - changed since,
  nothing is reviewed: the CR is that review, given again with one line
  on top naming it and why it stands, and its file is a copy of that
  review's file under the same line.
- **The same HEAD tree is a recut, never a review.** When HEAD's tree is
  the tree of the tip the earlier review judged (`git rev-parse
  'HEAD^{tree}'`), the branch's code is what was reviewed, however its
  commits were reworded, split, squashed or reordered. No code is read
  again: each code finding is carried to the commit that now holds its
  line, and each new commit gets only what a recut can break - its
  message against its diff, its one-thing boundary, and one build-and-test
  run unless it was told to read the code only.
- **The same SHA keeps its findings.**
- **A new SHA over the same trees changed only commit messages** - a reword
  of it or of a commit below it, a rebase that moved nothing else. Its code
  findings are carried; a message that changed is reviewed again, and its
  findings and call follow the new message.
- **Once HEAD's tree has changed too, a commit with a new tree gets a
  full review or keeps the one it has.** `git range-diff <old base>..<old
  tip> <new base>..<new tip>` pairs the two versions commit by commit. A
  full review, tests included unless it was told to read the code only,
  goes to a commit whose own diff changed, to one with no pair, to one
  whose pairing looks wrong after a heavy rewrite, and to one whose diff
  reads the same while the code below it moved under it: `git diff
  --name-only <old sha>~1 <new sha>~1` names a file the commit touches,
  whether a moved base or a changed commit below it put it there. Any
  other paired commit keeps its review, and one whose message alone
  changed gets the message read. When the old commits can no longer be
  read, no commit has a pair.
- **Only a review still in the context, or a CR file handed over, is
  carried.** One summarised away, or from another session, with no file
  handed over, has lost the findings it would carry; review that commit
  again. A file carries only the commits its In short table names by SHA
  and its `## In detail` reviews; a CR Digest's, a CR Brief's or a CR
  Summary's file holds no reviews and carries none.
- **The outcome is judged afresh whenever the tip moved.** Each new or
  rewritten commit is read against the carried ones, and a carried commit
  that a later change breaks gets the finding. Every section but the
  carried reviews is rebuilt for the branch as it now stands.

## Was it fixed? — a repeat CR after the fixes

**"Is it fixed?", or a CR asked for after an earlier one's fixes, is a
repeat CR that answers row by row, never a tick-off of the old findings.**
It starts from the earlier CR's file and reads the change as "A repeat CR"
says - a recut check when HEAD's tree is unchanged, the pairing of old
and new commits otherwise. Every line changed since is new code: a fix can carry a bug of
its own, and one it opened is a finding like any other.

It is a CR in full, with one section more, right after the overview: the
earlier CR's To do, each row with what became of it.

```
# Was it fixed

| # | What was to do | Where | Now |
|---|---|---|---|
| **TD2** | <what the fix does> | **C3**'s 🔴 (G2) | ✅ Done (**C6**) |
| **TD3** | <what the new commit adds> | new commit (G3) | ❌ Still open (no commit adds it) |
```

- **#**, **What was to do** and **Where** are the earlier row's, as it was
  written.
- **Now** - one of four: **✅ Done (<the commit>)**, the fix is in and what
  it answered now holds; **❌ Still open (<why>)**; **🙋 Answered (<the
  decision and its commit>)**; **🧪 Ran (<the result and its log>)**, and
  a run that failed is ❌ Still open with the failure.

**A ping-pong handed with the earlier CR - the coder's answer to it, item
by item - is read before the code changed since, and every row of it is
checked against the code**: it is the coder's claim, never a verdict, as
a commit message is.

- **Each row is checked**: the fix is in the commit and the place it
  names, it closes what the item asked, and the check it names would show
  it. A row the code does not bear out is a finding on the commit that
  claimed it, or on the commit that should carry the fix when the row
  names none. The item is open again at the colour it had: a false claim
  changes no colour.
- **The Now cell is the review's own verdict**, from the code, whatever
  the ping-pong says; where the two disagree, the cell's bracket says so,
  naming what the ping-pong claimed.
- **A ping-pong in any shape is read the same way**, as claims to check,
  and with none the review reads the changes as it would anyway.

