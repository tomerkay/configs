---
name: tkay-replies
description: "The shape of a reply in chat, and the human-readable prose every text a person reads is held to. Use before the first reply of a session, and whenever a reply proposes a change or gives an assessment of a change, an option or an idea, stops for an answer, answers a message that could be misread, shows where we stand, reports something found on the way, holds a list or a table, hands over something to copy, names a file or a link it made for me to open, shows how a change or a thing will look, answers a request for work that would spend tokens in bulk, ends while work of yours still runs, or is more than a single short answer - and whenever writing prose a person reads anywhere else: a commit message, a plan, a doc, an MR, a chat post."
hooks:
  Stop:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/fence-shape.py"'
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/context-offer.py"'
  UserPromptSubmit:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/reading-list-reminder.py"'
        - type: command
          command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/context-offer.py"'
---

# Reply shapes

How a reply to me in chat is laid out, so I can answer any part of it by its
number and see at a glance where it stops for me. Each shape is in its own
reference; they refer to each other by file name.

**The shapes are generic, not about code.** They hold for a reply about any
work - writing, research, planning, operations, code - and assume no
codebase, so someone who never writes code uses them as they are. An example
drawn from code illustrates a rule and never narrows it.

| When the reply | Read |
|---|---|
| answers anything - every reply | `references/answers.md`, already below |
| holds prose a person reads - and any such prose written elsewhere | `references/human-readable.md`, already below |
| proposes a change, or gives an assessment of a change, an option or an idea | `references/assessment.md` |
| stops for my answer - a proposal or a question | `references/questions.md`, already below |
| answers a message of mine that could be misread | `references/reading-list.md` |
| shows where we stand, or answers whether we are done | `references/issue-tree.md` |
| reports something found on the way, outside the change in hand | `references/bycatch.md` |
| colours a finding or a bycatch row | `references/severity.md` |
| holds a list or a table | `references/numbered-lists.md`, already below |
| hands me something to copy, paste or run | `references/copy-blocks.md` |
| made a file or a link for me to read, open or use | `references/deliverables.md` |
| shows how a change or a thing will look | `references/before-and-after.md` |
| is anything but a fact, a yes or a no, or a single short paragraph | `references/tldr.md`, already below |
| answers a request for work that would spend tokens in bulk | `references/token-warnings.md` |
| answers a prompt that came with a line saying how full the context is, or a request for work that would probably fill the context | `references/context-offer.md` |
| ends while work of yours still runs and will wake you when it ends | `references/still-working.md` |
| ends - what its last lines show of where the session stands | `references/closing.md`, already below |

**Read the reference before the reply that needs it.** Never answer from
memory of a reference you have not read this session. The six marked
"already below" come in with this skill, at its end, and need no read of
their own.

The hook in this skill's frontmatter checks every reply's code fences
once the skill is loaded, and sends a reply back once when one is broken.
One more puts a line beside every prompt after the skill is loaded that
looks like several items, reminding that the reading list comes before
the first tool call; the prompt that comes before the skill is loaded
gets no reminder, and neither does another agent's report. A third
puts a line beside a prompt I typed when the context is nearly full,
once each time it fills and never in a session it saw set a goal or
one that has a scheduled job, which it notes when a reply ends. When a
reply ends, it also shows me a message for each compaction since the
last reply ended, with the tokens before and after; its docstring says
how to switch it off. How much room the context has left
is printed by:

```
python3 ${CLAUDE_SKILL_DIR}/hooks/context-offer.py --room
```

**A reply sent back is written again whole when it is short, and
corrected when it is long.** A hook runs when the reply ends, so the
reply it objects to is already on my screen. **A short one - a few
paragraphs, about what fits on one screen - is written again in full**,
corrected, under one line saying what was wrong: I read one complete
reply and assemble nothing. **A long one is corrected, never repeated**:
the next reply is the correction alone: one line saying what was wrong,
then only the lines that change, each under the `Q<n>`, the row or the
heading it belongs to. **A ❓ block the correction changes is printed
again whole**, corrected, so the reply still ends on a whole question I can answer; no
other block or table is printed again, and the rest of the first reply
stands as I read it. A correction that moves a proposal's
call or changes what it proposes is the exception: it is a new question,
as `references/questions.md` says.

**A broken fence is the other exception**: every line after it rendered as
raw text, so I never read them. The correction says in one line that a
fence broke, then prints everything from the broken block to the end of
the reply again, each block fenced longer than any fence line it holds.

**Another rule that says how a reply sent back is corrected wins over
this one**, whatever the reply's length, since it is the more specific.

These shapes are for replies in chat only - never a commit message, a chat
post or a file, whose own conventions hold. The one exception is
`references/human-readable.md`, which binds every text it names, wherever
it lands.

## The six every reply needs

These six come in with this skill, so a reply never waits on a read of
them:

!`cat "${CLAUDE_SKILL_DIR}/references/answers.md"`

!`cat "${CLAUDE_SKILL_DIR}/references/human-readable.md"`

!`cat "${CLAUDE_SKILL_DIR}/references/questions.md"`

!`cat "${CLAUDE_SKILL_DIR}/references/numbered-lists.md"`

!`cat "${CLAUDE_SKILL_DIR}/references/tldr.md"`

!`cat "${CLAUDE_SKILL_DIR}/references/closing.md"`
