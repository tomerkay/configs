# My Claude config

This repo is my user-level Claude Code config: the root `CLAUDE.md` is loaded
into every session on the machine, and the hooks, settings and `tkay-*`
skills are live the moment they are saved. This file holds how each of them
is changed, and the root `CLAUDE.md` points every session here before it
edits one.

## A staged change, installed on one question

**A file that is live the moment it is saved is never edited in place** - the
root `CLAUDE.md`, a file under `personal/`, a `tkay-*` skill, a hook, a
home file the sync publishes, a file of the `~/repos/configs` repo the sync
runs from. The sections below name what each kind adds; the procedure
itself is this one:

1. **Stage it.** Copy the file into this session's handoff directory and make
   every edit to the copy. Keep a second, untouched copy beside it: the base
   the edits were made on.
2. **Ask whether to review it, once per change.** Before the first
   review round, propose the review as a ❓ of its own with its Full
   Assessment, whose Why Yes and Why Not say what a second reader could
   catch in this change and what the rounds would cost me on this
   change - a doc review or a CR, and the tests a CR runs again.
   **Step 3's install question comes in the same block, as the
   review's other answer**: everything step 3 shows above its question,
   and "❓ Q<n> Install it into `<file>` without a review and commit?"
   with the change's Full Assessment, a proposal of its own and never an
   alternative under the review. A yes to the install is step 4, and a
   no to the review alone asks step 3's question again, showing no
   review. On a yes to the review, the rounds run as `review-rounds.md` says,
   the follow-up rounds included, with no second question. The answer
   holds for the change until it installs: staged again on a new base,
   by step 4 or by the check of "My Claude config is a git repo", it is
   reviewed again on a yes and not on a no, with no new question.
   **Each review runs in a fresh agent**, never in the session that staged
   the change. **How a round runs is `review-rounds.md`'s, beside this
   file** - the standard it reviews by, the agent's prompt, the rounds of
   fixes and where they end: on my yes to the review, read it whole before
   the first round, and never run a round from memory of it.
3. **Ask once**: show the diff, the last review when one ran - shown
   as the `tkay-code` standard's `separate-sessions.md` shows a fresh
   agent's review: its return as the agent gave it, never the whole file
   and never a summary of the session's own - and the
   message of each commit that installs, written by the `tkay-code`
   commit standard, then end the reply with "❓ Q<n> Install it into
   `<file>` and commit?", with the change's Full Assessment nested under
   it, as every proposal carries one: the call on installing it, the
   change's Profile, and its Why Yes and Why Not, which may repeat the
   commit's from the review. When a review ran, the last one judges the
   copy that installs; when rounds of fixes ran, a line per round above
   it says what that round's review found and what its fixes changed.
4. **On my yes, install and commit it yourself**, as plain commands with the
   sandbox off - it denies these paths, and gpg cannot sign inside it. Never
   hand me the `cp` to paste while that route is open: the question is the
   safeguard, and a paste is the same install with a round trip added.
   **Compare the live file with the base first, in the same command as its
   `cp`** - every file's `cmp -s <base> <live file>` chained with `&&`,
   then every `cp <staged copy> <live file>`, each path written out
   absolute, never with `~`, so one difference stops every copy and
   another session's change can land only in the moment between a file's
   compare and its copy. For a file the change adds, `test ! -e <live
   file>` stands in for its `cmp`, and `/dev/null` for its old base in
   the merge below. `-s` prints nothing, so on a non-zero exit compare
   each file again on its own to find the one that moved. When they
   differ - another session changed it since - the `cp` would overwrite
   that change, and the commit's diff would no longer be the staged one:
   install nothing, copy the live file in as the new base, beside the old
   one, and stage the edits again on it.
   **The edits move onto the new base with `git -C <this session's
   handoff directory> merge-file <staged copy> <old base> <new
   base>`**, which writes the merge into the staged copy. A non-zero exit up
   to 127 is the number of conflicts: make the edit again by hand on the new
   base's text in place of each marked block. An exit above 127 is an error,
   and the staged copy is untouched: fix the command and run it again. Then
   check the result with a plain `diff` against the new base: it must show
   the edits of the diff last staged and nothing else, every line read.
   Then run steps 2 and 3 again, step 2 on the answer it already has,
   with the staged commits started over on the new base as the commits
   that install - each fix commit folded into the one it fixes - named on
   from the last S<n>, so the next review finds none of them in the
   previous one and reads them in full. The macOS `diff3 -m` is never
   used for the merge: it can drop a line at the edge of a change and
   still report a clean merge.
5. **If the install or the commit is refused**, confirm the staged copy still
   exists, print the exact command for me as a `! <command>` and stop. Never
   reach the same change by another route.

**A change is checked where it can be seen.** The session that made it is
the wrong place for two kinds:

- **A changed `SKILL.md` is checked in a fresh agent that loads the
  skill.** A session keeps the text of a skill it already loaded, and
  loading it again shows nothing new.
- **A changed root `CLAUDE.md`, or a changed import, is checked in a new
  session.** An agent started from the session can still hold the
  instructions that session started with.

## My home files are published - private values go in the PRIVATE block

**My dotfiles, the root `CLAUDE.md`, my Claude settings, my hooks and my
`tkay-*` skills are copied into a public GitHub repo on a schedule** by
`~/repos/configs/bin/sync-configs.sh`. It holds the list of home files it
copies; the Claude files it copies are whatever the `~/.claude` repo tracks,
`personal/` aside (see below). It copies the working tree, not the last
commit, and that is on purpose - do not raise it as a bug. Treat every one
of those files as public the moment you write to it.

**For this purpose an internal identifier IS a credential, and so is an
account identity.** A Slack channel ID, a Tailscale or internal hostname, a
cluster, context, node or namespace name, a firewall rule or cloud project
name; and on the personal side any e-mail address other than my work one, and
my username on any service - GitHub, GitLab or anything else. None of it may
sit in a published file in the clear, any more than a token may.

**Decided public, do not raise again:** my handle, my work e-mail, my employer
and my GPG fingerprint; Atero in any form or role - the word, the `atero`
namespace, a label prefix, a repo name; the names and URLs of our GitLab
repositories and chart registry; Slack channel names (IDs stay private); the
Crusoe CLI profile name; the product-level names my skills use - a monitor, a CRD
group, a chart; and Crusoe's own default firewall rule and network names,
which every customer has. A sweep that finds only these is clean.

**A published file with no block cannot hold a value from the first list at
all.** The Claude settings file is one: a value that has to live there is
either accepted as public, which widens the list above, or the file stops
being published - ask which, do not decide alone.

**In a shell rc, such a value goes ONLY between the markers the sync script
defines as `PRIVATE_OPEN` and `PRIVATE_CLOSE`**, exported as a variable; the
sync deletes those blocks before it commits. A function or alias outside the
block reads the variable, never the literal. **A hook or a skill has no block**,
so it carries no such value at all: it reads it from a file under `~/.config`
that nothing syncs - not from a shell variable, which a desktop-launched
session never sees - and treats a missing file as the feature being off. A
missing file must never fall back to a built-in default that would then be
published.

The sync has Claude read every added line and refuses the commit on a finding,
so a slip stalls the sync rather than leaking - but it is the last line, not
the rule. When you put a value in the block, say so in one line.

**A change to a home file the sync publishes is staged and committed with
its reason, in the turn it is made.** These are the `HOME_FILES` of
`~/repos/configs/bin/sync-configs.sh`, and only a sync run given `-m` and the
files it covers commits them; a run without `-m` only logs them as waiting.
Each is read by its tool the moment that tool starts - the shell rc files by
every new shell, this session's included - so a broken one is live the moment
it is saved. It goes through "A staged change, installed on one question",
and two things are its own:

- **The install and the commit are one command**: the compare and the
  `cp` of step 4, then `sync-configs.sh --no-push -m "<message>" <file>...`,
  chained with `&&`, so no scheduled run commits the change first.
  Pushing is left to the next scheduled run.
- **A refused run names the other home files with a pending change.** Each
  gets its own reason from me before this one is committed, never folded into
  this message.

## The sync's own repo takes the same staged change

**A file of `~/repos/configs` that the sync does not copy in - the scripts
under `bin/`, the README, the `.gitignore` - goes through "A staged change,
installed on one question"**, and is committed in that repo, on `main`,
in the same turn. The scripts are live: launchd runs the sync on its
schedule and cron runs the daily updates, so a half-made edit runs on the
next tick, and the sync pushes whatever that repo has committed.

**Its `claude/` and `home/` are copies the sync rebuilds on every run.** A
change goes to the source - the file in `~/.claude` or under the home
directory - never to the copy, which the next run overwrites.

## My Claude config is a git repo - every change is committed

**`~/.claude` is a local git repo.** Its `.gitignore` ignores everything and
then allows back only the files I hand-write; `git -C ~/.claude ls-files`
lists them. Everything else in `~/.claude` - sessions, memory, caches,
installed skills - stays untracked.

**It has no remote: the commit is the last step, and publishing is the
sync's job.**

**I change it often, in other sessions too, so it moves under you.**
Before each step of work on it - staging a copy, each review round, the
install question, the install - list the commits since the tip you last
saw and the changes not yet committed:

```
git -C ~/.claude log --oneline --stat <that tip>..HEAD
git -C ~/.claude status --short
```

The first look of a session records the tip it starts from. When either
shows something new - the `model` line below aside - say so in one line
and judge each new commit or uncommitted change against the proposal:

- **It touches a file the proposal changes, or a rule the proposal rests
  on or restates**: read it, stage the proposal again on top of it, as
  the install step of "A staged change, installed on one question" moves
  the edits onto a new base, and review it again, when step 2's answer
  was yes, before the step goes on.
- **It does not**: name it as unrelated in that same line, and go on.

**No change to a tracked file is ever left uncommitted.** Every edit,
deletion, rename and move is committed in the same turn as the change,
whatever task it came up in. A deletion is the dangerous one: git lists a
file until a commit records that it is gone, and the sync stops on a
tracked file that is missing at home and publishes nothing, dotfiles
included.

- **A change to the root `CLAUDE.md`, a file under `personal/` or a
  `tkay-*` skill goes through "A staged change, installed on one
  question"**, and its commit follows the `tkay-code` commit standard,
  signed, deciding squash or new commit like anywhere else. A hook adds
  its own steps below.
- **A turn that changed anything in `~/.claude` ends with
  `git -C ~/.claude status --short` printing nothing.** Run it before
  the last message. Anything it lists is read and committed before you
  reply, including a change you did not make - with the one exception
  below.
- **The `model` line of `settings.json` is never committed.** The harness
  rewrites it on every model switch, and the tracked copy keeps the value
  it has. Stage that file hunk by hunk (`git add -p`) and skip the model
  hunk every time; never commit it with a pathspec, which takes the whole
  file. A working tree whose only difference is that line is clean for the
  status check above, and that line is never a review finding either - not
  bycatch.

**A new file joins the allowlist only after I agree.** Tracking a file
publishes it: the sync copies whatever this repo tracks into the public repo,
all but `personal/`.

## A hook is live the moment it is saved

**A hook - a file under `~/.claude/hooks` or a `tkay-*` skill's `hooks/` -
is never edited in place.** Every session on this machine runs it the moment
it is saved, so a half-applied edit is not a draft there. The `tkay-gate`
skill's `gate.py` fails closed: if it raises, it denies every call it guards,
in every session, including the commands that would undo the edit. A
permission layer can refuse one edit of a change and allow the next, which
is exactly how that state arises.

It goes through "A staged change, installed on one question", with steps
of its own:

- **Test each staged copy, once, before anything judges it** - step 2's
  question, a review round or step 3's question - so the copy that
  installs is the copy last tested, whatever changed it. Run its
  `--selftest` where it has one, and put every case the change is about
  through the copy before the live file is touched. Time it there too,
  as "A hook is small and fast" says.
- **A change to a file another hook imports tests that hook too**: a
  change to `skills/tkay-tools/hooks/command_parser.py` or
  `hook_support.py` runs the tests of every hook that imports it
  against the staged module, since one failing to import blocks every call
  it guards. **`sh ~/.claude/.claude/test-parser-hooks.sh <skills folder>`
  finds those hooks and runs their tests at once.** None of them reaches
  the staged module as it stands, so give it a copy of `skills/` in the
  handoff directory with the staged files put in it. With no folder it
  tests the live hooks, for the run after the install.
- **Install it in one `cp`**, behind step 4's compare, then run the same
  tests against the live file before the commit. No allow rule passes a
  hook's install: a wildcard rule matched copies out of the hooks
  directory too, so each install goes to my permission prompt, which
  shows the exact command.
- **A failure in the live tests is undone with `git -C ~/.claude restore
  <file>` before anything else**; when the broken hook denies that, print it
  for me as a `! <command>` and stop.
- **A hook's script is deleted only once no open session still registers
  it.** A session reads a plugin's `hooks.json` when it starts, so one
  that still names a deleted script fails on every call that registration
  guards, and a `|| exit 2` entry blocks them all, until the session
  restarts. A hook registered in a skill's own frontmatter is the other
  way round: a session that has loaded the skill picks up a change to it
  while it runs, as the
  [skills docs](https://code.claude.com/docs/en/skills#edit-a-skill-during-a-session)
  say of `SKILL.md`, so a hook added there starts running in open
  sessions at once. Remove the registration and the text that names the
  hook in one commit, and delete the script in a later one, from a fresh
  session, once the sessions that started before it are closed.

**If a hook is already broken**, the first line of your reply says so, names
what it now denies, and gives the `! git -C ~/.claude restore <file>` that
undoes it.

## A hook is small and fast

**Every call a hook sits on waits for it, so a hook costs about what
starting its interpreter costs, and adds nothing to the context on the
normal path** - a hook in `settings.json` and one in a skill's frontmatter
alike.

- **It decides from its payload and a small state file of its own.** It
  never reads the whole transcript, walks a directory tree, or calls the
  network or a model. Of the transcript it may read a fixed number of
  bytes from the end, which costs the same however long the session is.
  A subprocess runs only where the answer needs one - `git` for a repo's
  state - with a timeout.
- **It prints only when it denies, asks or reports.** What a hook adds to
  the context is paid for in tokens on every turn it fires, and a Stop hook
  that sends a reply back costs a whole turn, so its check is one that
  rarely fires.
- **It is timed on the largest real input it will meet**, and the time is
  given with the diff. One that cannot stay that cheap is not built: say
  so, and propose another route.

## My `tkay-*` skills are standalone and generic

I hand my `tkay-*` skills to other people as-is, so each one must work in a
session that has never seen a CLAUDE.md of mine or any other skill. When
you write or edit one:

- **It works the same whether or not any other skill of mine is
  installed.** No step of it runs, is skipped or changes shape because
  another skill is or is not installed, and it never reads what another
  skill writes by that skill's own layout - a section name, a column, a
  label, an emoji. Where its work overlaps another skill's - a review, a
  commit - it writes out how that work is done, in its own words; another
  skill being installed may sharpen the result, never decide whether a
  step runs. The case that set it: a goal rule that, with no review skill
  installed, ran no review at all and reported the branch as not
  reviewed.
- **It points at nothing outside itself** - no CLAUDE.md, no other skill, no
  path on my machine. Its own `references/` and `hooks/` are fine.
- **It names no other skill, anywhere**: not in its description, its body,
  its references, its hooks' comments or its test labels - not as a
  pointer, not as the owner of a job, not as a sibling "handed out
  together". A name assumes the other skill is installed and carries its
  rules in by the back door. Another skill's job is described by its role -
  "a skill that sets the standards code is written to" - and a rule this
  skill needs is written into it, or into a file shared by symlink. Its own
  `name:` line, a hook naming its own skill, and the frontmatter a file
  lent by symlink keeps from its owner are the only names. The case that
  set it: a code skill that said "the CR standard lives in the review
  skill" by name, which no review checked, since the rule above reads as a
  ban on paths alone.
- **A file two skills need is shared by symlink**, as `tkay-docs`
  says for any catalog. For mine, the sync's `cp` follows the link and
  publishes a real copy into each skill, which it rebuilds on every run,
  so the copies never drift. Two skills' hooks never check the
  same thing: each checks only its own skill's side, so nothing is
  checked twice when both are loaded, and code the hooks share is a module
  symlinked like any other file. The case that
  set it: `tkay-review` reading `../tkay-code/references/`, which broke
  for anyone who installed the review skill alone.
- **It states every rule it relies on**, in its own words: a cluster command
  in it carries `--context`/`--kube-context` and `-n`, a safety rule it
  depends on is written into it. A copy of a rule from a CLAUDE.md of mine
  is the price of standalone; keep it to what that skill actually needs.
- **Knowledge specific to my workplace, Crusoe and its Atero site, stays
  out of every `tkay-*` skill but `tkay-cluster`** - its clusters, cells,
  backoffice, charts and repos. My rules for an operation on a cluster or
  a cell go in `tkay-cluster`; what a teammate could use as it stands goes
  in the team's `atero-skills`, by the test of "`personal/` holds what is
  mine alone" below; what is left is mine, and goes in the root
  `CLAUDE.md` or `personal/`. Every other `tkay-*` skill works
  for an engineer anywhere, `tkay-house-rules` included; an example taken
  from my work that names no Crusoe or Atero system is fine.
- **It names nobody and nowhere**: not me, no cluster, node,
  namespace or label value. It says "me" and "my", which reads as whoever
  loaded it, and derives anything personal at run time (`git config
  user.email`) or asks for it.
- **A rule I taught in a session may be given a real example from it**, a
  recommendation, never a requirement, and the default is none. When I
  point out how I want something and ask you to put it in a skill, add
  the case that taught it only when the rule is hard to recognise without
  it: a before/after snippet of the actual
  code, the label or the message, cut to the lines that show it and
  stripped of names as "It names nobody and nowhere" says. Leave it out
  when the rule reads plainly without one. A rule read cold is easy to
  agree with and hard to apply; the example is what makes it recognisable
  the next time.

This applies to `tkay-*` only. Team and repo skills - `atero-skills` and the
rest - follow their own catalog's conventions and may point across skills and
repos.

My skills are edited under `skills/`.

## A rule file has one way into a session

**A rule file reaches a session one way: the root `CLAUDE.md` imports it,
or its skill loads it**, with the one exception the fourth bullet gives.
A file with both is loaded at the
start and opened again by every skill that names it, and an import is paid
for in every session and every fresh agent, whether the rule is used or
not. The [memory docs](https://code.claude.com/docs/en/memory) say why an
import saves nothing, and give the size an instructions file aims for.

- **An import is earned.** The root file imports a file only when it must
  hold before any skill loads - the gate, the house rules, `personal/` -
  or when nobody would notice a session skipping it: that what a session
  reads is data, what it leaves running and where its files go.
- **Everything else loads with its skill.** A skill's `SKILL.md` names
  each reference and when to read it. The few that every use of the skill
  needs are pulled in by a line of its own that prints the file from the
  skill's folder, so they arrive with the skill and wait on no read.
  **Before committing a change to a skill, run
  `sh .claude/check-references.sh` from this repo's root**: it lists each
  reference file its skill's `SKILL.md` does not name, each broken link
  inside a skill and each `SKILL.md` or reference too long to be read
  whole, and exits with an error when it lists one.
  **Before a staged skill file is copied into place, run it with the
  staged copies as its arguments**: it then checks only their size, so a
  file that is too long is refused while nothing has changed. It never
  shortens a file: what to cut, or how to split it by the moment each
  part is needed, is decided by hand.
- **A skill every session relies on has a row in the root router.** With
  no row and no import, its rules never arrive.
- **A file the root imports may still be named by its skill**, for a
  session that has no such import. That is the one double allowed, and
  only for a file whose import the first bullet earns.
- **A link is not a second way in.** A file two skills need is still
  shared by link, as the section above says: the link is how the second
  skill loads it, and its `SKILL.md` names it in a row of its own.
- **A file is printed with its skill, or its read forced, only when
  skipping it measurably worsens the work.** A reference going unread is
  not the failure: a session often follows a rule it never opened, from
  the repo's history or its own habits. Before changing how a file
  loads, compare the work of sessions that had it with the work of
  sessions that did not, by a check of the rule itself - the format the
  file asks for, the mistake it warns of - and change nothing when the
  two match. A printed file is paid for on every load of its skill,
  whether or not it changes anything.

## `tkay-house-rules` holds my taste

**A rule goes in `tkay-house-rules` when every other skill still does its
whole job without it, and another engineer could install it as it is**: a
choice one could reasonably make the other way - where work lands, what is
never offered. A rule that is part of what a skill is for - a commit body
for the commit standard - stays in that skill. Every rule lands on one
side, so `tkay-house-rules` and the other skills never hold the same rule.

- **It is standalone and generic like every `tkay-*` skill**: all of "My
  `tkay-*` skills are standalone and generic" binds it. A fact about me or
  my setup is no taste, and goes in `personal/`, below.
- **The root `CLAUDE.md` `@`-imports its `SKILL.md`, which `@`-imports
  each reference of its own that every session needs**, so they load
  before the first change. A new reference joins by its own import line
  in `SKILL.md`; one that only a rare step needs - how a rewrite runs,
  what its hooks are - and one linked from another skill are named
  there, not imported.
- **The gate lives in the `tkay-gate` skill, beside its hooks**, whatever
  this test says of it: every rule about the token is there, and the root
  `CLAUDE.md` imports that skill's `SKILL.md` and names the gate only where
  another rule meets it. **The commands that need my words stay in the
  root `CLAUDE.md`**, whatever this test says of each row. The skill
  states the habit - what is never offered, how a rewrite I asked for runs
  - and its `SKILL.md` never says which command needs my words; the hook's
  docstring does, as the next bullet says.
- **Its hooks enforce the words rule and the every-state guards beside
  the gate**, by a config under `~/.config` that nothing tracks. Its
  `hooks.md` names each hook and the kind of call it stops; which command
  needs my words is the hook's own docstring, and in prose the root
  `CLAUDE.md`'s.

## `personal/` holds what is mine alone, and is never published

**A fact goes in a file under `~/.claude/personal/` when it is true of me
and not of my teammates**: my name and handle, my machine, a path, an
account, how my own settings and hooks behave, how I like a thing done. No
skill carries one.

**The test is a teammate: would another engineer at Crusoe, with none of
my setup, act on this line as it stands?** Then it is the team's, however
I came to learn it, and it goes in the skill of the `atero-skills` plugin
that covers the moment it is needed - never here, and never in both.

- **What passes the test is mostly how a shared system behaves**: how an
  internal service answers when it fails, what the org's policy prompts
  on, which tool reads a log.
- **What I want done about it stays here, in a line of its own** that
  points at the skill for the fact: what a reply says, when a session
  stops for me.
- **When no skill there covers the moment, ask me where it goes** before
  writing it anywhere. A new skill for one tip is rarely the answer.

The case that taught it: two of my notes said that GitLab answers 404 when
Tailscale is down, and which log reader draws no prompt. Both held for the
whole team, which had neither.

- **The root `CLAUDE.md` `@`-imports `personal/index.md`, which `@`-imports
  each file beside it that every session needs**, so they load in every
  session. A new file joins by its own import line there; one that only
  a rare moment needs - how a command gets to run - is named there, not
  imported.
- **It is tracked here and never published.** The sync skips the
  directory, refuses to commit when its copy holds one, and tells its
  review that any line under it is unsafe; `sync-configs.sh` names the
  directory once. So a file there may hold what a published file may not -
  an internal hostname, a channel ID - and still no token or password,
  which stay in a file under `~/.config`.
- **It may point anywhere** - at the root `CLAUDE.md`, at a skill - since
  nobody installs it.
