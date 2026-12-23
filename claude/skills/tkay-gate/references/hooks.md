# The hooks of this skill

Loaded with this folder as a plugin, the hooks under `hooks/` enforce the gate.
Each one's docstring says exactly what it does, and `--selftest` runs its cases.

- **`gate.py` denies** a change to a git repo before `LFG!`, by an Edit, a Write,
  a NotebookEdit, EnterWorktree or a Bash command whose text shows it, and asks
  before a clone outside the repo roots in every state. A command that changes
  only state outside every repo - a cluster, a remote, a registry, processes -
  is not its to judge.
- **`lfg_state.py` records** whether my prompts opened, scoped or closed the
  gate, one file per session, and says at a session start that the gate is
  closed after a resume or a fork. After a compact it says closed, or open
  for one change only, and says nothing when the gate is open.
- **`repo_watch.py` reports** a change to the working repo that a Bash command
  made while the gate was closed.

**The config is `~/.config/tkay-gate.json`**: `hooks` switches `gate.py`,
`lfg_state.py` or `repo_watch.py` off by its name, `repo_roots` lists the
folders whose repos the gate guards,
`scratch_roots` the folders that count as scratch beside the harness's own,
and `workplace_extension` a file of rows a workplace adds to the command
parser. With no file the gate guards every git repo, counts only the harness's
own folders as scratch, and says so when a session starts; a file that does
not load makes `gate.py` deny every call it guards until it is fixed.

**`python3 hooks/gate.py --decide [--open] <command>`** prints what the gate
would answer for a Bash command, with the gate closed or open, without running
it.
