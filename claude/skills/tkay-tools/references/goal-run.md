# A goal run, nightly or live

**A goal that builds something has two parts: the work it does, and how
it runs.** The goal for the work - a plan's sections, or a request - names
the work, checks it while I am awake, and says what stops it. This file is
how such a run usually goes, whatever the work - a recommendation, not a
form: each goal is built for its work, a part that does not apply is
dropped, and a risk the work carries gets a part of its own.

## A nightly goal and a live goal

**A goal is nightly only when I ask for one in that word** - "a nightly
goal on <plan>", "a nightly goal for <what>". Every other goal is a
live one, and I never have to say so.

- **A nightly goal runs with nobody there to answer.** It is built to
  never prompt and never stop: it takes every choice it can undo, and
  waits only on what it cannot take or cannot undo, as "What the run
  does" says.
- **A live goal runs with me there.** The work, the CR
  cycles, the suites and the report are the same, but I am there: every
  point where a nightly goal would decide for me is a question to me,
  asked as any live work asks it, and the run waits for the answer - a
  review's To do row marked as needing me, a hole in the plan, a gap a
  request leaves, a large test run, a command that needs a prompt.

**The goal says which it is, in its first line, loud and plain**, at the
top of its file above everything else, and as the first line of the reply
that hands it over:

```
**This is a nightly goal: it is built to run with no prompt, and it
decides for itself whatever it can undo.**
```

```
**This is a live goal: it asks me whenever it needs me.**
```

The same sentence, without its bold, opens the `/goal` line, so the run
and the goal's checker both read it first.

## Before the goal is handed over

**Some of these checks are slow, and each is mine to take or leave, for
a nightly goal and a live one alike**: the hunt - a fresh subagent
reading the plan or the request against the code for what it leaves
open, as the work's own file gives it - the start of each suite in
step 1, the start of the UI in step 8 when the goal has the screenshots
step, and the fresh subagent's read of the written goal in step 9.
Right after the quick checks - steps 3 to 7, and the rest of step 8 -
and before any slow one starts, each is put to me as a yes or no of its
own, all of them in one reply, each with:

- **what it covers**;
- **what goes wrong without it**: for a nightly goal, what the night
  loses; for a live goal, what the run stops and asks me instead;
- **what it costs to run**: what it starts - for the hunt, a fresh
  subagent reading the work against the code; for the suite starts, each
  suite up to its first lines, never its whole run; for the UI start, the
  UI up to its first page; for the read, a
  fresh subagent reading the written goal - and how long this session
  measured the same kind of check to take when it last ran one, or
  "time not known" when it ran none. Never a guessed time;
- **a recommended yes or no**, with its one reason.

Every other check here runs without asking. A check I decline is not
run, and the goal's Drawbacks name it with what it leaves uncovered.

**The checks that do not wait on each other run side by side**: step 1's
inventory and, for a nightly goal, step 2's search start while the
question waits, and the hunt joins them on my yes, each in a subagent of
its own or in the session itself. What they find reaches me in one
reply. The suite starts follow the inventory, and step 9's read comes
last, since it reads the written goal. An answer of mine that changes
which paths the work touches sends the inventory back over those paths,
and the suite starts that rested on them begin again.

1. **The test commands**: the repo's own check commands and the tests the
   work names, with every package or file named one by one.
   **The suites are the relevant ones, picked from an inventory**: every
   test entrypoint the repo has - its test build tags, its runner's test
   targets, its CI test jobs, scheduled and manual ones included - mapped
   to the paths the branch changes, each in or out with its reason, and
   shown to me before handover. CI's own job commands are preferred to a
   hand-picked subset, except as the next paragraph narrows one; one the
   goal's author is unsure of runs, and the repo's quick unit command
   always does.
   **A suite that takes longer than about half an hour is scoped to the
   branch**: its CI command, narrowed by the runner's own filter to the
   tests that touch what the branch changes, each group of tests in or
   out with its reason, shown to me with the inventory. The whole suite
   is the CI's to run: a night spent on the tests the filter leaves out
   is the CI's to spend, and their failures cost a rerun. A filter that
   selects most of the suite is no narrowing, and the budget alone bounds
   that run.
   **Each suite gets a time budget, written into the goal**: its last
   known run time - the CI job's, or a log on disk - and half as much
   again. A narrowed suite has never run, so its budget is the whole
   suite's run time scaled by the share its selected tests take in the
   CI's per-test timings, plus the set-up time the whole suite's log
   shows, when it shows one, and half as much again, shown to me beside
   the filter.
   With no run time known, or no per-test timings for a narrowed suite,
   I am asked for one before handover. Each runs in its checkout by the
   tool's own directory flag, or `env -C <checkout>` for a script
   that has none, and is shown to test the branch before handover - the
   suite started and its first lines checked when I took the suite
   starts, the step that runs its tests read when I declined them. A
   claim about where a script runs its tests is never written into the
   goal unchecked. Declined, the starts leave unseen a suite that fails
   only inside the sandbox: the run meets it, and that suite's result
   waits on me.
   **A suite started for that check is started as the run will start
   it**: inside the sandbox, where the harness sandboxes shell commands.
   A step that fails there because of the sandbox - a socket it cannot
   reach, a path it may not write - is written into the goal as one to
   run outside it, so the run does not find that out at night.
2. **For a nightly goal, every step that would stop for a permission
   prompt** - a command a permission rule or a hook asks about, a write
   the sandbox denies, a step only I can take. Each is reshaped so it does not ask, or, when it is the
   last step, the goal ends with "or stop when only <the step> is left".
   A command the work is likely to improvise that `unwatched-goal.md`
   gives no route for gets its own route written into the goal.
3. **The rules the run needs are written into the goal, from this
   skill's own files**: how commits are cut (`commit-boundaries.md`) and
   worded (`commits.md`), and how a CR's To do is fixed
   (`fixing-review-findings.md`), beside the CR's model, effort and prompt
   that "What the run does" gives, and, for a goal with the screenshots
   step, how they are taken (`ui-screenshots.md`). None is read from a
   skill the session happens to have loaded, so the run works the same
   whatever skills it loads.
4. **The branch**: the run works on the branch the repo's checkout is
   on. On the default branch, unless I have said the repo is worked on
   it, the goal creates a new one. When the work does not belong on the
   current branch, say why in one sentence and ask whether the goal
   creates a new one.
5. **The repo's checkout is clean**, checked with `git status --short`:
   the run commits there, so uncommitted work would ride along under its
   builds and tests. The goal says the checkout is the run's until it
   ends.
6. **Every connection the run needs is up**, read before handover: a VPN,
   a login or token with time left for the whole run, a remote host the
   work builds or tests against. One that is down is a step only I can take: it is put to me
   before handover, and the goal names it as mine, to run before the run
   starts.
7. **For a nightly goal, the harness compacts the conversation on its
   own**: `autoCompactEnabled` is not `false` in any Claude Code settings
   file the run loads. With it off, the run stops at the context limit
   and waits for a `/compact` nobody types. When it is off, turning it on
   is a step only I can take, listed before the `/goal` line.
8. **When the work changes what a UI renders, the goal gets the
   screenshots step** "What the run does" gives - a page, a component or
   a style the plan or the request changes. No request of mine is needed
   for it. The goal writes out how the run starts the UI against the
   branch - the command, the data it needs, the address it opens - and
   the states the work touches, read from the plan or the request; the
   run reads the final diff for any it adds. A sign-in the UI needs is a
   connection, as step 6 gives it; when a nightly goal cannot have one,
   its screenshots wait on me and the goal's Drawbacks say so. Work that
   changes no UI gets no screenshots step.
   **When I took the UI start, the UI is started once before handover, as
   the run will start it**: inside the sandbox, where the harness
   sandboxes shell commands, up to its first page. A step that fails
   there because of the sandbox - a port it may not listen on, a path it
   may not write - is written into the goal as one to run outside it, so
   the run does not find that out at night. Declined, the start is not
   checked before handover: the run meets any failure of it first, and
   the goal's Drawbacks say so.
9. **The session that writes the goal writes into it the last-reply
   line for every way the goal lets a suite, the last CR or the
   screenshots end**, whether
   or not I took the read below: an end with no line the checker would
   accept is a hole in the goal.
   **A fresh subagent reads the written goal** before it is handed over,
   when I took this read, with the repo and nothing of the session's
   reasoning: the suite list against the inventory, each command
   against the checkout and branch it must act on, the stop condition
   against what each phase is for, every subagent prompt for the lines
   that say nobody can answer it and which stop it does not answer, and
   each last-reply line against the stop condition. What it finds is
   fixed in the goal, or put to me. Declined, the read leaves unseen a
   wrong suite list, a command aimed at the wrong checkout or a stop
   condition its last-reply lines do not meet: the run meets each.

**A nightly goal is written only once nothing is left that would stop it
reaching its end without me.** Before writing it, look for every such
stop - a step only I can take, a command that would prompt, and, when I
took the hunt, a hole in the plan or the request that would stop the run
or send it the wrong way - and put each to me, all in one reply. My
answers go into the goal, and a step only I can take is named in it as
mine, to run before the run starts. Every other gap stays the run's to
decide and record.

Ask me only for that, for the slow checks, for what a step above
puts to me, and for what none of this answers: the repo and the files
that must never be staged.

**One request is one goal, and splitting it is never offered.** A goal
is split only when I ask for that in words that name the split - "make
it two goals", "one goal per night". Nothing else puts the work to me
in pieces: no question before handover, no pick among options, no
second goal file, and no goal that builds a part and leaves the rest.
When you judge the work better run as several goals - more than one
night holds, a part that waits on a step only I can take - the goal is
still written whole, and the reply that hands it over says, in one line
that asks nothing, that you recommend several goals, where you would
cut and why. That line is a note and never a question: no yes of mine
to anything else in the reply splits the goal, and neither does my
silence.

**The goal is written into a markdown file in a scratch directory that
outlives the session, and the reply never prints it** - I open the file
and copy from it. The file opens with "Run these, in order": each step
only I can take, then the `/goal` line, each in its own code block,
numbered in the order to run; the goal's full text and the two lists
below come after. The goal points at no file of
any skill and writes every rule out, so the run does the same whatever
skills it loads. A plan goal still names its plan by its path: the plan
is the work, not a pointer.

**A step listed before the `/goal` line gets a ⚠️ line**, right under
the nightly or live line at the top of the file, and again under it in
the reply that hands the goal over: it names each such step and what
fails without it. The `/goal` line is the one that looks like the whole
job, so it is the one copied alone, and a step it skips fails in the
night as though the branch were broken. A list that holds only the
`/goal` line gets no ⚠️ line. The case that taught it, a goal whose first
step raised a kernel limit the test database needs:

```
❌ **This is a nightly goal: ...**
   Run these, in order
   1. ! sudo sysctl -w kern.sysv.shmall=<value>
   2. /goal ...
✅ **This is a nightly goal: ...**
   ⚠️ Run step 1 before the /goal line: it raises a kernel limit, and
   without it every test that starts the database fails.
   Run these, in order
   1. ! sudo sysctl -w kern.sysv.shmall=<value>
   2. /goal ...
```

**The goal says where it runs, and why, in one line** under its nightly
or live line, below the ⚠️ line when there is one: in the session that
hands it over, by default, so the session that writes the code is the
one that fixes it. It runs in a new session only when I pick one - a
stop found before handover, such as a skill's question before the run's
first change, is put to me with that pick - and the line gives my answer
as the reason. No goal makes up a reason of its own. The case that
taught it, a goal that sent itself to a new session:

```
❌ Paste the /goal line into a new session: its code would not be
   independent of the reviews this session wrote.
✅ Runs in this session: it wrote the code the goal fixes.
✅ Runs in a new session: you picked one when asked before handover.
```

**Under the goal in the file come two lists:**

- **What it does:** one numbered line per thing the run does, in plain
  words and in the order it does them, one naming any departure from these
  files - so the list alone tells me what the run will do. It is checked
  off against the rules of these files one by one before handover, so a
  rule the run needs and the goal left out shows as a missing line.
- **Drawbacks:** two or three one-line bullets on where it may stall, what
  it will not catch and what it decides without me, then one for each
  slow check I declined, with what it leaves uncovered, and one for a
  split you recommend and I did not ask for, with where you would cut.

**The reply says in one line what the goal builds and names the goal
file by its full path.** The `/goal` line names the plan or the
request and the goal file for the run to read first. **It says the
cycles in its own words, never by pointing at the goal file**: up to
three, each a CR, its fixes and then the suites, ending at the first
cycle whose suites phase made no commits, or at the third and its final
CR - so the line alone shows me how many rounds the run owes, and the
goal's checker holds every reply against it. It then states the stop
condition in full - that the cycles ended, in one of those two ways,
each of the three states a suite may end in, the
waiting one for any recorded reason, and the last CR's two ends, its call
or its review waiting on me, and, in a goal with the screenshots step,
every state screenshotted or named as not taken - as things the
conversation will show: the
goal's checker reads only the conversation - it never opens a file - so
a stop it cannot see there is one it cannot judge. The line stays under the
harness's cap on a `/goal` condition.

## What the run does

- **Before any work, the run reads back each step listed before the
  `/goal` line**: the limit it raised, the tool it installed, the
  connection it opened - `sysctl <name>` for a kernel limit, the VPN's
  status command for a tunnel. The goal writes out the read for each
  step, since the run cannot guess it, and each read is run once before
  handover, to see it answer. In a nightly goal, a step that did
  not take is the first item of the report's Needs you, with its command;
  the run spends no fix attempt on a failure that step explains, and
  carries on with the work that does not need it. A live goal asks me
  and waits.
- **Before any work, the run creates its cost file, empty**: the file
  `session-cost-<session id>` in the directory it keeps its own files
  in, the id being the name of the session's own transcript. The file
  marks the session as a goal run, and the report's cost line is read
  from it.
- **One commit per piece of work**, on the branch settled before
  the goal was handed over, in the repo's checkout, by the commit rules
  step 3 writes into the goal and the repo's conventions.
  After each commit, build and test the packages it touched.
- **Every test the run makes goes in its test record**, kept where
  `test-record.md` places it: each build and test after a commit, each
  suite and each rerun, its log in the shape `test-record.md` gives. Each
  CR reads its runs from there, never running one again that passed on
  the code it reviews.
- **The branch never changes during the run.** The run proposes no
  switch, makes none, and creates no branch, even when it comes to think
  the work belongs elsewhere: it says why in the report's "Decided while
  running", and the work stays where it is. Step 4 is the one place a
  branch is asked about.
- **Git runs outside the sandbox from the first call** when the harness
  sandboxes it. Stage explicit paths only; no rebase or reset; a tracked
  file the work deletes goes through `git rm`, never a plain `rm`. Never push
  and never open an MR.
- **In a nightly goal, no command stops on a prompt**: the goal writes
  out `unwatched-goal.md`, with any route step 2 added.
- **Every decision made without asking goes in one list**, with the commit
  that carries it. The work's goal file says where the list lives.
- **No subagent the run starts can ask me anything, and its prompt says
  so.** The goal writes into every subagent prompt that nobody can
  answer it, and that this holds over any rule of a skill it loads that
  says to stop and ask: where it would stop, it takes the answer it
  would recommend, carries on, and opens what it returns with an
  "Assumed" list - each question it would have asked, the answer it
  took, and what the other answer would change. The prompt also says
  which stop it does not answer, one that guards a choice no revert
  can undo: it leaves that step undone, carries on with what does not
  depend on it, and lists the step under "Assumed" as waiting. So a
  skill that gains a question later needs no change to the goal.
  - **Each assumption is a choice made without asking.** A nightly goal
    lets it stand and puts it in the list of decisions made without
    asking, with the other answer and the subagent's work that rests on
    it; a step listed as waiting goes in the report as waiting on me. A
    live goal asks me about each, a step listed as waiting included,
    and when my answer differs from what the subagent did it sends my
    answer to that subagent, which redoes the work that rests on it.
  - **A subagent that returns a question in place of its work is sent
    the answer, and carries on with what it has read** - in a nightly
    goal the answer it recommends, or the one the run would pick when
    it recommends none, either one an assumption like any other, and in
    a live one mine. A question that guards a choice no revert can
    undo gets no answer in a nightly goal: the subagent is told to
    leave that step undone, and the step goes in the report as waiting
    on me. A subagent is never retried unchanged, which asks the same
    question again. One that asks a question its prompt or an earlier
    answer already settles, or asks again about a step it was told to
    leave undone, is not answered again: its work goes in the report as
    waiting on me, and the run carries on.
  - **Only when an answer, or the word to leave a step undone, cannot
    reach the subagent** - it is gone, or the send fails - is a new one
    started, with that answer or that word written into its prompt.
- **Every CR is the fresh agent `fresh-agent-review.md` gives**, started
  for that CR alone, on its model and effort, with its prompt; the goal
  writes out in full the model rule, the effort rule and the prompt.
  Where a CR runs is never asked, in a live goal either: the goal has
  picked the fresh agent. The run fills the
  prompt's slots: what to review is the whole branch, from where it
  forks off the default branch to HEAD, so its call judges what would
  merge; my decisions are the ones the goal holds; decisions taken
  without me are the run's list of them; the spec and the plan are the
  ones the goal names; the test record is the run's; it runs the tests,
  unless I asked for a goal whose CRs only read the code, which the
  goal's "What it does" list then says; its ping-pong is none, since
  each fix commit carries its own message; its scratch folder is the
  run's own scratch directory; and its last line is the rule
  above for every subagent the run starts. It returns the path of its
  CR file. **The run reads a CR's To do by its marks**: a row marked as
  blocking, optional or needing me, or in the section the CR's own line
  above its To do names for that mark, and a row that is both counts as
  needing me. When a CR's rows carry no mark and no line names one, the
  run asks that subagent once to mark them; a row still unmarked counts
  as needing me, and the report says that CR's marks could not be read.
  **The first CR of each cycle is fresh**: its earlier review is none,
  so every cycle gets an independent read. **The rounds
  within a cycle build on it**: each later CR in the cycle is handed the
  cycle's previous CR file as its earlier review, and when HEAD is still
  the tip that file judged and nothing handed to it changed, no subagent
  is spawned. The session works the CR's To do as the fixing rules
  step 3 writes into the goal say, each fix in a dedicated commit, but for
  a row marked as needing me, which it takes as the next rule says. After
  each batch of fixes, a new subagent
  reviews the branch at HEAD, until a CR leaves nothing to fix: each row
  marked as blocking fixed or waiting on me.
- **A nightly goal never stops; it gets as close to the goal as it can.**
  A live goal asks me each of these and waits. In a nightly one, a
  choice left to me - a CR's To do row marked as needing me, a hole in
  the plan, a gap the request leaves, a fix those fixing rules say to
  show and wait on - that one revert
  can undo is taken: the run first builds every piece of work that does
  not depend on it, then the recommended option, in commits of its own,
  and the work that rests on it, so the choice and everything resting on
  it sit at the top of the branch as one range of commits. It goes in the
  report's "Decided while running" with the other options and that range.
  A choice no revert can undo - a data migration, a message sent, a
  resource deleted, an API published to callers outside the repo - is
  never taken: it waits on me, and the run builds everything that does not
  depend on it.
- **What the run cannot take waits on me, and the run carries on**: a
  choice no revert undoes, a step only I can take. It goes in the report
  at once, with its scenario, options and recommendation. A failure in
  code the branch's commits never touched is reported, never fixed: it
  goes in the report as likely there before the branch, waiting on me,
  with no attempt spent on it. **A check that fails there - a lint, a
  build, a check command - is run on the default branch's copy of those
  files in the same pass that finds it**, the copies read with `git
  show` into the run's scratch, never by switching the branch, and the
  report shows both failures side by side: "likely there before the
  branch" is a claim until the default branch shows the same failure. A
  failure the run cannot trace to the
  code gets no fix commit: it is rerun once at the same commit with
  nothing changed, and goes in the report as "passed on rerun, no change"
  or as waiting on me. **A rerun that can show nothing new is not run to
  the end**: the rerun is skipped when every failure of the first run
  shows one error of a tool the repo does not build - the container
  runtime, a socket, a full disk - and the baseline already at hand does
  not show it, or none is at hand; and a rerun is stopped at its first
  failure that repeats the first run's. Such a suite goes in the report
  as waiting on me, with the error it showed or the failure it repeated;
  it is not judged, so no run at the fork point is made for it.
  Anything else gets up to three fix attempts per finding or failing
  suite - an attempt amends the one before it while that one is HEAD -
  and after the third goes in the report as waiting on me. Either way
  the run carries on with the work that does not need it.
- **A suite's failures are read against a baseline: the same suite on the
  default branch.** A test that fails the same way there was failing
  before the branch, whatever the branch touched: it is reported with the
  baseline's failure beside the branch's, and gets no fix attempt. One
  that passes there, or fails another way, is the branch's, and gets the
  attempts above. The baseline comes from what already exists, in this
  order: the CI's result for the commit the branch forks from, or the
  nearest earlier commit of the default branch that has one; then a log
  on disk of that suite on the default branch. The report names the
  commit it is from. A baseline from the CI is from the CI's machine: a
  test it passes there that fails on the branch is checked against a
  local baseline, when one exists, before it is called the branch's.
  **With no baseline at hand, a nightly goal runs the suite once at the
  fork point** before it judges a failure. A live goal never runs
  one: a failure it cannot place is asked about.
- **An item waiting on me is checked again, and retried only on new
  code**: each cycle's CR and suites show whether it is still there, and
  one that no longer shows is marked resolved. It gets one more attempt
  in a later cycle only when a commit since its last attempt changed the
  code around it.
- **A finding that asks for a run, not a code change, gets the run**: a
  claim the review traced and found sound but could not prove. When the
  run it names is one the goal already allows - one of its suites or test
  commands - it runs with the suites, and a failure is handled as theirs
  is; any other goes in the report as waiting on me.
- **The suites run after the CR phase**, in the background, holding
  the machine awake (`caffeinate -i` on a Mac), each with its log in a
  scratch directory that outlives the session. Each failure gets a
  dedicated fix commit and a rerun of that suite, under the three-attempt
  rule above. **A suite past its time budget is stopped**, by the
  runner's own time limit where it has one, and otherwise by `kill <pid>`
  of the suite's own process, whose pid the run keeps - not a wrapper's:
  on a Mac `caffeinate -i -w <pid>`, started on the suite's pid, holds
  the machine awake without wrapping it - run outside the sandbox
  where the harness sandboxes shell commands, since a sandboxed command
  signals only what it started itself. Never a kill by name, which draws
  a prompt. The suite goes in the report as waiting on me, with its log
  so far and how far it got, and what it started and left up is listed
  under "Left running": a suite still running is no state the run may
  stop in, so one with no limit holds the whole run for as long as it
  takes.
- **A suite proves it tested the branch.** Within its first minutes its
  log, or the working directory of its processes, shows which checkout
  and commit it tests; one testing anything else is stopped and started
  again on the branch. Its result counts only when the log shows the
  branch's code ran - a test only the branch has, or paths in the
  branch's checkout. A suite that never tested the branch has not run:
  it is never waiting on me, and no stop counts it.
- **A suite passes only as the goal wrote its command.** What the goal's
  own rules add to a command, and a filter written into the goal, are
  part of the command as written; a change is what the run adds on its
  own to get past a failure - a flag, an environment variable, a version
  pinned by hand, a step left out. A run that got through only with such
  a change has not passed, whatever its exit code. The change may be
  tried, once, to learn where the failure lies; the run goes in the test
  record as failed, its line naming the change, so no review counts it,
  and the suite goes in the report as waiting on me, with the command as
  written, the error it stopped on, the command that got through and
  what was changed. The case that taught it: a suite that could not
  start as written was started with one version pinned and reported as
  passed, and the goal's checker compares each reply with the command as
  written, and refused every reply after it.
- **A later cycle reruns a suite only when its code changed**: a commit
  since its last pass touched the dependency tree of what it builds and
  runs (`go list -deps` in Go) or a file it reads at run time. When that
  tree cannot be worked out, it runs again.
- **The CR phase and the suites phase make a cycle, up to three.** A new
  cycle starts only when the suites phase made commits, so a fresh CR
  reviews them. When the third cycle's suites phase made commits, a final
  CR reviews HEAD and fixes nothing: what it finds goes in the report as
  waiting on me. A CR or a suite that cannot run - no CR file, a suite
  that will not start - is retried once with nothing changed, but for a
  CR subagent that returned a question, which is answered as the rule
  on subagents above says. A CR that still cannot run goes on
  unreviewed: the cycle carries on without it, and that cycle's review
  goes in "Needs you" with why it failed and the request that starts it
  again: a CR of the branch, handed the last CR file that ran. A later
  CR that runs reads the whole branch and closes that item. A suite that
  still cannot run gets a route that starts it on
  the branch with no prompt, and only when none exists waits on me, with
  the exact command for me to run, and the run moves on.
- **A goal with the screenshots step takes them last**, once every fix
  and the final CR are done, on the branch's tip, so they show what would
  merge. The run starts the UI as the goal says and takes them as
  `ui-screenshots.md` gives - every state the branch's diff touches, each
  captioned, what changed boxed in red, and a state it cannot reach named
  with what reaching it takes - into a `screenshots` folder of its
  scratch directory, then stops the UI it started - its own process, by
  its process id, from a command run outside the sandbox where the
  harness sandboxes shell commands, since a sandboxed command signals
  only what it started itself - checks that it is gone, and lists one
  that will not stop under "Left running" with its removal command. It
  never uploads one: it writes one script, for me to run, that finds
  the MR or PR whose source is the branch and
  stops before any upload when there is none, uploads them all with the
  host's own command line tool, and prints each returned link beside
  its caption, ready for the description. A UI that will not come up is
  retried once, then waits on me with its error.
- **Nothing the run starts is left running without my knowing**, as
  `left-running.md` says for every session. When the run ends, what is
  still up goes in the report, each with its removal command: a live
  goal asks me to remove them, as a proposal with its assessment, and a
  nightly goal leaves them as the last "Needs you" item, with the one
  command that removes them all.
- **A report in that scratch directory stays current, written for the
  morning.** Its top is what only the run knows, in plain words a teammate
  follows - no SHA or log line, two or three sentences an item at most;
  then the paths of every file it made; then the final CR, in full:

  ```
  # Goal run: <the plan file, or the request in a few words>

  <the final CR's call on the branch, or "Not reviewed"> - <how far the work got, in one sentence>
  <the branch> · <N> commits · ran <how long> · <how the run stopped>
  tokens: <the session's own>M · <with its agents>M (cache reads <n>M · cache writes <n>M · output <n>M · input <n>M)
  cost: $<n>, Claude Code's estimate at list price, agents included

  ## Needs you
  N1. <what happened and why it needs me, in two sentences> (To do 3)
      a) <an option> - <what it costs>
      b) <another option> - <what it costs>
      I'd pick <a or b>: <why>. Reply "N1 a" or "N1 b".

  ## Decided while running - check these
  D1. <the choice, the options it passed over, and the commits that rest on it>

  ## Suites
  - <each suite: passed on the branch, failed, or waiting - its log in Files;
    for a failed one, which failures are the branch's and which the baseline has>

  ## Screenshots
  - <the state it shows>: <full path>
  - not taken: <the state> - <what reaching it takes>
  - upload them all: <the upload script's full path>

  ## Left running
  - <what it is, and what started it>: <the command that removes it>

  ## Files
  - <what it is>: <full path>

  ---

  <the final CR, in full - or the last CR that ran, under the line naming the commits it never read>
  ```

  - **The two lines under the title answer "can I merge?"**: the final
    CR's call on the branch, with "reviewed with no review standard"
    when the CR says so - or "Not reviewed" when the last CR could not run,
    so the commits since the last CR that did run have been read by no
    review - how far the work got, and whether the run stopped on its own
    or after its third cycle.
  - **The tokens line says what the run spent**, read once when it stops
    from the transcripts Claude Code keeps under the `projects` folder of
    its config folder: the session's own `<session id>.jsonl`, and every
    agent's `agent-*.jsonl` under the `<session id>/subagents` folder
    beside it, at any depth, since a workflow keeps its agents' transcripts
    in folders of its own below that one. Each reply
    is counted once by its message id, since one reply is written on
    several lines, and each kind of token is summed from its `usage`:

    ```
    jq -s '[.[] | select(.type == "assistant" and .message.usage) | {id: .message.id, u: .message.usage}] | unique_by(.id) | map(.u) | {cache_reads: (map(.cache_read_input_tokens // 0) | add), cache_writes: (map(.cache_creation_input_tokens // 0) | add), output: (map(.output_tokens // 0) | add), input: (map(.input_tokens // 0) | add)}' <transcript>...
    ```

    Run once on the session's transcript, then once on it with every
    agent's; a transcript that cannot be read leaves the line as "tokens:
    unknown", with why.
  - **The cost line says what the run cost in dollars**, read when it
    stops from the cost file the run created before any work. A status
    line fills that file: Claude Code hands a status line command its
    own estimate of the session's cost, as `cost.total_cost_usd`, and a
    command that writes the figure into a session's cost file when the
    file exists, and never creates one, leaves the last figure for the
    report. The transcripts hold no dollar figure, and one worked out
    from the tokens needs a price list that goes stale. A file still
    empty leaves the line as "cost: unknown", with why.
  - **Needs you** holds every item waiting on me, in the order to act,
    each numbered N<n> with its scenario, options and recommendation, and
    ending with the reply that settles it; one that is a row of the final
    CR's To do names it. With nothing waiting, it says so in one line.
  - **Decided while running** holds every choice the run made alone,
    numbered D<n>: a choice left to me that it took, with the options it
    passed over and the range of commits that rests on it, every gap decided as the code
    around it would decide it, each with its commit, and every answer a
    subagent assumed, with the other answer and the work that rests on
    it. On a plan, they are
    the plan's "Decided while executing", in plain words.
  - **Suites** gives each suite's result on the branch: passed, failing
    only as its baseline does, failed, or waiting on me, and a suite that
    passed only on a rerun says so, as does one that ran through a filter,
    with the filter, each with the tree it ran on and how long it
    took, as its entry in the test record names them. A suite that got
    through only under a changed command is waiting on me, with the
    change. A failed suite says which failures are the branch's and which its
    baseline already has, and names the baseline's commit.
  - **Screenshots**, in a goal with the screenshots step: each
    screenshot by its caption and full path, each state not taken with
    what reaching it takes, and the upload script, so the MR gets them
    the moment the run ends. A goal without the step leaves the section
    out.
  - **Left running** lists every resource the run started that is still
    up, each with the command that removes it; with none, it says so in
    one line.
  - **Files** lists every file the run made or was given, each with what
    it is and its full path: the goal file, the plan or the request, every
    CR file by cycle and round, the test record, every suite's log by
    suite and cycle. Only files that exist are listed.
  - **The final CR**, in full, as its file holds it, below the line: the
    run's last CR comes after its last fix, so it is copied once, when the
    run stops, and the report answers why the branch is or is not ready
    without a second file. When the last CR could not run, the line is
    followed by the last CR that did, under a line naming the commits it
    never read, or, when none ran, a line saying no CR ran.
- **It stops** when a cycle's suites phase made no commits, or when the
  third cycle and its final CR are done. Either way the report shows
  every piece of work done or stopped for a recorded reason, the last CR
  blocking nothing but what waits on me - or, when it could not run, its
  review waiting on me in "Needs you" - and every suite and every run a
  finding asks for in one of three states: passing on the branch - at
  HEAD, or at a commit since which nothing touched its code - failing
  only where its baseline fails the same way, or waiting on me for a
  recorded reason, and, in a goal with the screenshots step, every state
  the branch touches either screenshotted or named as not taken. **The
  run's last reply is the two lines under the
  report's title, then one line per rule of the stop condition with what
  shows it holds - each suite, the commit it passed at and the log line
  that shows it ran on the branch, and for a suite failing as its
  baseline does, each such test with the branch's failure line beside the
  baseline's; the last CR's call, or that it could not run and why; the
  cycle count; and, in a goal with the screenshots step, how many states
  were screenshotted, each state not taken with why, or the UI's error
  when it never came up - then the report, named by its full path.**
  It is written only once the stop holds, and the checker judges the
  `/goal` line against it.
