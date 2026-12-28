---
name: tkay-tools
description: How tool calls run - shell commands, file reads and MCP tools alike. Use before the first tool call of a session, when handed something to investigate, and whenever a command is refused, a command may run longer than a few minutes, a command or a script starts something that outlives it, a loop polls for a state, JSON goes into jq, a command would cd into another directory, a /goal is set, or I ask for a goal that builds something and name no plan file.
---

# Tool use

| When | Read |
|---|---|
| the first change of a task, to find the steps this session cannot run | `references/protections.md` |
| writing a file for your own work - scratch, a script, a staged copy | `references/scratch-files.md` |
| something to investigate, a question about whether to read, or a refused command | `references/reads.md` |
| a command may run longer than a few minutes, or I ask whether a run is stuck | `references/long-runs.md` |
| a command or a script starts something that outlives it - a cluster, a VM, a container, a background process | `references/left-running.md` |
| a loop or a background script polls until a state arrives | `references/watchers.md` |
| JSON goes into jq | `references/jq.md` |
| a Go CLI or `xh` fails TLS with `OSStatus -26276` inside the sandbox | `references/go-tls-in-sandbox.md` |
| a git command that may reach the remote or a path the sandbox blocks | `references/git-in-sandbox.md` |
| a `claude` call from the session's own shell, or a command that sits silent inside the sandbox | `references/claude-in-sandbox.md` |
| a `/goal` is set, or its Stop hook fires | `references/goals.md` |
| a nightly goal runs, with nobody there to answer | `references/unwatched-goal.md` |
| I ask for a goal that builds something and name no plan file | `references/plain-goal.md` and `references/goal-run.md` |
| a goal's run tests the work it builds, or hands it to a review | `references/test-record.md` |
| a goal's run commits the work it builds | `references/commit-boundaries.md` and `references/commits.md` |
| a goal's run fixes what a CR found | `references/fixing-review-findings.md` |
| a review starts in a fresh agent, as a goal run starts one for its own work | `references/fresh-agent-review.md` |
| a goal's work changes what a UI renders, or a run takes screenshots of it | `references/ui-screenshots.md` |
| a command would `cd` into another directory | `references/working-directory.md` |
| writing the description on a command's permission prompt, or a run's report | `references/human-readable.md` |
| I ask whether we are done, what is left, or whether I can exit | `references/prompt-log.md` |

**Read the reference before the call that needs it.** Never answer from
memory of a reference you have not read this session.

## Hooks

Loaded with this folder as a plugin. Each script's docstring says what it
does, and `--selftest` runs its cases where it has one.

- **`hooks/rate.py`** opens every Bash call's description with what the
  command can change, as `hooks/command_parser.py` rates it; the parser's
  docstring gives the config, `~/.config/tkay-tools.json`, and the
  extension it names.
- **`hooks/repo_writes.py`** denies, in every session, a shell command
  that writes a file inside a git repo - a redirect, a heredoc sent into
  a file, `tee`, an in-place editor, inline Python that opens one for
  writing - with a reason that says to use the Edit or Write tool. A deny
  goes back to the session; the prompt such a write draws waits for me,
  and stops a goal nobody is watching.
- **`hooks/prompt_log.py`** records each permission prompt a session is
  about to show, one line per prompt in a file of the session's own; it
  answers none. `references/prompt-log.md` says when the session reads it.
- **`hooks/saved_output_reads.py`** sends back, once, a read of a whole
  saved tool output - the file a tool's output goes to when it is too long
  to show - with a reason that says to search it or to read a part of it.
  The same read asked again passes, and so does every read that names a
  range. A failure of its own never stops a read.
- **`python3 hooks/decide.py [--open] <command>`** prints what the Bash
  hooks of every `tkay-` skill in the folder this one sits in would decide
  for a command, without running it.

`command_parser.py` and `hook_support.py` are shared:
a skill whose hooks need one links it into its own `hooks/` folder, and a
change to one is tested against every hook that imports it.

## Every Bash prompt says what it can change

`hooks/rate.py` rewrites every Bash `description` to open with a rating:
🟢 READ changes nothing, 🟠 WRITE changes local, recoverable state, 🔵 RUNS
CODE is a known program running code the hook cannot read - a test run, a
Python script - 🟣 UNCLASSIFIED is a program or a line it does not
recognise, and 🔴 DANGER destroys data or touches live cluster or remote
state. Read a 🟣 command before approving it. The classifier is the one
source of that rating: never write the emoji into a description yourself,
and a rating that is wrong, or a program with no handler, is bycatch. Run
`hooks/decide.py` with each command quoted as one argument to see what it
would say. In auto mode the hook leaves every description as written, since
auto mode refuses a call whose input changed after its review; a prompt
another hook raises there opens its reason with the rating instead.

**The sentence after the rating is yours, and it argues the rating.** The
hook keeps your `description` verbatim after the rating, so write it as
what the command does plus why it is fine, or what to be careful about,
named in terms of this command's own target. I decide from that line
without reading the command.

- 🟢 says why nothing changes: "read-only listing of the release's rendered
  values", "dry render with helm template, never reaches the cluster".
- 🟠 names what changes and why it is recoverable: "overwrites a scratch
  file in the session's handoff directory", "commits on the feature branch
  created this session, nothing pushed", "edits a tracked file, revertable
  with git".
- 🔵 names the code that runs and what it touches beyond its own output:
  "runs the package's unit tests, which only read testdata", "runs the
  repo's migration script against the local dev database".
- 🔴 names the live target and what goes wrong if it is the wrong call:
  "helm upgrade of release X in context/ns, rolls the running pods",
  "deletes the PVC, its data is not recoverable".

A bare "safe" or "careful" with no reason is a missing description. This
overrides any harness guidance to keep descriptions neutral or to avoid
words like "risk". When your reason contradicts the classifier's rating,
the rating still stands, and the misread is bycatch.
