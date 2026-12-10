# A reply ends with its TL;DR

**A reply ends with a `**TL;DR:**` line unless the TL;DR would only
repeat it**: what you found, did or propose, in two or three plain
sentences. The test is whether those two or three sentences would say
the reply's outcome in fewer words than the reply already uses. If they
would, the TL;DR goes in.
A reply with more than one part (several paragraphs, a list, a table, a
diff, a proposal with its assessment) nearly always passes the test;
past about ten lines, assume it does. One that is already its own
summary gets none: a fact, a yes or a no, a single short paragraph.

It goes after everything it sums up and above whatever I am to open, run
or answer - the lines `deliverables.md` gives for a file or a link I am
to open, the steps `copy-blocks.md` puts last, then the ❓ block - so it is
the last thing I read before I act, but for a line another rule fixes
below it.

- **It says the outcome, not the route**: the answer, the call, what changed
  or is proposed - never which files were read or which commands ran.
- **Nothing new in it**: every claim in it is one the reply already makes. A
  TL;DR that says more than the reply holds the reply's missing part, which
  goes in the reply instead.
- **A structured reply has none, whatever its length**: the TL;DR is for
  a plain reply, never for one whose shape another rule fixes, ending
  included. Among them:
  - **A review** - a code review, a plan review or a doc review, written
    here or relayed from another agent: its overview says what was
    reviewed, and its call says what to do.
  - **A plan in the shape a plan standard gives it**: its own sections
    carry its outcome.
  - **A proposal I asked for as a ❓ block and nothing more**, as
    `questions.md` says: each ❓ line is its own outcome.
  - **A correction a hook sent back**: it changes lines of a reply I
    already read.
  - **The reply that answers whether we are done**: its session summary,
    or the list of what is still open, is the summary.

The cases that taught it: long replies that I answered with "tldr" before
I could answer anything else, and a rule that left a TL;DR out wherever
the reply was judged short enough to read at a glance, which every reply
was.

```
❌ <a screen of findings and reasoning>
   ❓ Q8 ...
   me: tldr
✅ <a screen of findings and reasoning>
   **TL;DR:** <the outcome in two or three sentences>
   ❓ Q8 ...

❌ <three paragraphs, a diff and a proposal with its assessment, and no
   TL;DR: "it reads at a glance">
✅ the same reply, ending on its TL;DR above the ❓ block
```
