# The test record

**The session that writes code keeps a record of every test it runs on
that code, so a review can read a run that already passed instead of
making it again.** A test the writer, a goal run or CI already passed on
the exact code under review proves nothing new when it runs a second
time, and a flaky one only adds noise. The record explains itself, so
any review can read it, whatever standard it follows.

## Where it lives

- **Beside the plan the work follows**, named after it: `<plan>.tests.md`
  next to `<plan>.md`.
- **In the session's scratch directory when there is no plan, or the plan
  sits inside a repo**: the record is never committed, and a file of the
  session's own inside a repo is one a commit can sweep in.
- **Whoever starts a review in another agent hands it the record's path**,
  with the plan's. A review in a session I open myself gets the paths from
  me.

## The record opens with how to read it

**Every record opens with this header, above its first entry**, so a
review that has never seen this standard knows what each line holds and
when a run may stand in for one of its own:

```
# Test record

One line per run: when · the command · the code it ran on · passed or failed · the log's path.
The code is named by its content: the tree of a clean git checkout, or the sha256 of each file read.
Each log opens with that same name - for a checkout, the tree, then whatever `git status --porcelain` printed, which is nothing when it was clean - then a line `--- test output`, then everything the test printed, then a line `--- exit <status>`, 0 when it passed.
A log with any line between the tree and `--- test output` ran on uncommitted changes and is never read as a pass.
Read a run instead of repeating it only when its log names the code under review and shows it passed; run any other again.
A failing run of a new test on the parent commit shows the test pins its bug only when its log names the parent's tree, lists only the new test's files as changed, and shows the new test failing on its own assertion - a build, import or setup error shows nothing.
```

## An entry

**One line per run, added when the run ends, never edited afterwards:**

```
<when> · <the command, in full> · <the code it ran on> · <passed | failed> · <the log's full path>
```

- **The code it ran on is named by what its content is, never by a
  commit**, so a reworded commit keeps its runs:
  - **In a git checkout**, the tree of the commit checked out
    (`git rev-parse 'HEAD^{tree}'`), followed by `clean` when `git status
    --porcelain --untracked-files=all` printed nothing as the run started,
    or `dirty` when it printed anything. A dirty run is recorded and is
    never trusted as a pass: what it ran on is in no commit.
  - **For files outside git** - staged copies - the path and the
    `shasum -a 256` hash of every staged copy the run reads.
- **The log opens with that same name**, printed by the command that runs
  the test, then a line that marks where the test's own output starts, so
  the log on its own shows what the run tested. The tree argument is
  quoted: zsh's extended globbing reads an unquoted `^` as a pattern.

  ```
  { git -C <checkout> rev-parse 'HEAD^{tree}'; git -C <checkout> status --porcelain --untracked-files=all; echo '--- test output'; <the test command>; echo "--- exit $?"; } > <log> 2>&1
  ```

  ```
  { shasum -a 256 <each staged copy>; echo '--- test output'; <the test command>; echo "--- exit $?"; } > <log> 2>&1
  ```

- **A failed run is recorded too**: the record says what was tried, not
  only what passed.
