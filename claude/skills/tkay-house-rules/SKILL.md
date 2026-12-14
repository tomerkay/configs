---
name: tkay-house-rules
description: My house rules for a session - which branch work goes on, worktrees, backups, where a fix lands and how a rewrite below HEAD runs, pushes and MRs left to me, two Claude Code features kept off, one scratch directory per session with its cleanup, markdown as the format of a doc file I ask for, links in a chat post written with text and never bare, and the skills my instructions name loaded again whole, when next needed, after a context summary. Import this file from an instructions file so every session loads its references; invoke it only to find which file holds one of these rules before editing one.
---

# House rules

Every rule here is a way of working another engineer could reasonably
choose the other way, one every other skill does its whole job without.
It names nobody and no machine: what is mine alone - a name, a path, a
repo, an account - lives outside this skill.

Each line below names a topic and `@`-imports the reference that holds
it, so a session that imports this file loads every reference with it.

- **Which branch work lands on, worktrees, backups, where a fix lands,
  rewriting history below HEAD, force-pushing my own branches**:
  @references/branches.md
- **Pushes and MRs**: @references/push-and-mr.md
- **`SendFeedback` and auto memory**: @references/off-switches.md
- **The handoff directory and its cleanup**: @references/handoff.md
- **The format of a doc file I ask for**: @references/doc-files.md
- **Links in a chat post**: @references/chat-links.md
- **The skills my instructions name, loaded again whole when next needed
  after a context summary**:
  @references/compaction.md

## Hooks

Loaded with this folder as a plugin, the hooks under `hooks/` hold the
rules a command can break whoever allowed it. Each one's docstring says
exactly what it stops, and `--selftest` runs its cases.

- **`words.py` asks** before a call that needs my words for that one call,
  in every state of the session.
- **`guards.py` denies** a push, a commit on a default branch, an `rm`
  chained with other work and a write under `/tmp` I did not name, and
  asks before a new worktree.
- **`scratch_paths.py` records** the `/tmp` paths my own messages name,
  which `guards.py` lets a write land in.
- **Three `echo` lines in `hooks.json` carry `compaction.md` across a
  context summary**: the first on `PreCompact` asks the summary to name
  those skills and restate none of their rules, the second asks it to
  quote word for word each decision, constraint and pending request of
  mine and summarize the rest, and the one on `SessionStart` after a
  summary says each skill counts as not loaded until it is loaded again
  before its next use.

**The config is `~/.config/tkay-house-rules.json`**: `hooks` switches
`words.py`, `guards.py` or `scratch_paths.py` off by its name,
`repos_on_default_branch` lists the repos committed
on their default branch by design, `alert_channels` the chat channels
whose alert threads take an investigation's summary unasked, and
`workplace_extension` a file of rows a workplace adds. With no file every
hook runs on its generic rows; a file that does not load makes `words.py`
and `guards.py` deny every call they guard until it is fixed.

**`python3 hooks/<hook>.py --decide [--open] <command>`** prints what one
deciding hook would answer for a Bash command, without running it.

## Shared references

The references below are shared with other skills of mine and kept in this
skill's own `references/` so it works installed alone. Read one when a
rule above names it:

| Read | For |
|---|---|
| `references/commit-boundaries.md` | which commit a change belongs in |
| `references/commits.md` | how a branch is named, and when a commit goes in unsigned |
| `references/scratch-files.md` | where the files a session writes go, and how they are named |
| `references/scratch-in-a-repo.md` | a file of the session's own that a tool reads from a repo |
| `references/deliverables.md` | how a reply names a file or a link it made for me to open |
