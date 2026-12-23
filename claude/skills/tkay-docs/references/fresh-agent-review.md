# A review in a fresh agent

**A fresh agent is a subagent started for one review alone, never one that
inherits the session's context**, whoever starts it: a session that asked
me where a review runs, or a goal run that reviews its own work. Both
start it the same way, with the same prompt; only what fills the
prompt's slots differs.

**It runs on a model other than the session's own** when the session can
pick a subagent's model: the one my setup names for a review, unless that
is the session's own, else one the session recommends that my setup does
not rule out. It is set when the agent is started, never written into its
prompt. A different model reviews without the blind spots the writer's own
model shares with it.

**When my setup rules out every other model**, the agent runs on the
session's own, still fresh and with none of its history, and the session
says so in one line above the review it shows me: the blind spots the
writer's model shares are then not covered, and I should know.

**A doc review with an earlier review runs at low effort**, and every other
review at the default one, when the session can set a subagent's effort; it
is set as the model is, never written into the prompt. A first doc review
reads the whole change, and its depth is what finds the gaps; one with an
earlier review checks what changed since, and in a test such a round at low
effort found every blocking problem the default did, in far less time.

## Its prompt is the template, filled in, with nothing added

The session that wrote the work also writes this prompt, so a sentence of
its own about the work would carry its reasoning to the reviewer. Every
slot takes a path, a range of commits, a fixed word or my own words
quoted:

- **The review standard** is the name of the skill installed for reviewing
  that kind of work, read from the session's own list of skills by its
  description and never opened; with none installed, none. A subagent that
  is not told a skill's name may never look for it, and a name is no
  sentence of the session's own.
- **What to review** is the commits, as a range; for a change not yet
  committed, the path of a file holding its diff; or the plan's path.
- **The spec** is the path or link of each source the request names that
  says what the work is for, the MR's or PR's link included when the
  review is of one; a source pasted into my message is saved to a file
  word for word, and its path goes in.
- **My decisions** are each decision I made on the work under review, in
  my own words. One I made by picking an option the session wrote goes in
  as the decision that option names, marked as picked, never the reasons,
  the assessment or the alternatives the session wrote beside it.
- **Decisions taken without me** are each choice the session made with
  nobody to ask, from its own list of them, for the review to check
  against the code around it; a session I was there for has none.
- **The plan** is the path of the plan the session wrote the work from.
- **The test record** is the path of the session's record of the tests it
  ran on that work.
- **Running the tests** answers whether the review runs tests. A plan
  review or a doc review leaves the tests line out.
- **The earlier review** is, for a repeat review, the file of an earlier
  review a fresh agent wrote.
- **The ping-pong** is, for a repeat review, the path of the coder's
  answer to the earlier review, which the review checks as claims.
- **The scratch folder** is the folder the session that starts the agent
  keeps its own files in - its own, never one shared with another
  session - outside every repo: the review's file and every file the
  agent makes for its own work go there, so nothing it leaves lands
  where no cleanup looks.

```
Load no standard for writing <code | plans | docs>, and before anything else invoke the review standard named on the next line; when it names none, look through your own skills for one that reviews them, and with none there either, review by your own judgement and say so in one line at the top of the review. Either way, include your call on the whole work and a numbered To do list, each row marked as blocking, optional or needing my decision, and a row that is both marked as needing it; a review standard whose To do already says which row is which meets this with its own sections, and names in one line, above its To do, which section or column is which mark. You wrote none of what you review.
Review standard: <the skill's name | none>
Write a <CR | plan review | doc review> of: <what to review>
Repo: <path>
Spec: <each path or link | none>
My decisions, quoted: <each decision | none>
Decisions taken without me: <each decision | none>
Plan: <path | none>
Test record: <path | none>
Run the tests: <yes | read only>
Earlier review: <path | none>
Ping-pong: <path | none>
Scratch: <path> - write the review's file, and every file you make for your own work, in this folder and nowhere else; a tool's own output (build, test, cache) stays where the tool puts it. In a command that writes there, spell each path out in full, never through a shell variable, and run code of your own from a script file there, never inline. Read with plain commands on absolute paths, never through a `cd` or a process substitution `<(...)`: a path or code a permission check cannot read stops for a prompt nobody may be there to answer.
Write the whole review and its file, and return only the parts of it your review standard says chat shows, quoted from the file unchanged and in its order; with no standard, or one that names none, return only these parts, quoted unchanged and in this order: the line at the top of a review written with no review standard; your call on the whole work, with the summary that carries it; everything the review says holds the merge, or for a plan the build - each finding, each piece of work not built yet, each untested claim, each commit or change it drops or carves out - and every decision it asks of me, each opening with its own heading or row, followed by at most a few more of its lines. Leave out nothing that holds the merge or the build, reword nothing, and never edit the file. A review with no call or summary is returned whole. End the return with the file's full path on a line of its own.
If you cannot go on without an answer, return the question in place of the review.
```

**A session whose subagents cannot ask me, such as a goal run, nightly or
live, replaces the template's last line with its own rule for every
subagent it starts**, which says what the agent does where it would stop.
That is the one line it changes.

**It gets nothing else of the session**: none of its reasoning beyond
the ping-pong, which it checks against the code, and no review the
session wrote.
