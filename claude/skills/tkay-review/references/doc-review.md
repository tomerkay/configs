# Doc review

A doc review judges a change to docs, files that instruct or document and
run nothing, markdown or plain text alike - a `CLAUDE.md`, a README, a
design doc, a `SKILL.md`, a skill's reference - on a branch or staged for
one.

**It is the CR with one cut, and nothing added**: everything
`code-review.md` and the three files that complete it,
`code-review-grading.md`, `code-review-todo.md` and
`code-review-cases.md`, give, but for every
section "The CR's sections" in `code-review.md` tags *judges running
code*, and the rules that judge only code - `clean-code.md`, `tests.md`
and `security.md`, which a doc review does not read. Every other section, the
doc checks of "Docs in the change" in `code-review-grading.md` and the
Summary with its section calls included, is written as those four files
give it, so a section the CR gains or loses is gained or lost here too.

## Docs only, or it is a CR

**A doc review is for a change that touches docs alone** - markdown,
plain text, any file that instructs or documents and runs nothing. A
change that touches anything that runs - code, a script, a hook, a config
or settings file, a `SKILL.md` frontmatter line that registers a hook or a
tool - gets a CR, whole: one change gets one review, the heavier one, so
code never passes under a doc review. A doc review is written when I ask
for one by that name, or when a repo's own procedure names it; a CR I ask
for is a CR, whatever the branch holds.

## Its title and its findings

**Its title names the repo and the branch**, `# Repo <repo> branch
<branch> doc review`, the repo named as `code-review.md` names it in a CR's
title. A staged diff stands in for its commit. Its findings come from the
doc checks and the commit checks of `code-review-grading.md` and
`code-review.md`, since the
rules the cut leaves out are not read.
