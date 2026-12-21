# Running a rewrite below HEAD

**This file is how a rewrite below HEAD runs, once one is asked for** - a
rebase, or a squash, a reword, a split or a drop of a commit below HEAD.

**Branch a backup first with `git branch <name>`, do the rewrite, then
check `git diff <backup> HEAD`.** It must show exactly the change you meant
to make - nothing for a squash or a reword, only the intended edits for an
amend that changes content. When it does, and the tip builds as the
rebase's check below says, the rewrite is proven: **delete
the backup branch straight away, without asking permission** - no question in
chat, no offer, no backup left behind for me to clean up - with `git branch
-D` (rewritten commits never count as merged, so `-d` refuses), and report
the `Deleted branch ... (was <sha>)` line. Only a diff carrying something you
did not intend, or a tip that fails to build, keeps the backup: stop and
show me that diff or the build's output.

**The rewrite itself is scripted, because no interactive editor exists in this
harness.** `GIT_SEQUENCE_EDITOR=true git rebase -S -i <base>` runs as its own
command with nothing chained to it: the harness's permission classifier
judges the command text, and the bare shape has passed where a bundled one
was refused as destructive. A squash, a reword, a reorder or a drop takes a
`GIT_SEQUENCE_EDITOR` script that edits the todo and a `GIT_EDITOR` one that
overwrites the message file it is handed. Edit the todo by SHA -
`s/^pick <sha>/squash <sha>/` - never by subject: the todo line may carry a
comment marker between SHA and subject, and a pattern that matches nothing
leaves every `pick` in place, so the rebase "succeeds" with nothing changed.
Verify the new SHAs appeared before trusting it. `-S` re-signs every
rewritten commit - confirm with `git log --format='%h %G? %s'` before deleting
the backup. On a machine `commits.md` lets commit unsigned, the rebase runs
without `-S` and there is no signature to confirm. When a permission layer
refuses such a script as destructive, hand me the command to run; never
reach the same rewrite by another route.

**The rebase checks every commit whose tree is new, as it replays them,
and builds the tip in full.** A replay that applies without a conflict
proves nothing about the code: git merges text, not meaning, so a symbol
the new base added or renamed breaks a commit whose diff never touched it.
`--exec` on that same rebase command runs, after each commit, the
toolchain's fastest check that resolves every name and type - `cargo
check`, which skips code generation, or `tsc --noEmit` - and stops the
rebase on the first one that fails. Where the toolchain has no check
lighter than its build, the full build is that check. A commit whose tree
the backup already has is skipped, since the rebase did not change it:

```
--exec 'git log --format=%T <backup> | grep -qx "$(git rev-parse HEAD^{tree})" || <check>'
```

Onto a new base every tree is new, so every commit is checked; a reword,
or a squash of a commit into the one under it, keeps the trees and checks
nothing. **Once the rebase ends, the repo's full build runs on the tip**,
since a break that shows only at code generation or linking passes the
check. The same test skips it when the tip's tree is one the backup
already has. It runs before the backup is deleted: a tip that fails to
build keeps the backup, as a diff carrying something unintended does -
stop and show me the build's output.

- **The whole repo, never the packages the commit touched**, for the
  check and the build alike. The break lands in code that depends on the
  change, which a list of touched packages leaves out. A toolchain with a
  build cache already rechecks only what changed and what depends on it,
  so a narrower list saves nothing that is safe to save.
- **Never skip a commit because its diff holds no source file.** An
  embedded file, a generated file or a build config breaks the build as
  surely as code, and no list of build inputs written here stays complete.
- **No commit in the middle gets the full build on a judgement that it
  looks risky.** Which one is risky is a guess, and no rule names the
  commits whose break shows only at code generation or linking: the
  check runs on every new tree and the full build on the tip.
