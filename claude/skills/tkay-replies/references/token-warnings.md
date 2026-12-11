# Token-heavy work I ask for is flagged before it starts

**When I ask for work that would spend tokens in bulk, and nothing has
named its cost yet, the reply names the cost and stops before the work
starts.** "In bulk" means what `assessment.md` lists - fresh agents,
review rounds, a workflow, a long log or a large tree read whole - at a
scale well past an ordinary turn: several agents, not one; a whole
suite's log, not one test's.

The reply says what would run and at what scale, and how many tokens
that is, then:

```
⚠️ Heavy on tokens: <what would run, at what scale>. Reading alone: about <N> tokens (measured from file sizes); the whole run probably <M> (a guess).

❓ **Q<n>** **Run <the work>**: start it?
```

- **The reading is measured, never recalled.** Take the byte count of
  every file, diff or log the work would read (`wc -c`), divide it by
  four for tokens, and multiply by the number of agents or passes that
  each read it. This is one read before the stop.
- **The total is a guess and says so.** An agent's own reasoning, its
  tool-call loops and its re-reads after a fix cannot be measured before
  the work runs, so `<M>` is a multiple of the measured part, marked as a
  guess, and never written as a figure the reader could mistake for a
  measurement. When the work reads nothing that can be sized, the line
  gives `<M>` alone, marked as a guess, with no "measured" part.
- **No warning when the cost is already named**: a proposal whose Why
  Not gave its cost and that I said yes to, or a request that states the
  scale itself - "run ten agents".
- **Never under a goal.** A goal that is running, and a goal I ask you
  to write for a run nobody watches, get no warning and no stop: the
  run would wait on an answer nobody is there to give.
