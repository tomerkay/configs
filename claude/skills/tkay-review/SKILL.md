---
name: tkay-review
description: The code review (CR) standard, and the plan review and the doc review built on it. Use only when asked for a code review, a CR, a review of a branch, a PR, an MR or commits, a CR asked for on an MR or PR link, a plan review of a plan, in any shape - also called a design review, a DR or a plan CR - or a doc review of a change to docs alone, markdown or plain text - never while writing code. In a session that wrote what it would review, or loaded a standard for writing it, it asks before it is opened whether to review here, in a fresh agent or in a fresh session, and once it has reviewed, it asks before that kind of work is written there.
hooks:
  Stop:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/cr-shape.py"'
---

# Code review

**Read `references/code-review.md` before writing a single finding.** It is
the standard for how a review is written: what blocks the merge, the CR's
sections from the overview to the To do list, and the shape of a commit's
review. Three files beside it complete it.
**`references/code-review-grading.md` is read before the code, in every
review**: it says what a finding is, how bad each one is and what to
inspect. **`references/code-review-todo.md` is read in every review too**:
it says what To do holds, and how each row is written so that I can read
it on its own. **`references/code-review-cases.md` is read when one of its cases
comes up**: a CR over several repos, what a CR on an MR link may and may
not do, a repeat CR, and a CR after an earlier one's
fixes.

**A plan review reads `references/plan-review.md` as well**, before its first
finding: it says what changes when the thing judged is a plan, not a branch.
A design review, a DR and a plan CR are the same review by other names.

**A doc review reads `references/doc-review.md` as well**, before its first
finding: it is the CR with the sections that judge running code cut out,
and it says when a change gets one.

## Shared references

The references below are shared with other skills of mine and kept in this
skill's own `references/` so it works installed alone:

| Read | For |
|---|---|
| `references/code-review-grading.md` | every review, before the code is read: how a finding is graded, the rules that keep the grades honest, the checks of the docs in a change, and what to inspect |
| `references/code-review-todo.md` | every review: what the To do section holds, its two tables, and the plain-words entry each row gets |
| `references/code-review-cases.md` | only a CR over several repos, a CR asked for on a link, a repeat CR or a CR after an earlier one's fixes: what each case changes |
| `references/separate-sessions.md` | when a review stops for a question because this session wrote the work or loaded a standard for writing it, when work stops because it wrote a review or loaded a standard for reviewing it, the questions asked before a CR starts, and the fresh-agent review offered once the work is finished |
| `references/clean-code.md` | every review but a doc review: what clean code is - every code finding is a departure from it |
| `references/tests.md` | every review but a doc review: what a good test checks - every finding on a test is a departure from it |
| `references/security.md` | every review but a doc review: the security questions every code change is asked |
| `references/recorded-runs.md` | every review but a doc review: which recorded runs a review reads instead of running again, and which it still runs itself |
| `references/assessment.md` | the frame every call and Profile in a CR is written in |
| `references/commit-boundaries.md` | how a branch is cut into commits, which a CR judges each commit's boundaries by |
| `references/commits.md` | when a commit message holds, which a CR judges each message by |
| `references/answers.md` | how an answer, a finding included, is held to the truth |
| `references/human-readable.md` | the plain words every line of a review is written in |
| `references/numbered-lists.md` | how every list and table in a CR is numbered |
| `references/severity.md` | the four colours a finding carries, the 🧪 UNTESTED mark, and the Fix and Test 🧪 Profiles |
| `references/bycatch.md` | the bycatch table, its calls, and which session rows it carries |
| `references/plan-shape.md` | a plan review only: the shape it holds a plan to |
| `references/docs.md` | where a fact goes and how a doc points, for the docs in any change |
| `references/content-hygiene.md` | the rules asked of every line a change adds to a doc |
| `references/questions.md` | when a reference above names it: how a proposal or a question that stops a reply is written |
| `references/issue-tree.md` | when a reference above names it: the closing a session gives once nothing is open |
| `references/reading-list.md` | when a reference above names it: how a reply to a message about several things opens |
| `references/fresh-agent-review.md` | read by the session that hands a review to a fresh agent or a fresh session, before it does: how that agent is started, and the prompt it gets |
| `references/deliverables.md` | how a reply names the review's file, and why the file holds no path of its own |

Read every one before the first finding, but for a row that names the
reviews it is for, which is read only before those, a row read when a
reference names it, which is read then, and a row that names the moment it
is for, which is read by the session at that moment and never by the
review. **Never answer from memory of a
reference you have not read this session.**

Two hooks check the shape of every call, Profile and table a review carries.
**The file hook**, in `hooks/hooks.json`, runs when this folder is loaded
as a plugin: it checks a review's file as the Write or the Edit tool
leaves it, and sends back every one that breaks the shape. It is a
plugin hook, not a frontmatter one, because a skill's frontmatter
hooks, when a subagent loads the skill, run in the session that started
the subagent and never
in the subagent - where a fresh agent writes its review - until Claude
Code scopes them to the subagent. A headless run with `--debug` in which
a subagent loads this skill shows whether it still does: its log reads
"Added session hook ... in session" with the parent session's id.
**The reply hook**, in this skill's
frontmatter, checks each reply of the session its hooks land in once the
skill is loaded - the session that started the subagent, when a fresh
agent loaded it - and sends a reply back once when it breaks one.
**A file sent back is fixed in place**: only the lines or
rows that broke the shape change. **A reply sent back is corrected, never
repeated**: the next reply is one line saying what was wrong and only the
lines or rows that change, each under the heading or the row number it
belongs to, and the review's file gets the same fix.

## The work and its review stay in separate sessions

**Read `references/separate-sessions.md` before the first finding of any
review, and before any code, plan or doc is written in a session that has
written a review or loaded a standard for reviewing it.** It holds the
questions each crossing stops for and the one exemption, judged by what
the session did, whatever skills wrote the work.

## A CR writes out fixes and never makes them

**A CR changes no file, and never offers to.** Every fix is written out
under its finding and left for me - no "want me to fix it?", no fix as a
next step. A fix I ask for anyway is code after a CR, and
`references/separate-sessions.md` asks its question first. A plan review
edits no plan, and a doc review no doc, on the same terms.

## Every review is human readable

**Every line of a review is clear on one read to someone who has not
opened the work it judges**, as `references/human-readable.md` says: a CR,
a plan review or a doc review, written here or by a fresh agent, in its
file and in chat. A finding's title and a table's cells are held to it
hardest: I read them first, and shorthand creeps in there.

- **A title says what goes wrong, and for whom, in everyday words.** The
  function, the file and the key go on the finding's Where line.
- **A name the code or the review made up is explained where it first
  appears**, or replaced by what the thing does.
- **Before the file is written, every title and every cell is read again
  as that reader.** One that needs the code open to be followed is
  rewritten, never left for the detail below it to explain.

```
❌ one GPU count per place leaves the smaller nodes out of the supply,
   while the planned acquire still takes one into a cell as a whole node
✅ a smaller machine is never counted as free, yet the planner can still
   hand one out as if it were full size
```

## Every CR is also a file

**Every CR is written whole, in one write, to a new markdown file**, in a
scratch directory that outlives the session, never in the repo under
review. The file is `cr-<n>.md`, the next free number in that directory,
so no CR overwrites another: the review after a round of fixes is a new
CR and a new file. A CR over several repos is one file too. The file ends with the ending
`references/code-review.md` gives. A file never holds its own path, as
`references/deliverables.md` says; the reply names it, as the list below
says.

**Chat shows only the review's summary, quoted from the file unchanged**,
whoever wrote the review: these parts are what a review in a fresh agent
returns, and what a review written here shows, so it reads the same in
chat either way:

- **1.** The ⚠️ line a review written here anyway opens with, as
  `references/separate-sessions.md` gives it.
- **2.** The `# Summary` section: its table, its call
  and its 🏓 line when it has one, or in a CR over several repos every
  part's, and the overall call.
- **3.** The review file, named as `references/deliverables.md` says.

**Nothing else of the review comes with them**: no To do row, no finding,
no decision it asks of me, no `# Was it fixed` table and no note of the
session's own. The summary's call names the To do rows that hold the
merge, and the file holds them. Any other part is printed from the file,
unchanged, when I ask for it.

A plan review is a file the same way, named `plan-review-<n>.md`, and a
doc review is `doc-review-<n>.md`. Neither holds its own path, as
`references/deliverables.md` says, and the reply names each as item 3
says.

## The repo's conventions win

**Where the repo documents a convention - how commits are cut, MR
description sections, test style, comment style - judge by the
repo, not by these references.** The references fill only what the repo
leaves unsaid. When the two disagree, follow the repo and say in one line
which rule of mine it overrode.
