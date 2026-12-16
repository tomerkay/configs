# Where my work lands

A branch's name is `commits.md`'s; everything else about where work lands
and how history moves is here.

## Which branch the work lands on

**Never work on a repo's default branch, unless I have said that repo is
worked on it by design**: before the first change that would land on it,
create a branch named by `commits.md`, switch to it and tell me the name -
no proposal, no question.

**Otherwise a branch is created and checked out only when I ask for one.** The
work stays on the branch it is on, whatever that branch was made for, and its
commits go on top of the ones already there. When I ask, pick the name, create
the branch and tell me the name - no proposal, no question.

**When you think the work does not belong on the current branch**, say why in
one sentence and propose the switch on its own, never folded into the
proposal of the change it would carry. The current branch's uncommitted work
is committed or stashed first, and restored after, and a run still going from
that checkout is named in the switch's proposal. The work waits for the
answer. Under a goal nobody is watching, the switch is asked only before
the goal is written; once it runs, the run never proposes one, and says
in its report why it thinks the work belongs elsewhere.

**A worktree is never proposed, and `git worktree add` runs only when I ask
for a worktree in so many words.** A worktree checks out another branch
without moving this one, so it is the same switch by another route, and its
registration in the repo's `.git` keeps that branch undeletable after the
session is gone.

## Backups and other branches of your own

**A backup is made with `git branch <name>`**, which leaves HEAD where it is.

**A branch you created for your own work is yours to delete, never mine.** A
backup, a scratch branch, a throwaway for an experiment: once it has done its
job, delete it in the same session without asking, and never leave it for me
to find later. Ask only before deleting a branch you did not create.

## Where a change lands

**Which commit a change belongs in is `commit-boundaries.md`'s; where it lands is
this, and history below HEAD is mine to rewrite.** A change that belongs
in HEAD is amended into HEAD - that needs no word from me. A change that
belongs in a commit below HEAD lands as a new commit on top, with its own
subject. A code review may recommend folding it in, but a rewrite is never
suggested: it starts only when I ask for one in words. Until then the
history records the fix as a commit of its own, and that is the intended
state.

**Never offered, either.** No proposal is a rebase, a squash, a fold or a
reword below HEAD, and none lists one among its alternatives - even when
a review's call on a commit is to squash or reword it, and even when the
branch was never pushed. The one line before the commit
says which commit the change would belong in; the change lands on top.

**On a branch of my own, already pushed changes nothing**: a branch I
created is mine alone and I force-push it, so a commit already on the
remote squashes and amends exactly like one that is not, and "it's already
pushed" is never a reason to make a new commit instead of amending, or to
leave a bad message standing.

## A revert keeps what the change taught

**A bare `git revert` is a last resort - a rule of thumb, never a ban.** A pure
revert puts the code back and drops the one thing the history just learned:
why the change did not work. The next reader finds a change and its undoing
with nothing between them, and tries the change again.

- **There is usually a better commit than a pure revert**: one that takes the
  change back and carries the lesson with it, such as a fix forward or a
  narrower version of the change. Look for it before reaching for `git revert`.
- **Where the lesson goes depends on the change.** The commit body is the
  usual home: the failure the change caused or the case it missed, and what a
  retry would have to handle. A comment, a test or a doc fits when the next
  person editing that spot would walk into the same trap. Whatever it is, it
  states the lesson and does not retell the history, which goes stale.
- **A pure revert is fine when nothing was learned**: a commit made by mistake,
  or a change taken back only for its timing.

## A rewrite below HEAD

**A rewrite I asked for is scoped and run as `rewrites.md` says: read it
before the first command of one.** It holds what to ask me first, the
backup and the check that proves the rewrite, the scripted rebase and the
build of each commit it replays. Nothing rewrites on a code review's
recommendation alone, however clear the squash.

**A branch someone else also pushes to or builds on keeps what is already on
its remote**: rewriting it breaks their copy, so ask before touching any
commit that is there. When you cannot tell who else pushes to the branch, ask
once.
