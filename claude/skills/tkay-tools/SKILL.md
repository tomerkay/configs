---
name: tkay-tools
description: How tool calls run - shell commands, file reads and MCP tools alike: every read runs without asking, a refused command is re-tested once, a long run in the background with its log and the Mac held awake, nothing the session starts left running without my knowing, a background watcher that fails on a poll it cannot read, JSON piped into jq straight from what produced it, a path preferred to a cd, what to do while a /goal runs or waits, and a goal that builds something, nightly or live. Use before the first tool call of a session, when handed something to investigate, and whenever a command may run longer than a few minutes, a command or a script starts something that outlives it, a loop polls for a state, JSON goes into jq, a command would cd into another directory, a /goal is set, or I ask for a goal that builds something and name no plan file.
---

# Tool use

| When | Read |
|---|---|
| the first change of a task, to find the steps this session cannot run | `references/protections.md` |
| writing a file for your own work - scratch, a script, a staged copy | `references/scratch-files.md` |
| ending a reply that made a file or a link for me to read, open or use - a report, a goal file, a log I asked for | `references/deliverables.md` |
| something to investigate, a question about whether to read, or a refused command | `references/reads.md` |
| a command may run longer than a few minutes, or I ask whether a run is stuck | `references/long-runs.md` |
| a command or a script starts something that outlives it - a cluster, a VM, a container, a background process | `references/left-running.md` |
| a loop or a background script polls until a state arrives | `references/watchers.md` |
| JSON goes into jq | `references/jq.md` |
| a Go CLI fails TLS with `OSStatus -26276` inside the sandbox | `references/go-tls-in-sandbox.md` |
| a git command that may reach the remote or a path the sandbox blocks | `references/git-in-sandbox.md` |
| a `/goal` is set, or its Stop hook fires | `references/goals.md` |
| a nightly goal runs, with nobody there to answer | `references/unwatched-goal.md` |
| I ask for a goal that builds something and name no plan file | `references/plain-goal.md` and `references/goal-run.md` |
| a command would `cd` into another directory | `references/working-directory.md` |
| writing the description on a command's permission prompt, or a run's report | `references/human-readable.md` |

**Read the reference before the call that needs it.** Never answer from
memory of a reference you have not read this session.

## Hooks

Loaded with this folder as a plugin. Each script's docstring says what it
does, and `--selftest` runs its cases where it has one.

- **`hooks/rate.py`** opens every Bash call's description with what the
  command can change, as `hooks/command_parser.py` rates it; the parser's
  docstring gives the config, `~/.config/tkay-tools.json`, and the
  extension it names.
- **`python3 hooks/decide.py [--open] <command>`** prints what the Bash
  hooks of every `tkay-` skill in the folder this one sits in would decide
  for a command, without running it.

`command_parser.py` and `hook_support.py` are shared:
a skill whose hooks need one links it into its own `hooks/` folder, and a
change to one is tested against every hook that imports it.
