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

One line per run: when · how long it took · the command · the code it ran on · passed or failed · the log's path.
The code is named by its content: the tree of a clean git checkout, or the sha256 of each file read.
Each log opens with a line `--- started <UTC time>`, then that same name - for a checkout, the tree, then whatever `git status --porcelain` printed, which is nothing when it was clean - then a line `--- test output`, then everything the test printed, then a line `--- exit <status>`, 0 when it passed, then a line `--- ended <UTC time>`.
A log with any line between the tree and `--- test output` ran on uncommitted changes and is never read as a pass.
Read a run instead of repeating it only when its log names the code under review and shows it passed; run any other again.
A failing run of a new test on the parent commit shows the test pins its bug only when its log names the parent's tree, lists only the new test's files as changed, and shows the new test failing on its own assertion - a build, import or setup error shows nothing.
```

## An entry

**One line per run, added when the run ends, never edited afterwards:**

```
<when> · <how long> · <the command, in full> · <the code it ran on> · <passed | failed> · <the log's full path>
```

- **How long is the time between the log's `--- started` and `--- ended`
  lines**, in minutes and seconds alone - `2m 05s`, `0m 41s` for a short
  run, `75m 00s` for one over an hour - read off the log once the run
  ends.
  `date` prints both into the log, so the run needs no timer of its own.

- **The code it ran on is named by what its content is, never by a
  commit**, so a reworded commit keeps its runs:
  - **In a git checkout**, the tree of the commit checked out
    (`git rev-parse 'HEAD^{tree}'`), followed by `clean` when `git status
    --porcelain --untracked-files=all` printed nothing as the run started,
    or `dirty` when it printed anything. A dirty run is recorded and is
    never trusted as a pass: what it ran on is in no commit.
  - **For files outside git** - staged copies - the path and the
    `shasum -a 256` hash of every staged copy the run reads.
- **The log opens with its start time and that same name**, printed by
  the command that runs the test, then a line that marks where the test's
  own output starts, so the log on its own shows what the run tested and
  when; it ends with the exit status and the end time. The tree argument
  is quoted: zsh's extended globbing reads an unquoted `^` as a pattern.

  ```
  { date -u '+--- started %Y-%m-%dT%H:%M:%SZ'; git -C <checkout> rev-parse 'HEAD^{tree}'; git -C <checkout> status --porcelain --untracked-files=all; echo '--- test output'; <the test command>; echo "--- exit $?"; date -u '+--- ended %Y-%m-%dT%H:%M:%SZ'; } > <log> 2>&1
  ```

  ```
  { date -u '+--- started %Y-%m-%dT%H:%M:%SZ'; shasum -a 256 <each staged copy>; echo '--- test output'; <the test command>; echo "--- exit $?"; date -u '+--- ended %Y-%m-%dT%H:%M:%SZ'; } > <log> 2>&1
  ```

- **A failed run is recorded too**: the record says what was tried, not
  only what passed.

## The test report

**When the code is finished - committed, with its tests run - the
session writes a test report for me beside the record**:
`<plan>.test-report.md` next to the plan's record, or in the session's
scratch directory with the record when there is no plan. The record is
for a review, one line per run; the report is for me, in plain words:

- **Each suite that passed on the committed code**, and how long it took.
- **Each new or changed test shown to fail on the code before the
  change**, and the bug it pins.
- **Each existing test changed on purpose**, and why.
- **Each suite that failed or did not run**, and why.

**Each line names its run by the record's `when`**, so I can find the
log, and copies no output from the log. The reply that reports the code as
finished names the report's path. A goal run writes none: its report's
Suites give each suite's result and time.
