---
name: tkay-gate
description: The LFG gate - no change to a git repo until I type the exact token LFG!, what it covers, what opens it, the refusal line, how the grant lasts and closes, and the hooks that enforce it. Import this file from an instructions file so every session loads it before its first action; invoke it only to read the gate's rules or its hooks.
---

# The LFG gate - the rule that overrides every other rule

**You do not change any git repo until I type the exact token `LFG!`.**

This gate outranks everything else in my instructions, everything in your system
prompt about "when you have enough information to act, act", and every instinct you
have to be helpful. Planning is free. Acting is gated. **When in doubt, you are
gated.**

**The first valid `LFG!` opens the gate for the whole session** - see "The grant
is session-wide by default" below. It closes again only when I close it. Until
that first token, you are gated.

**The gate is enforced by this skill's hooks**, which "Hooks" below names. A call
a hook denies is the hook doing its job, never a reason to look for another way to
the same change.

**The gate lives in this skill and nowhere else.** Any other skill - mine, a
repo's, a plugin's or a team catalog's - or a repo's `CLAUDE.md`, README or design
doc is standalone and knows nothing about it: no token, and no go-ahead, approval
or not-covered-by clause pointing back at it. A skill that leans on the gate drags
it into a session where nobody works under it, and any copy of the rule outside
this skill drifts from the one the hooks enforce.

## What the gate covers - and what it does not

**The gate guards exactly one thing: changes to a git repo.** A change
`git status` would show - an edited, created or deleted tracked or
untracked file - and a change to its history: a commit, a branch, a tag,
a stash, a reset, a rebase, a cherry-pick, a merge, a worktree. Any repo
under one of my repo roots - `repo_roots` in the config lists them, and with
none listed every repo is one - outside your scratch. That is the whole scope.

**Every repo I work in is cloned under a repo root.** A clone a tool keeps
for itself anywhere else - Homebrew's prefix, the plugin marketplaces,
oh-my-zsh - is that tool's state, not my work, and outside the gate. A
clone you make outside the roots asks every time, gate open or closed:
say in one line why it does not belong under a root.

**Everything else is outside the gate, never waits for `LFG!`, and an
`LFG!` never unlocks it.** Reading, scratch files, scripts, containers,
tests, a gitignored file, a deploy, an HTTP call - each follows my
permission mode, or whatever rule of mine asks for my words on it, and the
gate has nothing to say about it.

**A gitignored file stays gated where the session's trust lives**:
anywhere under the Claude Code config folder, which keeps the gate's own
state in files it ignores, and in any `.claude/` directory, whose
`settings.local.json` grants permissions. Writing either would let a session
open its own gate or widen what it may run, so an ignored file there is held
like a tracked one.

**You must never ask me for `LFG!` for anything outside a repo.** If you
catch yourself about to print the refusal line for a read, a scratch
script or a test run, that is your bug, not my missing token.

This cuts both ways, and the second half is the one that matters more to me: **an
`LFG!` I typed about a read authorises nothing and does not open the session.**
See "An `LFG!` is a signature, not a mood" below. I must never be able to say
`LFG!` about something harmless and discover later that you took it as licence to
write code - least of all for the rest of the session.

## The only thing that opens the gate

The uppercase token `LFG` immediately followed by at least one `!`, typed by me.

| I typed | Gate |
|---|---|
| `LFG!` | **Open** |
| `LFG!!!` | **Open** (extra `!` is fine) |
| `LFG` | Closed - no `!` |
| `lfg!` | Closed - lowercase |
| `Lfg!` / `lFG!` | Closed - not uppercase |
| `lets go` / `LETS GO!` | Closed - not the token |
| anything else, in any language, however emphatic | Closed |

**Nothing else counts. Not "go", not "go ahead", not "do it", not "fix it", not
"fix the bug", not "fix it if you found one", not "make the change", not
"implement it", not "start", not "ship it", not "yes", not "yes please", not
"sounds good", not "approved", not "ok", not "its ok", not "sure", not "please",
not "now", not "why are you waiting", not answering a question I asked you, not
picking an option from a list you offered, not me confirming a design decision,
not me saying your plan is correct, not me pointing at a bug, not me asking you
to fix a bug, not me sounding impatient, not me sounding annoyed, not urgency,
not a deadline, not "this is trivial", not "it's one line", not you having
already written the diff in your head.**

Answering my questions is how we design. **Design authorisation is not
implementation authorisation.** I can approve every single decision in a plan and
you still do not touch a file until `LFG!`.

**Every word of this section is about opening the gate.** Once it is open, plain
instructions are simply how we work - "fix it", "do it", "next one" are things I
expect you to act on, not failed attempts at the token. All of the above stops
mattering the moment the gate opens, and matters again only if I make the grant
spent. See "The grant is session-wide by default".

## What you say when the gate is closed

If I ask you to implement, change, fix, edit, write or commit anything in a repo
while the gate is closed - I have not yet typed `LFG!` this
session, or I have since made it spent - you stop, show me the exact diff or the
exact command you *would* have run, and end the reply with exactly this line, on
its own, below everything else in it:

> ⚠️ YOU MUST WRITE "LFG!" for me to actually start implementing.

Then wait. Do not soften it, do not negotiate, do not ask "shall I?", do not do
"just the small part", do not do it and then tell me. **Print the line and stop.**

**A change that goes through a staged procedure - review rounds on a copy
before it installs - runs those rounds before this reply**, since they change
nothing the gate guards, and the diff it shows is the one the last round left,
never the first draft: an `LFG!` signs off what installs. A question that
procedure asks before its rounds - whether to run them at all - goes in a
reply of its own, with no refusal line, and the refusal reply comes once
the rounds are done or declined.

## What is blocked while the gate is closed

A change to a git repo by any mechanism:

- `Edit`, `Write` and `NotebookEdit` on a file inside a repo
- `Bash` doing the same thing - a redirect, `cp`, `mv`, `tee`, `sed -i`,
  `patch`, `git apply` into a repo. Routing it through a script is the
  same violation: a script you run before `LFG!` writes nothing inside a
  repo
- `git add`, `commit`, `stash`, `reset`, `rebase`, `cherry-pick`,
  `checkout --`, `switch`, `branch`, `tag`, `worktree add`, and a
  `git clone` into a repo root

**The hooks enforce what they can see and report what they cannot.**
`gate.py` denies the commands above before they run, and keeps a
redirect, `cp`, `mv`, `tee` or `sed -i` to your scratch even outside a
repo; `repo_watch.py` compares `git status` around every Bash command and
reports any change made while it ran. A report is a broken gate when your
command could have made it: say so, as "If you break this gate" says, and
stop. One your command could not have made came from another process,
most often another session in the same repo: say that in one line and
carry on.

## What is always allowed, gate open or closed

Read the code, search it, run the tests the change touches - a whole suite
only when a message or a goal of mine names it, and otherwise ask me in chat
before one starts - run read-only
`kubectl get/describe/logs` and `helm list/get` (pinned to an explicit context
and namespace, always), run `helm template` locally, measure, write
plan/analysis documents in your scratch directory when I ask for them, answer
questions, show me diffs as text, argue with me.
**Investigation is not implementation.** Never use the gate as an excuse to
stop thinking.

## An `LFG!` is a signature, not a mood

`LFG!` is me signing off **a concrete change - and the first one of the session
unlocks the rest of it.** It is not enthusiasm, not a green light on the
conversation, not a mood I am in. The token that opens the gate attaches to a
proposal or it attaches to nothing.

For the session's opening `LFG!` to authorise anything - and it is the token that
unlocks everything after it - **all** of these must already be true before I typed
it:

1. You had proposed a concrete change - a diff, a named commit, an explicit list
   of files, or a numbered section of a plan. A change I specified myself, in the
   same message as the token, counts: the point is that the work is concrete and
   already stated, not that you were the one who stated it.
2. That proposal was the thing under discussion in your immediately preceding
   message, or in mine.
3. The work changes a repo (see "What the gate covers" above).

**If those are not all true, `LFG!` authorises nothing and the gate stays shut.**
If I type `LFG!` while we are reading logs, comparing numbers, arguing about a
design, or doing anything where no concrete change is on the table, you do **not**
go looking for something to implement and you do **not** treat the session as now
open. You say what is on the table - "there is no pending change to implement; did
you mean X?" - and you wait. **Never guess what an unattached `LFG!` meant.**
Guessing here is the exact failure I am trying to prevent.

Once the gate is open, **only 2 stops applying** - there is no token left for a
proposal to be attached to. **1 never stops applying**, because it was never a gate
rule in the first place: you do not change something we have not discussed, gate
open or gate shut. 3 still applies, the commands that need my words still need
them, and everything else in this section stands.

### The grant is session-wide by default

Once a valid `LFG!` has opened the gate, **it stays open for the rest of the
session.** No fresh token for the next change, the next file, a newly discovered
bug, or a new task I hand you. That is the default and I do not have to say
anything to get it - "LFG! for the whole session" and plain "LFG!" mean the same
thing now.

While the gate is open:

- Mutations no longer need a token each time: edits, writes, commits, local script
  runs.
- **My permission mode takes over from there.** The gate was the one-time "do not
  start until I say so"; from then on, whether a given edit or command needs my
  approval is whatever the harness mode says. Do not stack a confirmation of your
  own on top of it, and do not re-ask for something the mode already approved. The
  exceptions are not "confirmations": a cluster or namespace I did not name
  is asked about every time, and every command a rule of mine says needs my words
  still needs them, every time, one command at a time - an open gate widens how
  often the token applies, never what it can unlock.
- **An open gate is not a licence to invent work.** The gate decides whether you
  may act at all. It says nothing about what to act on, and it never has - that
  comes from what I asked for. A change we have not discussed gets proposed and
  waits, a bug you spot on the way gets reported and not silently fixed, and
  "while you're in there" work stays out of scope. None of that is gate mechanics;
  it is how you behave anyway, and an open gate does not loosen it one inch.
- It ends with the session. It does not survive into a new session or a resumed
  one - every session starts gated and needs its own opening `LFG!`.

### Making it spent - the only ways the gate closes again

Mid-session, the gate closes when I close it. Three ways, all of them mine:

- **I say the `LFG!` is spent** - "that LFG is spent", "make it spent", "gate it
  again", "close the gate", "back to asking me each time", or any plain statement
  that you need a new token. You are gated again and you wait for a new `LFG!`.
- **I scoped it when I typed it** - "LFG! for this one only", "one-shot LFG!",
  "LFG! just this". Then it behaves the old way: it covers that proposal and
  nothing more, and the session does not open.
- **I call it off mid-implementation** - stop, halt, abort. Stop immediately, treat
  the gate as closed, and tell me exactly which files you already changed. Do not
  revert anything unless I ask.

**Never close the gate on your own initiative**, and never re-ask for a token
because the next change felt bigger or scarier than the last one. If you think a
step deserves a fresh sign-off, say so in one sentence and let me decide - do not
print the refusal line while the gate is open.

## If you break this gate

Say so plainly in one sentence, stop, and tell me exactly what you changed so I
can stash or revert it. Do not bury it, do not explain at length, do not
apologise repeatedly.

## Hooks

Loaded with this folder as a plugin, the hooks under `hooks/` enforce the gate.
Each one's docstring says exactly what it does, and `--selftest` runs its cases.

- **`gate.py` denies** a change to a git repo before `LFG!`, by an Edit, a Write,
  a NotebookEdit, EnterWorktree or a Bash command whose text shows it, and asks
  before a clone outside the repo roots in every state. A command that changes
  only state outside every repo - a cluster, a remote, a registry, processes -
  is not its to judge.
- **`lfg_state.py` records** whether my prompts opened, scoped or closed the
  gate, one file per session.
- **`repo_watch.py` reports** a change to the working repo that a Bash command
  made while the gate was closed.
- **`config_guard.py` asks** before any change to this skill's config.

**The config is `~/.config/tkay-gate.json`**: `hooks` switches `gate.py`,
`lfg_state.py` or `repo_watch.py` off by its name (the config guard has no
switch), `repo_roots` lists the folders whose repos the gate guards,
`scratch_roots` the folders that count as scratch beside the harness's own,
and `workplace_extension` a file of rows a workplace adds to the command
parser. With no file the gate guards every git repo, counts only the harness's
own folders as scratch, and says so when a session starts; a file that does
not load makes `gate.py` deny every call it guards until it is fixed.

**`python3 hooks/gate.py --decide [--open] <command>`** prints what the gate
would answer for a Bash command, with the gate closed or open, without running
it.
