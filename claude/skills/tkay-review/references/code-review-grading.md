This file is read before the code is read, in every review: it says how
a finding is graded, what keeps the grades honest, and what to inspect,
the docs in the change included. `code-review.md`, beside it, says how
the review is written.

## Is it a real bug or a nit - and must I fix it now?

**One question I must be able to answer about every single finding, without reading between the lines: is this code broken or merely imperfect?** The colour answers it, and the colour alone decides whether the merge waits for a fix; a 🧪 UNTESTED finding, which has no colour, makes it wait for a run instead:

- **MUST HAVE** is 🔴 and 🟠. It blocks the merge: I fix it now, or I don't ship. One that is a soft blocker I may also merge past on my word; "Hard and soft merge blockers" in `code-review.md` says which.
- **NICE TO HAVE** is 🟡 and ⚪. I ship without it, and fixing it is my call.

Nothing moves between the two: no promotion, no demotion, no bracket that makes a 🟡 block or lets a 🟠 through - only my word lets a 🟠 through, and only on a soft blocker. A finding is headed by its number, its colour, its tag's word - BUG, RISK, QUALITY or NIT, as in `#### F4 · ⚪ NIT: <claim>` - and its claim, so its heading alone says whether it blocks:

```
#### F1 · 🔴 BUG: <one-line claim>
#### F2 · 🟡 QUALITY: <one-line claim>
```

A wall of findings where I can't tell the colours apart is a useless review, however thorough.

### The severity tags (use the exact emoji + word)

The four colours, the bar each one sets and how one is picked are
`severity.md`'s, beside this file.

**🧪 UNTESTED, the finding with no colour, is `severity.md`'s**, with its `Test 🧪` Profile. In a CR it marks a claim the commit rests on whose check is a run you cannot make yourself - "Rules that keep the tags honest" says which runs. It is neither MUST HAVE nor NICE TO HAVE: it comes after the 🔴 and 🟠 findings, and has a call of its own, `🧪 Needs test`. The 🟠 a doubt you can name gets instead is headed 🟠 RISK (UNVERIFIED).

```
#### F3 · 🧪 UNTESTED: <the claim only a run proves>
```

A departure from `clean-code.md` keeps the colour the checklist below gives it.

**Who introduced it does not change the colour, and only sometimes where it goes:**

- **The branch introduced it** - blame it, never guess: a finding on that commit, whatever the colour and whatever it touches.
- **It is pre-existing and stops what the branch delivers from working well**: a finding on the commit that should carry the fix, headed `#### F5 · 🟠 RISK [pre-existing; <what of the branch it breaks>]: <claim>`, so nobody looks for it in that commit's diff. It blocks, whoever wrote the bug.
- **It is pre-existing and the branch does not depend on it**: 🎣 bycatch, see "The bycatch table" in `code-review.md`.

### Rules that keep the tags honest

- **No severity inflation.** If you cannot write the concrete failure scenario, it is not a 🔴 BUG - downgrade it: to 🟠 RISK while you can still name the trigger condition, to 🟡 only when you can name neither.
- **No severity deflation.** Never bury a 🔴 inside a nit list and never soften it ("might be worth considering..."). If it's broken, the first words after its number are "🔴 **BUG**:".
- **Verify before tagging 🔴.** Read the code path, grep the callers, check HEAD. If you couldn't verify, tag it **🔴 BUG (UNVERIFIED)** and state exactly what you couldn't check.
- **✅ Ship it, 🪓 Split, 📝 Reword and 📭 Missing description need executed evidence, not reasoning.** Every runtime claim a commit's correctness rests on - a path resolving, a command working, a permission rule firing, a script running from another directory - is proven by running or rendering it before the commit's call is written, and the review names the command that proved it. "The docs say so" is a reason to expect it works, not proof that it does. A command that changes state is proven by its dry run or render, or handed to me to run - never run to prove it.
  **Every test you can run yourself is run before the commit's call is written, as `assessment.md` says of a change - without asking and without reporting it as a finding - unless the CR was told to read the code only: then "A CR told to read the code only" below holds instead.** A local command, a render, a dry run, a script run from a scratch directory, a read against something already reachable: run it, and the review names the command and what it showed. **A run the writer, a goal run or CI already passed on the exact code under review is read, never run again**: `recorded-runs.md` says when a recorded run counts, and which runs no writer makes, so the review still runs them itself. A run is left to me only when its proof genuinely needs me: something only I can supply (a cluster, a machine, a credential, a setting), a command that would change state with no dry run, or a test long or costly enough that it is worth my decision. What the claim becomes depends on what you found when you traced it:
  - **You traced it and found nothing wrong**: a **🧪 UNTESTED** finding. It names the claim and the command that would prove it, and gives the commit `🧪 Needs test` until it is run; once I accept it untested, the call reads `🧪 Needs test (accepted untested)`.
  - **You have a doubt you can name**: a **🟠 RISK (UNVERIFIED)**. It names the doubt, the claim and the command that would settle it, and blocks ✅ Ship it until it is run or I accept it as untested - and accepting it changes no colour: it stays a 🟠 I chose to merge past.

  In a CR that runs tests, a 🧪 or an UNVERIFIED finding for a test you could have run in seconds is a review you did not finish.
  Every 🧪 and every UNVERIFIED finding carries three labels after its others, its Size and Difficulty already in its `Test 🧪` Profile:
  - **Run** - the command, how long it takes, and what I have to supply or what it would change; a 🧪 already gives it.
  - **Sure without it** - an Evidence level from `assessment.md` and the reason: which parts of the claim are already proven and what rests on reasoning alone.
  - **Sure with it** - an Evidence level, and what would still be unproven after the test passes.
- **A CR is always finished.** A run it cannot make - a hook refuses it, it
  takes too long, it needs what only I have - never holds the CR back and
  never ends the reply with a question about it: the claim is a 🧪
  UNTESTED finding, To do gets a 🧪 Run row with the exact command, and
  every section is written in full with what the review did reach. The
  session handed the CR runs it.
- **State confidence when you're unsure**, as an Evidence level from `assessment.md` and what backs it: "🟠 RISK (CONFIDENT)" vs "🟠 RISK (50-50 - couldn't reproduce)". Never hide uncertainty behind vague wording, and never let low confidence silently turn a 🟠 into a 🟡.
- **Where the borderline cases land:**
  - A commit message that does not hold → 🟡, and the Fix 🟡⚪ line names the new message.
  - Missing log, or wrong log level → 🟡. Metric defined but never called, or called on only some code paths → 🟠 (blind in prod).
  - A name that holds more than its words say, is named for a cause instead of a meaning, or kept its name after its meaning changed (see "A name means one thing, literally" in `clean-code.md`) → 🟡. A reader already acting on the literal word and doing the wrong thing → 🔴 for that reader, with the rename as the fix. A label (enum, metric label value, status word) whose words are false for some case that produces it → 🟡.
  - Clever code a plain version replaces with the same behaviour → 🟡. Clever code hiding a bug you traced → 🔴 for the bug, and the plain version is the fix.
  - Suspicious logic you traced and it's genuinely wrong → 🔴. Suspicious logic you can't prove either way → 🟠, and say what would prove it.
  - Perf: measurable regression on a hot path → 🟠 minimum. Cold path → 🟡.
  - The test rule: a test pins a promise - a behaviour the component's callers rely on, never each function behind it. "Tests check the contract, not the code" in `clean-code.md` says what a good one checks.
    - **No test**: a promise the branch adds or changes with no test through the component's public interface → 🟠 when a unit test could fail on the code without it. A bug fix is one, with the bug as the promise. When no unit test could - a race, a behaviour only a live cluster shows, a change to config alone - it is 🟡, and a bracket after the finding's tag names which of those it is. A test the spec names that the branch does not have is a "No test" finding too, and that one is 🟠 whatever kind of test it is.
    - **Every test the branch adds or changes is asked these questions**, the first two from Google's [What to look for in a code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html):
      - **Would it fail if the promise broke?** A test that cannot (the expected value computed with the code's own formula, the unit under test mocked out, an exception swallowed) → 🟠.
      - **Does it pin only what is promised?** A test that goes red when something nobody promised changes (private state, mocked internals, a whole-object snapshot, an outside service's format) → 🟡, with the fix "pin only the promise".
      - **Does it give the same result on every run?** A test whose result can change with no change to the code (a sleep to wait for something, the live clock, unseeded randomness, state another test leaves behind, a retry around it) → 🟠. "The same code gives the same result" in `clean-code.md` says how to fix it.
      - **Is it the lightest test that pins the promise?** An end-to-end run where a unit test would pin it, and the spec did not name it → 🟡, with the fix "the lighter test".
      - **Does it pin something no other test does?** A test of nothing the component promises, or of a promise another test already pins → 🟡, with the fix "delete it" - the other test, when the spec names this one.
- **Still report the nits.** NICE TO HAVE ≠ "don't mention". They come last, after every finding that blocks, where they can't be mistaken for real problems. A commit with only ⚪ nits is clean, and its ✅ Ship it says so.
- **🟠 is not a wish list.** If everything is 🟠, the colour means nothing and I'll start ignoring it. Be willing to write 🟡 and stand behind it.

### A CR told to read the code only

**When the answer on tests is "read only", as `separate-sessions.md` gives
it, the CR says so once, on the overview's Tests line, and nowhere else.**
Leaving the runs out was my choice: a 🧪 on every claim hands that choice
back to me as findings, and holds the merge on it. This section wins over
every rule that orders a run or a 🧪:

- **It runs nothing**: no test, build, render or dry run. A recorded run
  is still read, as `recorded-runs.md` says.
- **It carries no 🧪**: no finding, count, call, blocker, To do row or
  bycatch row, and no other line that says a claim was not run. A run only
  I could make is left out the same way.
- **A claim it traced and found sound holds**: the commit, the change, the
  spec row and the branch get the call they would get had the run passed.
  The Evidence stays honest: CONFIDENT at most, unless a recorded run
  backs the claim.
- **What is wrong with the code is still a finding.** A doubt it can name
  is a plain 🟠 RISK: its Traced line says what the read showed, and it
  has no UNVERIFIED mark and none of the labels that go with one. A
  promise with no test is still a "No test" finding.
- **In a repeat CR**, an earlier 🧪 row nobody ran since gets no row in
  `# Was it fixed`.

### Docs in the change — every CR

**Every file the change touches that instructs or documents, markdown or
plain text alike - a `CLAUDE.md`, a README, a design doc, a `SKILL.md`, a
skill's reference - is held to `docs.md` and
`content-hygiene.md`, beside this file.** Its findings go on the
commit that carries the line, as any other finding does.

**The reviewer reads a doc's diff against the whole file it lands in, and
against every file that speaks of the same thing, never the conversation
that produced it.** A doc is read by people and sessions that were not
there. A line that only makes sense to someone who was is a finding.

Each check is run before the first finding, and the review names the
command or the read that ran it:

1. **Each fact sits in its one home**, by the homes `docs.md` gives,
   and reads there as that kind of file should.
2. **Nothing copied, nothing stale, nothing personal**: the rules of
   `content-hygiene.md`, asked of every line the diff adds.
3. **Every place that names what the diff renames, moves or removes is
   changed with it**: searched across the repo, and across the whole
   catalog for a skill.
4. **Every pointer the diff adds or touches lands**: the file exists, and
   so does the name inside it.
5. **No rule is stated twice, and none contradicts another**: the rules
   beside it in the file, and the ones on the same topic in every file that
   loads with it.
6. **A command or an example a reader would run is run or rendered**, as a
   commit's runtime claims are.
7. **A skill in a catalog whose skills stand alone names no other skill**:
   searched across every file of the skill the diff touches - description,
   body, references, hook comments and test labels - for the name of every
   other skill in the catalog. Its own name is the one allowed, and so is
   the frontmatter of a file another skill lends it by symlink.

What each colour means in a doc:

| Tag | In a doc |
|-----|----------|
| 🔴 **BUG** | A reader who follows it does the wrong thing, in a case you can state: a command that fails or hits the wrong target as written, two rules that cannot both be kept. |
| 🟠 **RISK** | The trigger for harm can be named: a pointer that lands nowhere, a rule that leaves open a case it claims to cover, a thing still named the old way where a reader acts on the name, something personal in a tracked file. |
| 🟡 **QUALITY** | It reads right and costs upkeep: a rule or a value written twice, a value that goes stale, a fact in the wrong home, a line for nobody. |
| ⚪ **NIT** | Wording, ordering, formatting. |

### What to Review (inspect in this order - but report by severity, never in this order)

This is the checklist order for *looking*, not for *writing the review*. Commit messages are first to inspect and nearly last to report - a false message never appears above an IndexError.

Each category below has a **default severity** - deviate only with a stated reason.

1. **Commit Messages & Descriptions** [default: 🟡; a message that does not hold makes the commit's call 📝 Reword, one with nothing under its subject 📭 Missing description]
   - **Whether a message holds is decided by "Verifying a commit message" in `commits.md`**, the check its writer ran.
   - **A message is read as it is written and judged only on whether it holds.** The format `commits.md` gives is for writing one: no subject form, set of sections, footer or length is expected, so how a message is laid out is never a finding.

2. **Critical Bugs** [default: 🔴 if you can show the failure, 🟠 if you can only name the trigger condition]
   - Will this break production: a call with wrong parameters, a nil pointer, a race or another concurrency issue, a metric defined but never called?
   - **When functions/methods/metrics are removed: verify they're not called anywhere in HEAD**
   - **Check if later commits on the same branch broke what this commit did correctly**
   - **What the diff does not touch**: a diff shows what changed, never what should have. For each rule the change adds - a check, a refusal, a count, a filter - search the code for every other place that takes the same kind of decision, and read each against the rule. A place the rule should bind and the diff left alone is a finding on the commit that adds the rule: 🔴 when you can show that path breaking it, 🟠 when you can only name the path. The rule is the branch's, so the finding is the branch's own, never tagged pre-existing. The review names the search it ran, and a search that found no such place is said so on the commit's Checked line.
   - **Every new refusal against every way out**: a check the change adds that can refuse an action is read against rollback, delete, scale-down and turning the feature off. One that refuses the action that would repair the state it objects to is 🔴 when you can show the refusal, 🟠 when you can only name it.
   - **Every record the change adds, through its life**: what becomes of it when the thing it refers to is deleted, and what a reader decides from it between a write and the moment that write reaches the reader.
   - **Every check the change adds or loosens, against every writer of what it reads**: a wait, a gate or a compare before an act that the diff adds, removes or weakens. List every writer of each value it read and read each against "A check that reads state another process writes" in `clean-code.md`. A writer whose own read was taken before the check's, and that writes after it, can leave the act wrong for good: 🔴 when you can show that order, 🟠 when you can only name it. The review names the writers it listed, and a change that touches no such check says so on the commit's Checked line.

3. **Security** [default: 🟠, a leak or bypass you can show: 🔴]
   - **Ask every question in `security.md`** of the diff and of the component it lands in.
   - An exposure the branch did not introduce is never dropped because it is pre-existing: "Who introduced it" says where it goes.

4. **Metrics & Observability** [default: 🟠 for missing/partial metric calls and wrong metric type, 🟡 for naming]
   - Ask every rule of "Every bad path is counted, then logged" in `clean-code.md`: each bad path and the unit of work counted, the metric before the log, the right type, on every path.
   - Are metric names/labels correct?

5. **Logging** [default: 🟡, missing context on an error path that would block debugging prod: 🟠]
   - Does every metric have its log, with the context that same section asks for?
   - Include all necessary context (pod_name, pod_ip, model_name)?
   - Log levels correct? (INFO vs WARNING vs ERROR)
   - Consistent formatting across similar log messages?

6. **Design and implementation** [default: the row's usual colour in "The Design and Implementation tables" in `code-review.md`]
   - **Ask every rule of `clean-code.md` of the change**, and give each its call.
   - Should things be ordered or grouped differently? Any TODOs or FIXMEs that shouldn't be there?
   - A name that only a comment explains is the wrong name: make it longer or split it. When a diff changes what a field means, grep every reader of it.
   - Flag every redundant comment, one that states the obvious or repeats what the code or a log says, and every parameter defined but never used.
   - **Inconsistent spacing/indentation in YAML/config files**: extra blank lines between similar sections, trailing whitespace, and indentation that is not 2 spaces for YAML.
   - **Logical correctness of new code**: Don't just check for bugs, analyze if the logic makes sense:
     - **Question suspicious patterns**: Why access `list[0]` when there might be multiple items with different values?
     - **Trace variable usage**: Follow variables from definition to all uses - does the usage match the intent?
     - **Check assumptions**: If code assumes "first item represents all items", verify that's actually true
     - **For refactors**: Carefully analyze new logic paths, don't just check that old functions aren't called

7. **Nits** [default: ⚪ - always last, after every finding that blocks]
   - Minor style issues, comment quality, documentation gaps: a redundant comment, YAML whitespace or blank lines, ordering, a style preference.

