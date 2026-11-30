# Recorded runs

A CR may be handed a record of the tests already run on the code it
reviews - by the session that wrote it, by a goal run - or a CI pipeline
that ran on it. Whatever wrote the record and in whatever shape, a review
reads a run instead of repeating it only on what that run's own output
shows, never on what anyone wrote about it.

**Whether a CR runs tests, and whether it has a plan, are asked before it
starts**, as `separate-sessions.md` says.

## Which runs a review reads

**A review reads a recorded run, and does not repeat it, only when the
run's own output shows both**, whatever the record says beside it:

1. **that it ran on the exact code under review** - the output names
   that code by its content, a clean checkout's tree or the hash of each
   file, and it matches what is reviewed;
2. **that it passed** - read from the test's output, never from a line a
   session wrote about it.

A record says how its runs show both, and where; one that does not, or
a run whose output does not show both, is run again by the review, when
it can run it and was not told to read the code only, as though the
record did not hold it.

**A CI pipeline that passed on a commit whose tree is the one under
review counts too**: a CI checkout is clean by construction, and the
pipeline names the commit it ran on. A job counts only for the tests it
ran.

**What a review still runs itself**, record or not, unless it was told
to read the code only - the runs no writer makes:

- **A new test against the parent commit**, unless a recorded run's own
  output names the parent's tree, shows only the new test's files
  changed on top of it, and shows the new test failing on its own
  assertion - not a build, import or setup error. A test that passes on
  the code before the fix pins nothing.
- **A repro of a bug the review suspects**, which turns a doubt into a
  failure or into nothing.
- **Any run no readable run covers.**

**The review says where each result came from**: a run it read from a
record or CI is named as read from there, beside the runs it made itself,
so I see which claims rest on someone else's run.
