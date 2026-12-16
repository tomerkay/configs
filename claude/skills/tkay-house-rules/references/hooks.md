# The hooks of this skill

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
