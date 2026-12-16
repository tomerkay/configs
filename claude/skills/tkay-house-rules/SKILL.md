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
it, so a session that imports this file loads each of them with it.

- **Which branch work lands on, worktrees, backups, where a fix lands,
  when history below HEAD is rewritten, force-pushing my own branches**:
  @references/branches.md
- **Pushes and MRs**: @references/push-and-mr.md
- **`SendFeedback` and auto memory**: @references/off-switches.md
- **The handoff directory and its cleanup**: @references/handoff.md
- **The format of a doc file I ask for**: @references/doc-files.md
- **Links in a chat post**: @references/chat-links.md
- **The skills my instructions name, loaded again whole when next needed
  after a context summary**:
  @references/compaction.md

**Two references are not imported, since only one step needs each**:

- read `references/rewrites.md` before the first command of a rewrite
  below HEAD that I asked for;
- read `references/hooks.md` before working on one of this skill's hooks
  or its config: it names each hook, the kind of call it stops, the
  config and the command that tests one.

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
