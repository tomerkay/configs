# The review rounds of a staged change

This is step 2 of "A staged change, installed on one question" in the
`CLAUDE.md` beside this file, from my yes to the review on. Read it whole
before the first round.

**Review the staged diff with the `tkay-review` standard**: a doc
review when the diff touches only what that standard's doc review
covers, a full CR with every section it gives otherwise. The diff
stands in for the commit; a Full Assessment on its own is not a
review.

**Each review runs in a fresh agent**, never in the session that staged
the change, started as the `tkay-code` standard's
`fresh-agent-review.md` says. **Its prompt is that file's template,
filled in, with nothing added** but one line per staged commit: its
name S1, S2, the paths of its own diff - made after the last edit -
its message and its copies, and that the review names each commit by
that name in place of a SHA, and numbers its rows C1, C2 as any
review does.
The template's slots take:
- **the review standard**: `tkay-review`;
- **the review to write, by its name** - "a doc review" or "a CR",
  picked by the line above - since the standard writes a doc review
  only when asked for one by that name;
- **what to review**: the base and staged copies and the whole diff;
- **the spec** and **my decisions**: every decision I made on the
  change, quoted on the decisions line as the template says, and on
  the spec line the path of a file holding those same quotes and
  nothing else, which the review states as goals itself;
- **decisions taken without me**: none, since I was there for each
  one;
- **the plan**: none, unless the change follows one;
- **the record of every test run on the staged copies** - a hook's
  selftest and the cases the change is about - kept as the
  `tkay-code` standard's `test-record.md` says, each entry naming the
  staged copies it read by the hash of their content;
- **running the tests**, in a CR: yes;
- **the earlier review**: from the second round on, the previous
  round's review file;
- **the ping-pong**: none, since each round's fix commits carry their
  own messages;
- **the scratch folder**: this session's own subfolder of the handoff
  directory.

It gets nothing else of the session: none of its reasoning, no summary
of the change, and no hint of where to look. The review standard's
exemption for this repo spares the session its question; it never
keeps the review in the session.

**Then fix and review again, up to three rounds, but only while the
review holds a MUST HAVE still open, or a super easy fix as below**: a
MUST HAVE is a 🔴 or 🟠 finding on a staged commit, or a goal or
promise the review calls ⏳ Not reached, ❌ Missed or ❌ Breaks
callers - never a bycatch row, and not one a later staged commit
already fixed: a fixed finding is not open, whatever its colour.
A MUST HAVE, a bycatch fix or a bycatch run the review leaves as 🙋 Your
call is put to me as a ❓ of its own, and the round waits: it stages the
option I pick, never one it picks itself. Such a round fixes every MUST
HAVE still open, every bycatch row whose call is 🔧 Add fix, the check
of every bycatch row whose call is 🧪 Run it, and every NICE TO HAVE
finding and ⏸ Leave for now bycatch row in a file this procedure covers
whose fix is rated super easy, or small and easy, with Evidence at least
CONFIDENT - on the commit's Fix 🟡⚪ line or the row's own Fix Profile -
then reviews the fixed copy in the same shape, since a fix lands in code
the rest of the change depends on and can bring a problem of its own.

**After a review with no MUST HAVE open, only its super easy fixes are
made**: of the fixes the sentence above lists - a bycatch row whose call
is 🔧 Add fix, and a NICE TO HAVE finding or ⏸ Leave for now row in a
file this procedure covers - each whose Fix Profile on that review's To
do reads super easy, with Evidence at least CONFIDENT, is staged and
reviewed in one more round, while the three rounds allow it, so a
drawback that cheap to remove is fixed rather than listed under the
install question. **Its cheap checks are run too**: the check of each
bycatch row whose call is 🧪 Run it and whose `Test 🧪` Profile reads
super easy, when it needs nothing only I have, and the install
question lists what each one showed; a check changes no staged copy,
so it needs no round of its own. What else it found stays as it is,
and the install question lists it.

**A run a review leaves untested is made before the install question**:
each 🧪 UNTESTED finding of the last review whose run needs nothing only I
have is run, and the install question says what it showed; one that
needs me is listed there as not made, with its command, so no change
installs with a run nobody made and nobody named.

**Each round's fixes are staged as new commits on top of the ones it
reviewed, one for each commit they fix, never folded into them**, so
every commit a round has judged keeps its diff and every fix commit
folds into exactly one commit on the install. Each staged commit is
named S1, S2 in order, and keeps a copy of the staged file as it stands
after it and its own diff against the copy of the commit before it: the
name stands in for the SHA the review standard names a commit by, and a
commit whose own diff and the copy before it are byte for byte the ones
the previous review saw is unchanged. The next round starts from the
previous round's review as the review standard's repeat CR does: an
unchanged commit keeps its findings and has its call decided again, so
one whose MUST HAVE a later commit fixes reads 👌 Fixed later, and the
round reads the new commits and judges the result at the top.

**The staged commits shape the review, not the install**: on the install
each fix commit is folded into the commit it fixes, so the change
installs as the commits it was proposed as. The final staged copy
installs in one `cp`, and each of those commits is built by applying,
onto the copy of the commit before it, its own diff and the diffs of
the fixes folded into it, in the order they were staged - never cut
from the final copy hunk by hunk, which cannot split a hunk whose lines
two commits share. The last commit's copy is then the final staged
copy, byte for byte, which `cmp` checks before the first commit. A
bycatch fix is staged as a commit of its own, installed on the same yes.
The standard's question before code after a CR is not asked here: a
session in this repo or in `~/repos/configs` is one it exempts. **The
rounds end at the first review with no MUST HAVE open and no super easy
fix, or with the review after the third round**, which is the final one.
When the final review's To do still holds a MUST HAVE, fix nothing more
and do not ask the install question: explain the problem, propose a
different fix as a ❓ of its own, and stop. The fix I pick is staged and
reviewed in this same shape before the install question comes. Anything
else the final review finds stays as it is.
