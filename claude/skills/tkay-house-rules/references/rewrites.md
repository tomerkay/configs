# A rewrite below HEAD

**This file is how a rewrite I asked for is scoped and run.**

- **Before a rebase I asked for, ask me whether it may reword, squash and
  split.** My answer scopes that one rebase; with no answer it is a plain
  replay.
- **Reword is free only for a commit whose SHA changes anyway in that
  rebase.** Onto a new base that is every commit; in a squash of the third
  commit it is the third and everything above it, and the commits below keep
  their SHAs, so rewording one of them is a rewrite of its own and needs my
  word.
- **Squash and split only on my yes** to that question, or my words naming
  them. What folds into what is decided by `commit-boundaries.md`'s test of which
  commit a change belongs in, following a code review of the branch as it
  stands when there is one, and shown to me before the rebase starts.

**When a rewrite runs: branch a backup first with `git branch <name>`, do it, then check
`git diff <backup> HEAD`.** It must show exactly the change you meant to
make - nothing for a squash or a reword, only the intended edits for an
amend that changes content. When it does, the rewrite is proven: **delete
the backup branch straight away, without asking permission** - no question in
chat, no offer, no backup left behind for me to clean up - with `git branch
-D` (rewritten commits never count as merged, so `-d` refuses), and report
the `Deleted branch ... (was <sha>)` line. Only a diff carrying something you
did not intend keeps the backup: stop and show me that diff.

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

**The rebase builds every commit whose tree is new, as it replays them.** A
replay that applies without a conflict proves nothing about the code: git
merges text, not meaning, so a symbol the new base added or renamed breaks
a commit whose diff never touched it. `--exec` on that same rebase command
runs the repo's full build after each commit and stops the rebase on the
first one that fails. A commit whose tree the backup already has is
skipped, since the rebase did not change it:

```
--exec 'git log --format=%T <backup> | grep -qx "$(git rev-parse HEAD^{tree})" || <full build>'
```

Onto a new base every tree is new, so every commit builds; a reword, or a
squash of a commit into the one under it, keeps the trees and builds
nothing.

- **The full build, never the packages the commit touched.** The break
  lands in code that depends on the change, which a list of touched
  packages leaves out. A toolchain with a build cache already rebuilds
  only what changed and what depends on it - `go build ./...` in Go - so a
  narrower list saves nothing that is safe to save.
- **Never skip a commit because its diff holds no source file.** An
  embedded file, a generated file or a build config breaks the build as
  surely as code, and no list of build inputs written here stays complete.
