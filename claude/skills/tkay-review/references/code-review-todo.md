# The To do section

Every review reads this file: it says what the `# To do` section holds
and how it is written. `code-review.md`, beside it, gives the sections
around it.

**To do is read on its own.** Someone who has opened neither the code nor
the rest of the review can tell from it what is needed, why it matters
and when it is finished. The finding keeps the technical side: how it was
traced, the code, the fix written out.

```
# To do

## In short

### Before it merges

| # | What to do | Findings | Call | Blocker |
|---|---|---|---|---|
| **TD1** | Choose what a caller gets when the service is full: an error at once, or a wait | 🟠 1 · 🙋 1 | 🙋 Your call | ⛔ Hard: decision |
| **TD2** | Stop one unreachable server from ending the check of all the others | 🔴 1 | 🔧 Fix (product code) | ⛔ Hard: code |

### Optional

| # | What to do | Findings | Call |
|---|---|---|---|
| **TD3** | Correct a comment that names a limit the code no longer has | 🟡 1 | 🔧 Fix (product code) |

## In detail

### TD1 · Choose what a caller gets when the service is full: an error at once, or a wait

- **Why it matters:** today the caller waits with no limit, so one busy minute leaves every caller hanging.
- **What to do:** pick one:
  - **a)** answer with an error at once, and callers try again
  - **b)** let the caller wait, for a few seconds at most
  - I'd pick **a)**: callers already try again on an error.
- **Done when:** a test shows a caller gets that answer when the service is full.
- **Details:** **F2** in **C1** · closes **A2** · **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy

### TD2 · Stop one unreachable server from ending the check of all the others

- **Why it matters:** ...
```

## In detail: one entry per row

**Every row has its entry, in the tables' order**, headed by its number
and its What to do cell, word for word. Its lines, in this order:

- **Why it matters** - what goes wrong today, and for whom, in one to
  three sentences.
- **What to do** - the action, in a sentence or two. A decision lists its
  options, what each one costs, and the one you recommend with the
  reason. A run gives the exact command, how long it takes and what I
  have to supply.
- **Done when** - what shows it is finished: a test, a run or a read,
  never "it is fixed".
- **Details** - the one line for references: the finding it settles by its
  **F<n>** and where that lives - the commit, the seam finding, the
  bycatch row or "new commit" - then the rows of the sections above that
  it closes, then its Fix Profile.

**How the words are chosen:**

- **The title starts with a verb and names one outcome**: "Stop...",
  "Choose...", "Add a test that...". Never "look into" or "handle", which
  have no end.
- **No function, file, flag, SHA or row number stands in a title or in the
  first three lines**; a command to run is the exception. A name that
  cannot be avoided is explained where it stands.
- **The entry never copies the finding's text.** It says the same thing
  for a reader without the code, and the two must agree.
- **Small optional fixes of one kind share a row**, one bullet each under
  What to do, so a long review does not become dozens of entries. A row
  that holds the merge is never shared.

```
❌ fail the manager pass only on a deploy-step error, and log a refused ask
✅ Stop one refused request for machines from marking all scaling as failed
```

## In short: two tables

- **`### Before it merges`** holds every row that holds the merge: a 🔴 or
  🟠, a row not built, a run, a decision a 🙋 marks. With none, it is
  one line: "Nothing blocks the merge." A bycatch row never holds the
  merge, whatever its colour: it goes under Optional, a 🙋 Your call row
  included, and Optional is worked through like the rest, as "What it
  holds" below says.
- **`### Optional`** holds the rest. With none, it is one line: "Nothing
  optional."
- **With no row in either, the section is the one line "Nothing to do."**

**When a prompt asks for each To do row marked blocking, optional or
needing a decision, these tables are those marks, and the review says
so in one line above its To do**: a row under Before
it merges is blocking, a row under Optional is optional, and a row whose
Call is 🙋 Your call needs a decision, in either table. Nothing is added
to a row.

The cells:

- **#** - **TD1**, **TD2** down both tables in one count: within each,
  🙋 rows first.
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
  - **🙋 Your call** - a decision only I can make; its entry gives the
    question and the options in plain words, and the finding holds them
    too, as "The calls and Profiles of a CR" in `code-review.md` says.
- **A fix that needs a history rewrite is never a row.** A reword, a
  squash or a split of a commit below HEAD, or a rebase onto a moved
  base, stays where the review already says it: the commit's call, its
  finding, and the Git row, **IM11**. The CR recommends it. That a branch
  is behind its base is no finding; whether it needs a rebase to merge is
  said on the Git row.
- **Blocker** - under Before it merges only: what the row closes, as "Hard
  and soft merge blockers" in `code-review.md` gives it. Optional has no
  Blocker column, since its rows hold nothing.

**The Fix Profile**, on the Details line, is the Evidence that the fix
would work, and its Size and Difficulty; for a run, Size says how long it
takes, not how hard it is.

## What it holds

**To do holds exactly what a session handed the CR to fix does:**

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
