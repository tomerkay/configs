# configs

## Changing this repo

- Before the first edit of a file here, read `~/.claude/.claude/CLAUDE.md`
  and follow it: it owns how a change to this repo is staged, reviewed and
  committed, and what a published file may hold.
  - It is read, not imported, so a session that only reads here does not
    carry it.

## For someone who cloned this repo

- The Claude Code skills this repo publishes are the folders under
  `claude/skills/`. Each one's `SKILL.md` opens with a `description` that
  says what the skill is for.
  - Asked what skills there are, read those descriptions and answer from
    them.
- Claude Code loads no skill from that folder: a skill works once its
  folder sits under the user's own `~/.claude/skills/`.
  - Asked to use one that is not installed there, say what it does and ask
    before copying. Then copy its whole folder there, read the copied
    `SKILL.md` and follow it. Where it says `${CLAUDE_SKILL_DIR}`, use the
    full path of the copied folder.
  - Install only the skill that was asked for. Some of them change how
    every session behaves once installed, such as one that refuses a
    change to a git repo until a token is typed.
