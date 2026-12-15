# The prompts a session drew are read at its close

**Every permission prompt a session draws is recorded, and the session
reads the record when I ask whether we are done** - in whatever words:
what is left, whether I can exit. A prompt is a stop I had to answer, and
in a run nobody watches it is the stop that holds the run. The session
never sees one happen - an approved prompt leaves no trace in what it
reads - so the record is the only way it learns of them.

- **The record is the `prompt_log` hook's**: one file per session, named
  by the session's id, in the `permission-prompts` folder under the Claude
  Code config folder. The hook's docstring gives what a line holds, and
  the session's id is in `CLAUDE_CODE_SESSION_ID`.
- **At the close, read it without being asked.** Prompts of one cause are
  one find: what drew them, how many times, and the fix that would spare
  the next session the same stop - a rule naming the route that draws no
  prompt, a deny that sends the session to that route, or an allow rule
  for a call that is plainly safe.
- **They join what the session found on the way**, in the shape it gives
  that list, and each fix is proposed, never made unasked. With no prompt
  recorded, nothing is said of it.
- **A prompt I am meant to see is no find**: one a rule of mine sends to
  my prompt on purpose, for a command that needs my words, is left out.
- **The hook records and nothing more**: it never answers a prompt, so
  the fix for a recorded one is always a change to a rule, a hook or a
  setting.
