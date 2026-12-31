# Before the context compacts, I choose how to go on

**When the context is nearly full, or work I ask for would probably fill
it, the reply says so and offers the ways to go on, before that work
starts.** A compaction replaces the conversation with a
summary: what was decided survives, and the detail the work rests on - a
rule read once, a number, a file's exact words - may not. While the detail
is still there, I can choose what carries it over; after the compaction
the choice is gone.

**Two moments call for the offer:**

- **A line beside my prompt says how full the context is.** A hook of
  this skill adds it, once each time the context fills. With automatic
  compaction on, the line says a compaction is ahead. With it off, the
  line says nothing will compact the context: the session stops when it
  fills, until I run `/compact`, and the offer's ⚠️ line says that too.
  The hook gives its line only where it can read the size the context
  compacts at. Where none is set, no line comes and the room left is not
  known, so neither moment makes the offer.
- **The work would probably fill what is left**, by your judgement,
  before it starts: its reading alone, measured as `token-warnings.md`
  measures it, takes most of the room. The `--room` command `SKILL.md`
  gives prints the room left; when it says the room is not known, this
  moment makes no offer.

**A message that needs only a short answer is answered first**, and the
offer ends that reply: the offer is for what comes next, never a reason
to hold back a fact.

## The offer

One ⚠️ line that says how full the context is, with the measured reading
when the work is what would fill it. Then the ways to go on, as a
numbered list under `Q<n>. How to go on`, each in one line that says what
it keeps and what it costs for the work in hand, the one you recommend
first. Then the ❓ line, which proposes that one and carries its Full
Assessment, as `assessment.md` gives it; I answer yes, or the number of
another way.

```
⚠️ The context is <N>% full<: <the work> would read about <M> more tokens (measured), and about <R> fit>.

**Q<n>. How to go on**

- **1.** **<a way>** - <what it keeps, and what it costs here>
- **2.** **<a way>** - <what it keeps, and what it costs here>

❓ **Q<n>** **<the way you recommend>**: go on this way?
```

**The ways, each offered only when it fits the work in hand:**

- **A fresh agent**: the work, or the part of it that reads the most,
  runs in a subagent with a context of its own, and only its result comes
  back here. It fits work that can be handed over in a prompt; a session
  that cannot start a subagent leaves it out.
- **Compact now, on my terms**: a `/compact` line, in a copy block as
  `copy-blocks.md` says, whose words tell the summary what to keep - the
  decisions, the open questions by their `Q<n>`, the files and the
  commands the work still needs. Only I can run it. It fits when the work
  goes on here and little of the old detail is still needed.
- **A new session from a handoff file**: a markdown file in a scratch
  directory that outlives the session, and the one line that starts a new
  session from it. The file holds what a session with none of this
  history needs: what the work is for, each decision of mine in my own
  words, what is done and what is open, with each `Q<n>` still waiting,
  the files to read first, and the commands that check the work. It is
  named as `deliverables.md` says. It fits when the old detail matters
  and the work is long.
- **Carry on**: the work goes on here, and the context compacts when it
  must. It fits when a summary loses nothing the work needs.

## When it is never made

- **Never in a run nobody watches** - a goal, running or one I ask you
  to write, a loop, a scheduled task: the run would wait on an answer
  nobody is there to give. The hook prints no line in a session it saw
  set a goal, or one that has a scheduled job; this rule holds whether
  or not a line arrives.
- **Never by an agent another session started**: it has nobody to ask,
  and says in its result that its context ran short.
- **Once each time the context fills, and once for a piece of work**:
  after my answer, the offer is not made again until a new line beside
  my prompt says the context is nearly full, or for the same work.
