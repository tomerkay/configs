# Clean code: the rules and the worked examples behind them

These rules apply to every line of code, chart, dashboard or config written for
me. Read this file before writing code, before the first finding of a code
review, and again whenever you are unsure whether a specific comment,
mechanism, default or config key is acceptable.

The file runs from design down to single lines: Responsibilities first, then
the rules a structure keeps, then the rules that hold at both levels, then
the rules for lines.

---

# Responsibilities

**A change states four things for each new responsibility it adds, before
any code rests on them** - the class, responsibilities and collaborators of
a [CRC card](https://en.wikipedia.org/wiki/Class-responsibility-collaboration_card),
with one writer for each piece of state and the rules the design breaks:

- **Owner** - which module, type or service holds it, and why there: a
  place the reader knows. A job split across two owners, or given to one
  that already has an unrelated job, is settled here, never left for
  whoever writes the code.
- **State** - where each new piece of state lives, and who alone writes
  it.
- **Interface** - what each piece asks of the others: what a caller must
  know, and nothing more.
- **Departures** - each rule below the design breaks, with the simpler
  design it was weighed against and why that one loses; "none" when it
  breaks none.

**An obvious change gets one sentence, not four fields**: when the owner is
already there, nothing new is kept and no rule is broken, it says exactly
that and stops.

**They are held against the rules below before anything rests on them**,
since a design mistake found in the diff is paid for twice.

**Responsibilities sit under an architecture and never pick one.** How one
worker stays the active one, how two services stay in step - a choice
between known architectures is made first, and the responsibilities are
assigned within the one chosen.

---

# One reason to change: single responsibility (SRP)

The mirror of "One source of truth": what changes together lives in one place,
and what changes for different reasons lives apart.

- **One reason to change per function, class or module.** Code that changes for
  different reasons - the wire format and the retry policy, the parse and the
  business rule - lives apart. A boolean parameter that switches what a
  function does is two functions.
- **Not "make it small".** Splitting a function that changes for one reason
  into five that always change together adds indirection and nothing else.
- **Related code is grouped together.** Whatever changes for the same reason
  sits side by side, in the order a reader needs it.
- **No spaghetti.** One request is followed from entry to exit without
  doubling back, and every input to a step is visible where the step is
  called. What hides the path is spaghetti: a flag set in one place and
  read in another, a value carried through shared mutable state instead of
  a parameter or a return, an exception thrown to escape a loop, a module
  importing the module that imports it, branches nested so deep that the
  condition that led here is off the screen. Untangle it - pass the value,
  return early, put the two halves side by side - rather than explain the
  route in a comment.

---

# A small interface, a lot behind it

**A module is worth what it hides.** Its interface is everything a caller
must know to use it right: the signatures, and also the order of the calls,
the errors, the config it needs and what it leaves behind when it fails. The
smaller that is against what the module does, the more each caller gets for
what it learns, and the fewer callers a change inside it reaches - the deep
module of John Ousterhout's
[A Philosophy of Software Design](https://web.stanford.edu/~ouster/cgi-bin/aposd.php).

- **A decision the module can make is made inside it, once.** Handed out as
  a parameter, a flag or a required order of calls, it is made again by
  every caller, and one of them gets it wrong.
- **Nothing of the inside shows in the interface.** A return type of the
  library underneath, a field callers reach through, an error only this
  storage could raise: each ties every caller to a choice the module was
  there to hide, and changing that choice then means changing them all.
- **A pass-through is not a module.** A layer whose methods only forward to
  the next one, or a wrapper that only renames, gives the caller an
  interface to learn and nothing for it. The test is to delete it: when
  neither the callers nor their tests get harder to write, it goes.
- **Depth is shaped for the callers that exist.** It is how a module the
  change already needs is cut, never a reason to add one: an interface with
  one implementation, or a helper for a caller that might come, is still
  "Over-engineering".

```python
# ❌ every caller knows the order, and what to undo when a step fails
conn = pool.acquire()
conn.begin()
try:
    conn.execute(query)
    conn.commit()
except Exception:
    conn.rollback()
    raise
finally:
    pool.release(conn)

# ✅ one call; the order and the cleanup live behind it
store.run_in_transaction(query)
```

---

# SOLID vs fragile

**Before writing a line, ask what one small change elsewhere does to it.**
Fragility is one of the design smells Robert C. Martin named next to the
SOLID principles: a change in one place breaks something in another, often
somewhere nobody connected to it. It comes in two forms, and the second is
the one that reaches production:

- **Loud fragility: the change breaks something far from it.** A rename
  that fails a test in another package, a new field that breaks a parser
  three services away, one caller's timeout tweaked and another caller's
  retry tripped. The break is visible, but it lands where nobody was
  looking, and whoever made the change could not see it coming. The fix
  cuts the coupling: the value read from one place, the behaviour behind
  one interface, the dependency pointing one way. "One reason to change"
  keeps the blast radius of a change to the one place that changes for
  that reason.
- **Silent fragility: the change leaves something standing and false.** A
  copied value, a count, a path, a line number, a "currently", an example
  that mirrors the real config, a values file for a chart another repo
  owns. Nothing breaks and nothing tells the reader; the line goes on
  reading as true. The fix names the owner or derives from it, and when
  neither is possible, writes the trigger next to the line, so the reader
  knows what to re-check and when.

**A solid line answers the same question with nothing to fix:** the change
cannot reach it, or the line follows it, or it breaks loudly at the point
of the change - a `required` key, a lookup by name, a test that calls the
real thing. Loud at the change is solid; loud far away is fragile.

The test, for a value, a rule, a comment, a line of logic or a module
boundary: name the change elsewhere that would affect it, then say what
happens. Nothing, it follows, or it breaks where the change is made:
solid. It breaks somewhere else, or it stays and lies: fragile, and it is
rewritten before it is written.

**A path is fragile to where it is run from.** A path relative to the
current directory holds only for a script always run from its own repo;
one run from anywhere builds its paths from its own location.

---

# One result, all or nothing

**A step that returns one result never leaves half of it done.** Two
writes behind one result - two tables, a row and a cluster object, a row
and a message - either commit together or are not one step. A caller that
gets an error cannot tell which half landed, and every reader in between
sees a state nobody meant to write.

Ask of every pair of writes behind one result, in this order:

- **Must they be true together?** When not, split them: each its own step,
  its own error, its own counter, so one failing neither undoes nor blocks
  the other.
- **Same store?** Then one transaction, and nothing outside the store
  inside it - no HTTP call, no cluster write, no message, no counter, no
  log line. A rollback undoes the transaction's own writes, never a call
  made from inside it.
- **Different systems?** No transaction spans them, so one request never
  writes both. Record the intent in one atomic write and let an idempotent
  loop carry out the other side until it matches - the [reconcile
  loop](https://kubernetes.io/docs/concepts/architecture/controller/)
  Kubernetes is built on, or a [transactional
  outbox](https://microservices.io/patterns/data/transactional-outbox.html)
  for a message. A crash then leaves a pending record the loop picks up,
  never an effect nobody recorded.
- **A rollback is the last resort, not the plan.** Undoing the first write
  when the second fails - by hand or as a
  [saga](https://microservices.io/patterns/data/saga.html)'s compensation -
  can itself fail, and the half state was visible until it ran. Design so
  no step needs undoing; when one truly does, raise it with me.

**Read before you write, and keep the read a step of its own where the step
is retried.** A write that first reads whether its work is already done -
the row settled, the object at the wanted spec - finds a repeat and skips
it. The read alone is not the guard: two callers can both read "not done",
so the write carries its own condition (`WHERE status = 'pending'`, a
create that fails on an existing key) and the read only saves the attempt.
Where something re-runs a failed step - a workflow engine, a queue that
redelivers, a reconcile loop - the read and the write are separate steps,
so a failed read retries alone and never re-runs a write. Temporal re-runs
a whole Activity when any step in it fails, and suggests splitting it so
only the failed step retries, at the cost of a longer event history
([error handling](https://docs.temporal.io/develop/python/best-practices/error-handling),
[Activities](https://docs.temporal.io/activities)).

In a review, a function that makes two writes to two places and returns
one error is a finding.

**Worked example.** The verdict loop under "Every bad path is counted,
then logged" settled verdicts and filed new requests in one transaction.
A verdict is settled whether or not the next request files, and filing
reads nothing the settle writes, so a request that failed to file rolled
back verdicts with nothing wrong with them, and the next pass settled them
again:

```go
// ❌ one result for two independent jobs
err := dbh.Transaction(func(tx *gorm.DB) error {
	if err := settleAll(tx, verdicts); err != nil {
		return err
	}
	return fileRequests(tx, requests)
})
```

```go
// ✅ each job commits and fails on its own
settleErr := dbh.Transaction(func(tx *gorm.DB) error { return settleAll(tx, verdicts) })
fileErr := dbh.Transaction(func(tx *gorm.DB) error { return fileRequests(tx, requests) })
return errors.Join(settleErr, fileErr)
```

---

# A check that reads state another process writes

**A check that reads state another process writes, and then acts, is
judged by what can happen between its read and the effect of the act.** A
wait, a gate or a compare before acting holds only when nothing changes
what it read before the act takes effect. Before a change adds, loosens
or removes such a check, list every writer of each value it reads - for a
check that is removed, of each value it used to read - and say for each
what it writes when its own read was taken before the check's: a loop
still finishing a pass it computed from older state is the writer most
often forgotten.

- **The check is sound when every such write leaves the act right**, or
  when a repair comes back for it, as "Self healing" says. A write that
  can leave the act wrong for good means the check may not rest on that
  value, however short the window.
- **A value derived from everything around it is the worse one to rest
  on.** A default, a summary or a count is rewritten whenever any of what
  it is derived from changes, by a writer that never saw the thing the
  check is for. A value that only a pass that saw the thing can write is
  better, and still gets the list: its writer can finish after the act.

The case that taught it: before it installed a service, a deploy waited
until a background job had written that service's own placement setting.
The wait was loosened to go on when the shared default setting already
gave the same placement. A run of the background job that had read the
database before the service existed then rewrote the shared default
after the wait passed, and the service started with the wrong placement,
which nothing changed afterwards.

In a review, a check added, loosened or removed with no such list of its
writers is a finding.

---

# Parse at the boundary

Raw input - a request body, a config file, an API response, an environment
variable - is turned into a typed struct or an enum once, where it enters.
Everything past that point takes the typed value and never re-checks it.

- **A validated value has a type that says so.** A function that checks a
  string and passes the same string on leaves every caller to wonder whether it
  was checked. A function that returns a parsed type answers that for good.
- **This is where defensive code belongs** (see "Where defensive code belongs"
  under YAGNI), and the reason the code inside needs none.
- **A value another program parses is written in a format both sides
  already have a parser for** - JSON, or whatever the two share - never
  one made for the occasion out of separators and positions. A hand-made
  format has no escaping, no way to add a field and no error for a
  malformed value: its reader splits the text and takes whatever comes
  out.

---

# Asyncio

- **Every task has an owner.** The result of `asyncio.create_task` is kept and
  awaited, or held by a `TaskGroup` or a set the owner drains. The event loop
  keeps only a weak reference, so an unreferenced task can be garbage-collected
  mid-execution, and an exception it raised surfaces only as a stray
  "never retrieved" log line, if at all.
- **Nothing blocks the event loop.** A blocking call - sync I/O, a sync HTTP
  client, `time.sleep`, heavy CPU work - stalls every coroutine on the loop.
  Use the async equivalent, or `asyncio.to_thread` for what has none.
- **A value read before an `await` may be stale after it.** Every other task
  on the loop ran in between, so a check and the write it guards sit in one
  stretch with no `await` between them, or the check runs again after the
  `await`. Data handed between tasks is a frozen snapshot - a frozen
  dataclass or a tuple - never a dict another task can change.

```python
# ❌ two tasks pass the check during the await; both fetch, the last write wins
if key not in self.cache:
    value = await fetch(key)
    self.cache[key] = value

# ✅ one in-flight fetch per key, claimed before the await
if key not in self.pending:
    self.pending[key] = asyncio.ensure_future(fetch(key))
value = await self.pending[key]
```

---

# One lock at a time

**A lock taken while another is held is a design smell, whatever the two
guard.** Two locks held at once is the one ingredient a deadlock needs, and
a deadlock is the worst failure a service can have: nothing crashes, nothing
logs, no counter moves, the health check keeps passing, and the process sits
until someone kills it. Nested locking is named in review before the order
is argued safe, because an order is checked by nobody and broken by the next
caller.

- **Nesting says two things that change together got separate locks, or one
  lock guards too much.** State that must change together is one lock
  ("One reason to change"); state that changes apart is two regions, each
  released before the next is taken.
- **A call made under a lock is a nested lock you cannot see.** The callee
  may take its own lock today or after its next change - a callback, a
  logger, a client, another component's method. Under a lock run only the
  reads and writes it guards; I/O, an `await`, a callback or a call into
  another component under it is each a nested lock in waiting. The same rule
  "One result, all or nothing" gives a transaction.
- **A documented lock order is a workaround, not a design.** When two locks
  truly must be held together the split was wrong: one lock, a queue drained
  by the one owner of the state, or an actor that owns it.
- **A reentrant lock hides the smell instead of fixing it.** It lets a
  function take a lock it already holds, so the nesting leaves no trace,
  and the same call from a second thread deadlocks.
- **asyncio is not exempt.** An `asyncio.Lock` held across an `await` that
  takes another deadlocks the loop the same way, with no thread dump to show
  it.
- **A race the design cannot remove is better healed than locked harder.** A
  race between two processes, a process and the cluster, or a writer and a
  reader is out of any lock's reach: another lock narrows the window and
  leaves the bug, and brings the nesting above with it. Make the state
  converge instead: an idempotent write, a reconcile loop that reads the
  truth and repairs the copy, a reader that takes a stale value as a retry.
  The race then costs one repair and never a hang. "Self healing"
  below says what counts as one.
- **Row locks in a database fall outside this section: the database finds
  the deadlock.** It aborts one side with an error instead of hanging, so
  the silent hang this section guards against never happens. One atomic
  statement, or a write that checks a version column, comes before a
  transaction that holds row locks across statements. Where a transaction
  must, keep it short and retry it whole on a deadlock or serialization
  error (SQLSTATE `40001`, and `40P01` in PostgreSQL), counted by reason:
  the retry is the healing above, and locking rows in key order only makes
  it rarer. An in-process lock held around the transaction brings the
  section back, since no detector sees a deadlock that spans the two.

---

# Self healing

**Whatever the code keeps in step with something else - a cache, a status
field, a count, a record in a second store - converges on the truth by
itself, whatever path it takes: any interleaving of the actors, any crash
between two steps, any message lost or repeated.** That is a heal, whether
or not anyone asked for one, and a change that only makes the bad path
rarer is not one. Kubernetes controllers are the model: they are
[level-triggered](https://kubernetes.io/docs/concepts/architecture/controller/),
comparing the desired state with the actual one on every pass instead of
acting on the event that announced a change, so a missed or reordered event
costs one pass and nothing more.

A heal names three things, and is not one until all three hold:

- **The truth it reads**, fresh on every pass: the store, the cluster
  object, the request's own record - never the event, a cached copy or what
  the last pass remembers.
- **The repair**: a step that moves the copy toward the truth and is safe
  run twice, run late, or run by two actors at once - an idempotent write,
  or one whose condition makes the stale actor's write a no-op.
- **What brings the repair back**: a loop or a periodic resync that runs
  until the state is right, and the setting that bounds how long a wrong
  state can last.

**Not a heal, however much it helps**: a sleep or a delay before acting, a
retry that gives up, jitter, a lock or an ordering that narrows the window,
a check before an unconditional write. Each makes the race rarer; the race
still wins sometimes, and nothing comes back to fix what it left.

**The test: pick any interleaving and any crash, then ask what the state is
after the next pass of the repair.** Correct for every one is a heal. Wrong
for any one, until someone notices, is not - and in a review, a change
offered as a heal that only narrows the window is a finding.

---

# Every wait has a bound

**Nothing waits on something outside its own process without a limit.** A
backend that stops answering, a queue that only grows, a retry that never
gives up: each holds a worker, a connection or memory with nothing to free
it, and the process looks alive while it does - the health check passes and
no error is raised. Timeouts come first among the stability patterns of
Nygard's [Release It!](https://pragprog.com/titles/mnee2/release-it-second-edition/).

- **A call across a process boundary has a timeout** - HTTP, gRPC, a
  database, a lock another service holds, a subprocess. A client library's
  default is read, never assumed: many wait forever.
- **A deadline set at the edge is passed down.** A request with five
  seconds left hands each call it makes what remains of them, never a fresh
  timeout of its own, so no inner call outlives its caller - the deadline
  propagation [gRPC builds in](https://grpc.io/docs/guides/deadlines/).
- **A queue has a maximum size, and full has a decided answer**: refuse the
  new item, drop the oldest, or make the sender wait - each counted, as
  "Every bad path is counted, then logged" says. **When the sender is a
  source that drops when full, the answer is the drop that costs least**: a
  whole item refused before the expensive work on it beats a wait that makes
  the source drop its input - in a stream, one lost packet leaves a hole,
  and every item caught in it is thrown away.
- **A loop that drains a source which drops when full does only fixed-cost
  work per item** - a packet capture, a socket buffer, a ring buffer, a
  consumer with a bounded buffer. Work whose cost grows with the item -
  parsing, building, encoding - goes to workers behind a bounded queue, and
  the loop hands off without waiting: a stall there is input lost upstream.
  "Nothing blocks the event loop" under "Asyncio" is the same rule for a
  coroutine loop.
- **A retry has a cap** on its attempts and on its total time, inside the
  caller's deadline.
- **A bound is a knob with a range check and no off**, as "Most knobs have
  no off" under "Knobs" says.

---

# Knobs

**A knob is a value someone will need to change without changing the
code.** The test is who changes it and when, never whether it might
change one day. A value is a knob when any of these holds:

- **It differs between deployments that actually ship** - per model,
  hardware, cluster or environment: a batch size, a memory fraction, a
  replica count, an endpoint, a selector, an image tag.
- **It is tuned against live traffic** - a timeout, a concurrency limit, a
  threshold, an interval, a load-balancing weight: the right number is
  found by watching the service run, not by reading the code.
- **An operator needs it as a lever during an incident**, named by the
  plan or the runbook for that incident - a kill switch, a drain, a weight
  that moves traffic away.

**When none holds, the value is a named constant in code and appears
nowhere in the chart**: a protocol magic number, a wire-format field name,
a hash salt, a parameter the algorithm's correctness rests on, a value
derived from another knob. values.yaml holds only what is meant to be
changed: a knob nobody should ever turn is a knob someone will turn at
3am. "New config knobs" under "Over-engineering" is this test seen from
the other side.

**A value that passes the test and is hardcoded is the opposite hazard**:
the change it needs becomes a code change, a build and a rollout, and for
an incident lever that is the slowest route at the worst moment. In a
review, a hardcoded value that passes the test, and a knob that fails it,
are each a finding.

## A startup knob, unless the change cannot wait for a rollout

**A knob is read once at startup by default**, from the chart, where it is
written exactly once as "One source of truth" says, and a change to it is
a rollout. **A knob changed while the process runs** - through an admin
API, a watched config file or a control-plane setting - earns its reload
path only when the change must land without a restart: the incident lever
above, or a weight moved under live traffic. Its reload is a boundary: the
new value is parsed and range-checked before it is used, as "Parse at the
boundary" says, and swapped in whole, as "One result, all or nothing"
says, so a bad value is refused and the old one keeps running. The live
value is kept where a restart reads it again and a rollout does not write
over it - the control-plane setting, or a watched file the chart does not
render - never in the process's memory alone, and the chart's value is
only where it starts, so neither a restart nor a rollout quietly undoes a
lever pulled during an incident, as "Self healing" asks of any copy a
crash could leave wrong. **Once the incident is over, the live value is
cleared or the chart takes it in as its own**: one left in place
shadows every later change to the chart's value, and a rollout that
changes it then changes nothing, with no sign why. So the process also
shows which value it runs on and where that value came from - a startup
log line, a label on a metric, the admin API's read - so a shadowing
value is seen, not guessed.

## Off, and the range check

- **A limit that is safe to lift has an explicit off, and "off" is never a
  huge number.** When running without a limit is a choice a deployment can
  legitimately make (a trimming cap, a size cap a consumer may decline), the
  knob accepts a stated value that switches it off, and the code skips the
  check or the cut on that value. Switching a limit off by setting it above
  anything that could reach it is a smell: that number is a hidden copy of
  some other limit, and it stops meaning "off" the day the other limit grows.
  Off is stated, never assumed, so the binary tells "not set" from "set to
  off" (a pointer, the `ok` of the lookup) and an absent key still fails
  startup.
- **Choose the off value in its context, from three candidates, and never
  `null`.** Weigh each against the knob before deciding:
  - `0`, when zero can never be a real limit for this knob - a cap of zero
    replicas per step would block everything, so zero is free to mean "no
    cap". The first choice whenever it holds: it reads as "no limit" with no
    convention to learn.
  - a word such as `unlimited`, when `0` is itself a legal limit and the
    value can be a string or an enum - "keep 0 items" is a real setting, so
    zero cannot also mean off.
  - `-1`, when `0` is a legal limit and the value must stay a number - a
    numeric flag or API, or an upstream tool whose own convention is `-1`.
    It is a stated off, not a huge number, but a reader has to know it, and
    the range check must reject every other negative value.
  - never `null`: in Helm values it deletes the key, so the `required` guard
    fails the render, and in Go it reads as a missing value, which merges
    "not set" with "off" - the exact distinction the rule above keeps.
- **Name the off value at the key when the name and the value do not say it
  themselves.** One line in values.yaml and in the flag's help text - "0
  turns the cap off" - is a gotcha comment, the kind "Comments in code"
  allows: a reader cannot deduce which value switches the limit off. Leave it
  out when it is self-evident, such as a word `unlimited` among the allowed
  values.
- **Most knobs have no off**, and their range check rejects the values that
  hurt: an amount the process needs to work at all - a worker count, a
  buffer, an interval - and a guard that keeps one input from taking the
  process down - a body or request size limit, a memory bound, a timeout. In
  a review, a liftable limit with no off, an off spelled as a huge number,
  `null` used as off, an off value nobody can find without reading the code,
  or an off added to a guard, is a finding.

---

# Over-engineering

**The smallest change that fixes the actual problem is the right one**
until I say otherwise. Every line nothing asked for is a line I read, maintain
and debug forever.

## Before adding any mechanism, answer these

1. **What breaks in production today without it?** Name the concrete scenario -
   input, state, resulting failure. "It'd be safer" / "it's good practice" /
   "for robustness" are not answers.
2. **Did I ask for it?** If not, it is out of scope.
3. **What is the smallest thing that fixes the problem I actually reported?**

**If you cannot answer 1 with a real scenario, do not add it.** Tell me in one
sentence that you considered it and moved on. I decide, not you.

## The usual suspects - none of these is added unprompted

- **Rate limiting / throttling / backpressure** - is it really needed? What's
  the actual request rate? If you can't tell me the number, you can't
  justify the mechanism. **One case you raise instead of staying silent:** a
  log line that can fire per request or per failure on a hot path, where a
  failure storm becomes a log storm. Tell me in one sentence - the path and
  the rate it could reach - and build nothing until I decide
- **Retries, backoff, jitter, circuit breakers** - a failed call is allowed to
  just fail, counted and logged
- **Caching / memoisation to speed up a read that must be fresh** -
  measure first. No numbers, no cache. A reader that need not be fresh reads
  a cached copy by "A check costs what its answer is worth", with no number
  asked for
- **New config knobs that fail the test of "Knobs"** - every knob is another
  number someone must keep in step with the rest. Derive it from an existing
  value, or hardcode it and say why. A value that passes that test is no
  mechanism nobody asked for: it is a knob
- **Interfaces, factories or abstractions with one implementation**
- **Generic "future-proof" helpers** for a second caller that doesn't exist
- **Feature flags** for behaviour nobody asked to switch off; a lever the plan
  or the runbook names is a knob, as "Knobs" says
- **Metrics or logs for states that cannot occur**
- **Defensive fallbacks and validation of what the system already guarantees** -
  see YAGNI below, and "Fail fast" under it for what a bad state gets instead

## Effort must be proportional to the change

Over-engineering isn't only code - it's spending an hour on a five-line fix.
**Match the depth of the investigation to the size of the change.**

- A log-level fix does not get a source-dive into the library's internals, a
  matrix of manual runs, or a multi-paragraph code comment
- Verify the one thing the change actually depends on, then commit
- Small fix → short commit body. Save the long ones for real behaviour changes
- If you're on the fourth verification step of something cosmetic, stop and ship

**Don't over-engineer the explanation either.** Long comments, layered
docstrings and essay-length commit bodies on small changes are the same disease.
So is a wall of analysis in chat when one sentence would do.

## When you genuinely believe something is needed

Say it in one sentence with the concrete failure it prevents and, for a
mechanism, the known one it would follow, with a link to where that one is
documented, and let me decide.
**Do not build it and then tell me.** I would rather ship the small version and
add the mechanism the day it actually hurts.

## YAGNI: You Aren't Gonna Need It

The defensive-code case of over-engineering.

**Defensive code for a scenario that cannot happen in practice is dead code,
and dead code is deleted.**

**The usual shapes:**

1. **Dynamic config handling when config is read-once at startup:**
   ```python
   # ❌ dead code - the validator restarts on config changes
   if len(window) != window_size:
       # Window size changed - resize the deque
       new_window = deque(window, maxlen=window_size)
       self._recent_results[pod_name] = new_window
   ```
   **Why it's wrong:**
   - Config is read once at __init__
   - Helm upgrades restart pods (clearing in-memory state)
   - No hot-reload support
   - This code path never executes

   **Right approach:** Just create deque with current windowSize. No resize logic needed.

2. **Handling state transitions that can't occur**

3. **Validating data that's guaranteed by the system**

**Where defensive code belongs:**
- Validating external inputs (user data, API responses, config files) - see
  "Parse at the boundary"
- Failing cleanly on a known transient failure (a network timeout, a
  temporary unavailability): the call fails, counted and logged. A retry is
  on the suspects' list above
- Type safety at system boundaries

**The YAGNI test:**
1. Can this scenario actually occur in production?
2. If yes, how? Trace the execution path.
3. If it requires conditions that never happen (hot reload when there's no hot reload), it is dead code.

**Code review checkpoint:**
When reviewing code, flag any logic that handles scenarios impossible under current system constraints. Dead code wastes reader time and creates false complexity.

## Fail fast: rule the state out, then refuse what remains

Fail fast means the unit of work that meets a bad state stops immediately
and visibly, instead of carrying on with the value. YAGNI deletes the
handling of a state that cannot occur. A state that can occur but should
never happen in practice gets no recovery path of its own. In order:

- **First, make it unrepresentable.** A check in the middle of the code is
  a boundary that let something through; the fix is in "Parse at the
  boundary", where the type the boundary produces has no way to hold the
  state, not one more check downstream. Many invariants to check is the
  smell that the boundary is too weak.
- **What remains is refused at the smallest scope that contains it**: the
  request fails for its caller, the item is dropped from the pass, counted
  and logged ("Every bad path is counted, then logged"). The process dies
  only for a state that is process-wide - a config it cannot parse, a
  corrupt store - and the supervisor restarts it. That is
  [fail fast](https://martinfowler.com/ieeeSoftware/failFast.pdf) as
  Shore defines it, and Erlang's
  [let it crash](https://erlang.org/download/armstrong_thesis_2003.pdf),
  whose point is the size of what crashes, not the crash.
- **The counter is the alert.** It says what happened and how often;
  nothing more is built until it says it happens.
- **Watching can be the whole answer.** For a state only a write past the
  system's own routes reaches - a hand edit of a row, a request that
  skipped the API - a counter and a log line where the code meets it, with
  the code left as it is, may be enough - even when what the code does
  there is a recovery path the rule above would not have written. Weigh
  it against the refusal for the case in hand: what the existing path
  does to the state meanwhile, and how much code the refusal adds. It
  fits when that path does no harm a counter cannot catch in time, and
  not when it corrupts data or breaks an invariant others rely on.

  ```go
  // a fallback a hand edit of the row alone reaches: watched instead of
  // replaced by a skip, since per-side placement of one endpoint is
  // harmless for the time an alert takes to fire
  for _, ep := range endpoints {
      ratio, whole := ep.wholeBundles()
      if !whole {
          perSidePlaced.WithLabelValues(ReasonNotWholeBundles).Inc()
          log.Warn().Str("endpoint", ep.ID).Str("target", ep.Target.String()).
              Msg("target is not whole bundles of the ratio, placed per side")
          placePerSide(ep)
          continue
      }
      placeBundles(ep, ratio)
  }
  ```
- **A Python `assert` is never the refusal**: `-O` strips it
  (https://docs.python.org/3/using/cmdline.html#cmdoption-O). Raise.

```python
# ❌ the loop meets a pod record with no node, which its writer never
#    produces, and gets a recovery of its own
for pod in pods:
    if pod.node is None:
        node = self._guess_node(pod)
        if node is None:
            self._requeue(pod, delay=self._backoff.next())
        ...

# ✅ the boundary refuses the record, counted; the loop's type has no
#    pod without a node, so the loop checks nothing
def parse_pod(raw: dict) -> Pod:
    if raw.get("node") is None:
        bad_records.labels(reason=BadRecord.POD_WITHOUT_NODE).inc()
        raise BadRecordError(raw["name"])
    return Pod(name=raw["name"], node=raw["node"])
```

---

# One source of truth - config, defaults, logic and everything else

A value that lives in two places will drift, and then one change means hunting
every copy.

- **Binaries and services carry no config defaults.** Every setting comes from
  the chart, written down exactly once. A missing or unparseable setting fails
  startup loudly, reporting every missing key at once, not one per redeploy. An
  empty environment variable reads as unset; an empty-string default is still a
  default. "Knobs" says which values are settings at all.
- **As a rule of thumb, a setting reaches a program as a flag or a config
  key, and a secret through the environment.** A program stops at a flag it
  does not know, so a misspelled name is caught at startup. It ignores an
  environment variable it does not know, so it runs without the value and
  nothing says so. A secret is the exception, since a flag puts it in the
  process list. A service that takes every setting from the environment is
  as safe when it refuses to start on a variable that is missing or does
  not parse. Either style holds when it is strict and the only one in the
  service. Avoid one value that two programs of a deployment read in two
  ways, and a variable chosen because an older program would ignore it:
  that is the same looseness that hides a typo.
- **Fixing drift means deleting the copy, not updating it.** When a change
  makes you edit the same value in a second file, stop - the second copy is the
  bug. Replace it with a pointer to the source in that same commit.
- **Flag both directions**: a default hiding in code for a value the chart also
  sets, and a never-change constant sitting in values.yaml. The same instinct
  applies to dashboards, constants, contracts and docs.
- **The same logic in two places is the same bug as the same value in two
  places.** When two blocks must change together - one rule, one formula, one
  parse of one format - one is the owner and the other calls it.
- **Code that only looks alike is not duplication.** Two blocks that change for
  different reasons stay apart. Extract when a second real caller exists and
  both must change together, not for a caller that might come - see
  "Over-engineering". A wrong shared helper costs more than the copy it
  replaced.
- **A copy that cannot drift is cheaper than a pipe that carries the value.**
  Before you add an API field, a parameter or a lookup so that a consumer can
  follow a configurable rule, find who sets that config. When only a dev
  script or a local override sets it, it does not shape a production
  interface: the consumer keeps a named constant that names its owner. The
  test is what a change of the value costs - when the change is a migration
  anyway, the second copy does not drift.
- **Prefer one owner for the writes of a thing.** A setting, a list or a
  piece of state can be shown wherever it helps and changed in one place,
  the single-writer idea applied to who may change it. Every other place
  shows the value and says where to change it, and a write that arrives
  there is refused with that pointer instead of accepted through a second
  path with checks of its own. This is a recommendation, not a rule: a
  value that belongs to one item alone is fine edited where that item
  lives.
  - **In a UI** the same holds: the page that shows a limit links to the
    page that changes it, with the row already chosen, instead of growing a
    second dialog that offers the fix in place.
- **This rule is the commonest case of "SOLID vs fragile".** A second copy
  is a line that a change to the first leaves standing and false, the silent
  form of fragility. That section's test decides the cases this one does not
  name - a count, a path, an example, a rule written in two places - and
  explains the copy above that cannot drift: it is solid, because the only
  change that could break it is the migration that rewrites it.

What that looks like in practice:

- **No config defaults in a binary:** every setting read from the chart, and a
  startup that fails listing every missing key at once.
- **Every value explicit in values.yaml**, so one file shows the complete
  configuration of the thing, and templates guard each key with `required` so
  a nulled key fails the render, not the pod.

Docs fall under the same rule: a README or `CLAUDE.md` names the key and the
file that owns it, and never restates the value.

---

# A name means one thing, literally

**A reader who never saw the code before must know what a variable, field,
function, state or label holds from its name alone, without a comment and
without tracing where it is set.** A name that holds more than its words
say makes every reader rebuild the hidden condition, and the one who gets
it wrong ships the bug.

- **A name that needs a comment to be understood is the wrong name.** Make
  it longer (`reason` -> `frozenReason`, `t` -> `requestTimeout`) or split
  it into two names. A comment is for what no name can carry - why it is
  so, a gotcha, an invariant - not for what the name holds.
- **The literal word is the meaning.** `unread` is true for everything that
  was not read, `ready` for everything that is ready. A name that is true
  only for part of what its word covers - `unread` that is really "unread
  and admitted to the split" - is a lie to every reader who takes the word
  at its meaning.
- **One fact per name.** Two facts are two names. A compound condition
  that readers need goes into its own named state, not into the belly of
  one of the facts it is built from.
- **One record, one fact.** A row, a file or a flag whose mere presence is
  read as a fact follows the same rule. A row written for one reason - to
  carry a status - cannot also stand as proof of another - that some step
  happened - because the code that writes it for the first reason knows
  nothing of the reader relying on the second. Read each fact from the
  record that only that fact writes.
- **A state is named for what it means, not for what causes it.** `frozen`
  means "held as it is this pass"; why it is frozen is decided once, where
  it is set, and the readers act on the state alone. The next cause is one
  more line at that one place, and no reader changes.
- **A change that shifts what a name means renames it.** Keeping the old
  name over a new meaning leaves every existing reader on the old one, and
  the reader nobody re-checked is where the bug lands. Grep every reader of
  the old name, and give each the name it actually means.
- **Labels follow the same rule**: an enum value, a metric label value, a
  log key or a status word must be literally true for every case that
  produces it. A `cluster_unread` count that also counts reads of something
  else on a cluster that was read is false data on a dashboard.
- **A word that sounds final is written only when the state is final.**
  `failed`, `done`, `deleted`, `succeeded` tell every reader the state will
  never change again, and readers act on it: stop retrying, alert, clean
  up, tell the customer. A state that can still move gets a word that says
  so - `retrying`, `pending`, `attempt_failed` - and the final word is
  written once, by the one place that decides nothing else can happen. A
  transition out of a final state is the sign the word was written early.
- **One word, one meaning, everywhere.** The code, its comments, the docs,
  the metrics and the chat use the codebase's word for a thing. A new
  synonym in a doc or a review ("dark" for what the code calls "serves no
  traffic") is a second name a reader must map, so use the existing word or
  define the new one once, where the thing is defined.

**Worked example.** A scaling loop held one field for "this deployment's
cluster could not be read". A fix made it skip deployments the database
already excludes, and added a second field for the plain fact:

```go
// ❌ the word "unread" holds a hidden "and the rows admit it"
type deployment struct {
	unread string // set only when not read AND admitted to the split
	blind  bool   // not read - the field that actually means unread
}

// a restart guard written when unread still meant unread:
case !dep.obs.DeployRunning && dep.unread == "":
	restart(task) // runs on a cluster nobody could read when the rows exclude it
```

Every reader written before the fix kept the old meaning, and the restart
guard started a task on a cluster the loop could not see. The fix gives
each name one meaning, and decides the cause of a state where it is set:

```go
// ✅ one literal meaning per name, and no comment needed to read either
type deployment struct {
	unreadReason string
	frozenReason string
}

// the one place that decides why a deployment is frozen
if dep.unreadReason != "" && admittedBySplitRule(dep) {
	dep.frozenReason = dep.unreadReason
}

case !dep.obs.DeployRunning && dep.unreadReason == "":
	restart(task)
if dep.frozenReason != "" {
	sum += dep.share
}
```

**The same flaw in a row.** The loop held its first split of an endpoint
while a deploy ran, and took "the endpoint has no target row" to mean "it
was never split". But a pass that skips an endpoint still writes that row,
to carry the endpoint's status, so after one skipped pass the next one
split it in the middle of the deploy:

```go
// ❌ the target row is also written by a pass that splits nothing
_, exists := targets[id]
if !exists && deployInFlight(e) {
	waitForTheDeploy(e)
}
```

Only a split writes a deployment's share row, so the share rows are the
record of that one fact:

```go
// ✅ "never split" read from the record only a split writes
neverSplit := !slices.ContainsFunc(e.members, func(d *member) bool { return d.hasShareRow })
if neverSplit && deployInFlight(e) {
	waitForTheDeploy(e)
}
```

---

## A script's name and its log

**Script names join their words with `-`**, unless the repo's other scripts
use `_`, and a script's log takes its name: `daily-updates.sh` writes
`daily-updates.log`.

---

# Comments in code

**A comment that states the obvious, or repeats what the code or the log
already says, is noise.** Every needless comment costs the reader time; the
log message, the function name or the variable name carries the intent.

Comments that go:
- `# Validate config: gateway requires management URL` right before code that logs "GATEWAY_ENABLED=true but GATEWAY_MANAGEMENT_URL is empty"
- `# Check if pod is ready` right before `if pod.status == "Ready":`
- `# Loop through results` right before `for result in results:`
- `# Return the value` right before `return value`
- `# Set flag to false` right before `flag = False`
- `# healthPath validation (exists when checkHealth is true after merge)` - states the obvious about code structure
- `# Get configured text endpoint path (default: /v1/chat/completions)` right before `text_path = model_config["textPath"]`
- `# textPrompts required when checkText is true` right before validating textPrompts
- `# Validate each prompt item has required fields` right before a loop that validates prompt items
- `# Cross-validation: checkHealth: false + healthCheckOnly: true is contradictory` right before error saying "checkHealth: false and healthCheckOnly: true is contradictory"
- `# Failed - log error and fail immediately` right before logging error and returning False
- `# Auto-correct short form` right before code that auto-corrects and logs "auto-corrected X to Y"
- Any comment that duplicates what an error message, log line, or function name already says
- Any comment that describes WHAT the next line does instead of WHY
- Section header comments like `# Step 1:`, `# Step 2:` unless the steps are non-obvious and need context

**The comments that stay:**
1. **WHY comments**: Explain non-obvious reasoning, design decisions, or business logic
   - Example: `# Use cached state on FETCH_ERROR to avoid marking all pods as healthy during transient gateway issues`
2. **GOTCHA comments**: Warn about subtle bugs or edge cases
   - Example: `# IMPORTANT: must call record_metric BEFORE logging to ensure metrics are recorded even if logging fails`
3. **TODO/FIXME with ticket reference**: `# TODO(JIRA-123): Optimize this query`

**A doubt resolves toward deleting the comment.** If the code is unclear, improve the code (better naming, structure) rather than add a comment.

## Conversation artifacts stay out of the code

**A comment must make sense to someone who reads the file cold, having never seen our discussion.** If a comment only exists because of something that happened in our conversation — a code review finding, a rejected alternative, a bug I introduced and fixed, a design I argued for — it does NOT belong in the code. Answer me in chat; leave the file clean.

**What goes — arguing a case, defending a choice, or narrating history:**
- `# Named rather than a bare tuple because three of the five are int/float: transposing the epoch count with the idle seconds would type-check and quietly report...` — defending a design against an alternative that was never in the file
- `# Fixed rather than configurable: nothing has asked to tune it` — justifying a decision to a reviewer
- `# Gated here rather than relying on X, which happens to be true today but is a coincidence` — arguing against a rejected approach
- `# so they cannot drift apart the way three parallel lists could` — referencing code that no longer exists
- `# without this, a skipped write would still log as published` — describing the bug I just fixed
- `# this is my addition` or `# this is the part you were referring to` — pointing at the request instead of writing code that stands on its own
- Anything containing "rather than", "instead of", "we could have", "previously", "this used to", "deliberately not", or a justification for why the code isn't something else

**The test:** delete every trace of our conversation from your memory, then read the comment. If it now reads as a defence of a decision, or refers to code/bugs/alternatives that aren't in the file, it goes.

**Where that content does belong:** the commit message, which is where "previously X, now Y" belongs, or my chat. Not the source.

**What survives:** a comment stating a fact about the code as it exists that a careful reader could not deduce — a non-obvious invariant, an ordering requirement, a gotcha that will bite them. `# MUST NOT await: the loop is single-threaded, so yielding here allows a torn read` is fine. `# MUST NOT await, because I originally wrote this with an await and it broke` is not. An approach that looks right and is not gets the same form: `# MUST NOT batch these: the API rejects more than one per call` names the hazard, not the attempt.

---

# The plain version wins

**When two versions do the same job, write the one a reader follows on the
first pass.** Clever code is paid for by every reader, every change and every
bisect, and buys nothing when the plain version is as correct and fast enough.

- **Plain is the obvious control flow and the idioms every reader knows, not
  the fewest lines.** A two-level loop with a named variable at each level
  beats a comprehension with two `for` clauses, a `reduce` over a lambda or a
  chain of iterator adaptors a reader has to unpick.
- **A known idiom is already plain**: a one-level comprehension, `any()` /
  `all()`, `dict.get` with a default, `?` in Rust. Unrolling it into a
  hand-written loop is not simpler.
- **Past two levels, nesting is the spaghetti "One reason to change" names**:
  the inner level becomes a named function, and early returns flatten the
  branches.

---

# Performance: the measurement decides, both ways

**On a hot path - code that runs over and over, once per request,
message, row, event, token or loop step - a measurement decides what the
code may cost and what it may add to cut that cost.** Code that runs
rarely - once at startup, or once per operator action - needs none: its
cost is never multiplied by traffic.

- **What one call costs is measured before a commit that changes the
  work each call does** - builds an object, allocates in step with its
  input, loops over it or calls out: its time and the memory it
  allocates, on an input the size real traffic sends, in a one-off run
  that is never committed as a test. The numbers go in the commit body. A
  cost that grows faster than the input is a finding of the run, whatever
  the totals.
- **An object that is costly to build is built once and reused, never per
  call**: one that allocates large state, compiles, or opens a
  connection. One instance is reused when it is safe for concurrent use,
  or when only one caller holds it at a time; one that is not safe for
  concurrent use - most often because it keeps state between its calls,
  a buffer, a stream, a cursor - and that callers reach at the same time
  is taken from a pool and returned after each call. Either is the plain
  version here, not a mechanism nobody asked for: the run above is its
  number.
- **Performance buys complexity only with a measurement** on such a path.
  The WHY comment names what it buys; without the measurement, the plain
  version stays.

---

# A number says where it came from

**Every value a change picks whose right number depends on how the
system runs - a timeout, a retry cap, a threshold, a batch, pool or cache
size, an interval, a weight - comes from something a reader can check,
never from a feel for it.** A protocol number, a wire-format field or a
value the algorithm's correctness rests on is fixed by what it names, as
"Knobs" says, and needs no other source. Four sources count:

- **A measurement**: a run, a load test, a query over live metrics or
  logs - the latency the timeout sits above, the peak the cap sits above.
- **A limit outside the code**: a spec, an upstream's documented limit,
  an SLO, a contract with a caller.
- **A derivation from another value**: an interval half the lifetime it
  refreshes, a timeout inside the caller's deadline.
- **The default its library or upstream ships**, kept as it ships and
  read, as "Every wait has a bound" says of a client's default.

**The source is written where the value is chosen.** The commit body
names it, with the query or the run and the number it gave: a commit is
frozen, so the number may stand there. A WHY comment names the source and
how to derive the number again, never the number it measured, which goes
stale.

**A value nothing can back yet says so**: with no traffic to measure and
no run cheap enough, the commit calls it a first guess, and says what
would show it is wrong and how to measure it. A guess named as one is
fine; a guess passed off as a decision is the failure.

---

# Every bad path is counted, then logged

A bad path I cannot alert on is one I find out about from a customer. The
counter is what lets someone write the alert the day it matters.

- **A bad path is wider than an exception.** Anything the code does because
  something went wrong: a failure raised, returned, or caught and swallowed; a
  fallback or default used in place of the real value; a retry; input dropped,
  truncated or skipped; a limit hit; stale data served. A recovery is still a
  bad path - one that fires constantly is an outage nobody sees.
- **Only paths that can occur.** A state the system rules out gets no handler
  and no counter - see "Metrics or logs for states that cannot occur" under
  "Over-engineering".
- **Every bad path is counted, then logged.** Each one increments a counter,
  then logs one line with the context needed to debug it (pod name, pod IP,
  model name, whatever identifies the thing that went wrong). Metric first, so
  the count survives a logging failure. A bad path with no metric is invisible
  to an alert; one with no log is undebuggable when the alert fires.
- **What a transaction did is counted after it commits.** Inside the
  transaction, collect the outcomes; once it commits, count and log them. A
  counter bumped inside a transaction that a later write rolls back counts
  an event that never happened, and the retry counts it again, so one
  failure reads as two on the dashboard and in the log.
- **Only what a write changed is counted.** A write guarded by a state
  (`WHERE status = 'pending'`) reports whether it changed a row. Count the
  outcome only when it did: a result thrown away with `_` counts every
  attempt, including one that found the work already done.
- **The happy path is counted per unit of work, not per step.** One counter at
  the level the service is judged on - a request, a validation, a job run -
  either total attempts or outcomes labelled by result. It is the denominator
  that turns a failure count into an error rate, and the only signal of a
  stall: a service that stopped working raises no failure at all. A counter
  on every internal step of a success is noise.
- **A counter makes an alert possible, it does not make one.** Which counters
  get an alert, and at what threshold, is decided per service.
- **The scope is a long-running service.** A CLI or a one-shot script has no
  scrape target; its exit code and its log are the signal.
- **A counter, labelled by a reason enum.** Alerts are `rate()` or
  `increase()` over a counter. The reason label comes from an enum, so its
  cardinality is bounded - never an error string, an ID or a pod name.
- **Every reason starts at zero.** Pre-initialise each label combination at
  startup. A series that first appears at 1 makes `increase()` miss that first
  failure, and the alert stays silent.
- **Every code path, not just the happy one.** A metric called on some failure
  paths and not others reads as zero during the outage it should have shown.
- **The right type.** A counter for events, a histogram for durations, a gauge
  only for a level that goes up and down.
- **A bad-path log on a per-request path can flood.** The counter is never
  cut - it is the signal at any volume. The log line is what gets raised: see
  the rate-limiting bullet in "Over-engineering", raise it with me, build
  nothing.

**Worked example.** One pass of a loop settled its verdicts and filed new
requests in one transaction, counting each verdict as it settled it:

```go
// ❌ counted inside the transaction, and the "changed" result thrown away
err := dbh.Transaction(func(tx *gorm.DB) error {
	for _, v := range verdicts {
		if _, err := settle(tx, v); err != nil {
			return err
		}
		verdictsTotal.WithLabelValues(v.Status).Inc()
		log.Warn().Str("verdict", v.Status).Msg("request failed")
	}
	return fileRequests(tx, requests) // fails: the verdicts roll back
})
```

A request that failed to file rolled the pass back, the next pass settled
the same verdict and counted it again, and the alert on failed verdicts
saw two failures for one. The counting moves after the commit, and counts
only a settle that changed a row:

```go
// ✅ collected inside, counted and logged once it commits
var settled []Verdict
err := dbh.Transaction(func(tx *gorm.DB) error {
	for _, v := range verdicts {
		changed, err := settle(tx, v)
		if err != nil {
			return err
		}
		if changed {
			settled = append(settled, v)
		}
	}
	return fileRequests(tx, requests)
})
if err != nil {
	passRollbacksTotal.Inc()
	log.Error().Err(err).Msg("verdict pass rolled back")
	return err
}
for _, v := range settled {
	verdictsTotal.WithLabelValues(v.Status).Inc()
	log.Warn().Str("verdict", v.Status).Msg("request failed")
}
```

Counting after the commit fixes the count; two independent jobs sharing
one transaction is a bug of its own - see "One result, all or nothing".

---

# A check costs what its answer is worth

**Before a check runs, ask who reads the answer and what a cheaper one
would cost them.** A hint - a greyed button, a status column, a dashboard
tile, a precondition shown before the click - is served by an answer that
is a minute old, the first page, an estimate, or one computed when the row
is shown rather than on every pass. Only the action itself, at the click or
the write, needs the full fresh answer, and it is the one place the check
runs at full cost. The smell is a check on the hot path at full fidelity
whose only reader is a hint. The database world calls the move
[tunable consistency](https://queue.acm.org/detail.cfm?id=1466448): each
read picks the level it needs.

- **One owner.** The action's check is the truth; a hint that computes its
  own copy drifts from it ("One source of truth"). The hint calls the same
  function with a cheaper input - the cached value, the partial set - or
  shows the control live and lets the click refuse with the reason. OWASP
  says the same of a client-side check: it is for the person, and the
  server checks regardless
  (https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html).
- **A warning is one of two kinds, and the UI and the API agree on
  which.** This is a recommendation, weighed against the other
  constraints of the change, not a rule. The person acting keeps the
  power to go ahead, and the warning makes them carry the responsibility
  for it: with great power comes great responsibility.
  - **A warning that something breaks is a confirmation and a named API
    field.** Breaking is losing something someone was promised or cannot
    get back, or stopping something that works: until a person starts it
    again, or long enough to drop what it was doing, even when the system
    brings it back by itself. The UI asks for a tick, a typed name or a second button, and
    the API refuses the action without the field. A confirmation that
    lives only in the page is skipped by every script, tool or other
    client that calls the API.
  - **The other way round, a field the API refuses without is a
    confirmation in every UI that offers the action**, so the person sees
    the stop before the click instead of an error after it.
  - **A warning that is worth knowing but breaks nothing is shown, never
    asked**: a cost, a slowdown or a side effect that loses nothing,
    drops nothing in flight and stops nothing. The UI shows it and the API returns it with the
    answer, and neither asks for a tick or a field: a stop where nothing
    breaks is ticked unread, and teaches people to tick the ones that
    matter unread too.
  - **The confirmation is asked only in the run that breaks something.**
    One check decides whether this run breaks, and the UI and the API
    both ask on its answer, so the ordinary run of the same action goes
    through with no tick. A tick asked on every run is ticked unread,
    including the rare run it was for.
  - **Breaking callers weighs heavily against a new confirmation.** A new
    refusal turns calls that worked into errors, so on an API that
    customers or other teams call, the pairing may lose to keeping them
    working, or wait for a version they can move to.
- **Stale is a fidelity, with a bound.** A reader that accepts a stale
  answer reads a cached copy with a TTL named for that reader - Cosmos DB
  calls the level [bounded staleness](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels).
  Who fills the cache - read-through, a refresher, a watch - is a decision
  of its own; HTTP standardised the refresher shape as
  [stale-while-revalidate](https://www.rfc-editor.org/rfc/rfc5861). A value
  past the TTL is unknown, not a fetch from inside the reader.
- **Partial and approximate are fidelities too.** The first N rows, a count
  from the index, a sample, with the hint saying which it shows. "The Tail
  at Scale" calls them good-enough results
  (https://research.google/pubs/the-tail-at-scale/).
- **A fresh full answer is a cost named per reader**: a quota before a
  charge, ownership before a write, the leader before an action. Those
  read live, and the WHY says why.

The Kubernetes API is the worked example. A GET or LIST picks its freshness
with `resourceVersion`: unset is a quorum read, `"0"` is served from the
apiserver's cache
([semantics for get and list](https://kubernetes.io/docs/reference/using-api/api-concepts/#semantics-for-get-and-list)).
A controller reads from an informer cache, never the apiserver, and the
write still carries the version it read, so the apiserver refuses it when
the object has moved.

```python
# a hint: the board's node count may be seconds old, so it reads the cache
nodes = core.list_node(resource_version="0")

# the action: a fresh read, and the write carries the version it read -
# the apiserver answers 409 Conflict if the node changed in between
node = core.read_node(name)
node.spec.unschedulable = True
core.replace_node(name, node)
```

---

# Tests check the contract, not the code

**A unit test earns its place by catching a real regression.** It pins
something the component promises - its API, an invariant, the intent behind a
rule - so it fails when that promise breaks and stays green through any
refactor that keeps it. A test fitted to how the code works today, not to
what it promises, is overfit.

- **Test through the public interface.** Call what the callers call, assert on
  what they observe: the return value, the error raised, the counter
  incremented, the message sent. Reaching into a private helper, an internal
  attribute or the order of internal calls is the white-box smell below.
- **An invariant is a property, not one example.** "Every reason label starts
  at zero", "the window never holds more than its size", "parse(render(x)) ==
  x" - check it across the inputs that matter: empty, the boundary, the one
  that hit the bug. Where the input space is wide, generate the inputs
  (Hypothesis in Python, proptest in Rust).
- **Intent is tested by the case that tells it apart.** A rule like "timeouts
  are transient, wrong output blacklists" gets a test for each side of the
  line, so a change that blurs it fails.
- **The name states the behaviour.**
  `test_timeout_is_transient_and_never_blacklists`, not `test_validate_3`. A
  red test's name says which promise broke.
- **Mock only the boundary**: network, clock, filesystem, cluster, another
  service. A mocked collaborator inside the component, asserted to have been
  called with these arguments, tests the wiring - it breaks on every refactor
  and passes through every bug.
- **A bug fix carries the test that reproduces it**, red before the fix.

## Black box by default: the code may pick the inputs, not the assertions

- **A black-box test knows only the contract**: the public interface, what it
  documents, and the invariants it promises. It could be written from the spec
  before the code exists, and it survives every refactor that keeps the
  contract. Every test starts as one.
- **A white-box test knows the internals**: it asserts on private state, on
  which internal calls ran, or on the path the code took. It breaks on a
  refactor that keeps the behaviour, and it agrees with whatever the code does,
  bug included.
- **Reading the code to choose inputs is allowed.** A boundary the
  implementation has, a branch no obvious input reaches, the input that hit
  the bug: knowing the code finds them. The test still calls the public
  interface and asserts what a caller observes.
- **A behaviour no input from outside can reach means the unit is too big.**
  Split that part into its own unit with its own public interface, and test it
  black-box there, rather than by reaching inside the bigger one.
- **The check, in a review: could the assertions be written from the contract
  alone?** If they need the code to be written, the test is white-box.

```python
# ❌ white box: asserts how the window is stored
assert validator._recent_results["pod-a"].maxlen == 5

# ✅ black box: asserts what a caller observes
for _ in range(6):
    validator.record("pod-a", ValidationResult.FAILED)
assert validator.failure_count("pod-a") == 5
```

## Reaching the failure paths: weigh it, then ask me

A black-box test reaches only the paths its inputs reach, and against
dependencies that never fail that is the happy path. How a test reaches the
failure paths has no default: it depends on the language, the component and
what it has to survive. Before writing the failure tests, weigh the options
for the case in hand and raise it with me - what each would cost here and
which you lean to. Once a component's way is settled - by its existing
tests, its plan or my answer - follow it and do not raise it again. The ones
known out there:

- **A fake that fails, at the boundary.** The dependencies - store, HTTP
  client, cluster client, clock - are injected, and the test's fake can be
  told to fail one call: client-go's fake clientset with a reactor that
  returns an error, respx for httpx, an in-memory store that fails the nth
  write. The test stays black-box: the failure comes from outside, and the
  assertion is what a caller observes. It costs a fake per dependency, and
  it cannot express a crash between two of the component's own steps.
- **Named failpoints compiled out of production.** A marker in the code that
  a test build can make fail, panic or pause: fail-rs in Rust behind its
  `failpoints` feature, pingcap/failpoint or gofail in Go, which rewrite the
  markers into checks only for a test build. It reaches a crash or a pause
  between two steps. The markers live in the production source, and Python
  has no compile-out, so a hook there runs in production.
- **Faults at the network or process level.** Toxiproxy between real
  processes, Chaos Mesh on a cluster: latency, resets, a killed pod, a
  partition. No code changes, and it tests the deployed whole - slowly, and
  not on every commit.
- **Deterministic simulation.** Network, disk and clock simulated, faults
  injected from a seed, every failure replayable: FoundationDB, TigerBeetle,
  turmoil for tokio. The strongest coverage for distributed logic, and an
  investment in how the component is built.
- **A test-only branch inside the logic** - an `if TESTING`, a private method
  patched out - is the option to argue against: the code under test is no
  longer the code that ships.

**Smells, because they mirror the implementation instead of checking it:**
- asserting a private attribute or an intermediate state
- a snapshot of a whole object or log line when one field is the contract
- the expected value computed with the same formula the code uses - the test
  then agrees with the bug
- a test per getter, constructor or dataclass field, or of what the language
  or a library already guarantees
- a test written to raise coverage

**The test for a test:** would it fail if the behaviour broke, and would it
still pass after a refactor that keeps the behaviour? Both must be yes. A
behaviour-preserving refactor that breaks it means it is coupled to the
implementation; no plausible bug that breaks it means it is noise. Delete
either. A few sharp tests beat many shallow ones - "Effort must be
proportional to the change" applies to tests too.

## An assertion that holds for a wrong answer checks nothing

**Assert exactly what the caller relies on.** An assertion loose enough to
hold for a wrong answer lets through the bug it was written for. Exact
means the fields the contract names, not the whole object: the snapshot
smell above still holds.

- truthiness or a size where the value is known: `assert result`,
  `assert len(rows) > 0`
- "it did not raise" as the whole test, when the call returns or changes
  something a caller reads
- an error matched by its base class and nothing else:
  `pytest.raises(Exception)` with no `match=`, a Go `err != nil` where the
  contract is `errors.Is(err, ErrNotFound)`
- the value a mock was told to return, read back through the code under
  test - it proves the mock works
- a membership check where the order or the count is the contract

```python
# ❌ passes when the parser fills one field and drops the rest
assert parse(line)

# ✅ fails on any field the parser gets wrong
assert parse(line) == Record(pod="a", status=Status.FAILED, latency_ms=12)
```

## Each test shows one behaviour and nothing else

**A reader sees what a test proves from the test alone**, with nothing in
it to read past.

- **Cases that differ only in their data are one table**: pytest
  `parametrize`, a Go table with a `t.Run` per row, `rstest` cases in Rust.
  Copied test bodies drift: a fix lands in some copies and not the rest.
- **Setup holds only what the assertion depends on.** A fixture that builds
  the whole world for every test hides which part matters. Defaults come
  from a builder or a factory, and the test spells out only the values it
  is about.
- **A helper builds the inputs or runs the steps, never hides the
  assertion.** A test whose body is one `check_case(...)` call says nothing
  about what broke when it goes red.
- **One test per behaviour, not per function.** Two tests that fail on the
  same bug and pass on the same fix are one test too many.

```python
# ❌ one body three times; a fix to one copy misses the others
def test_timeout_is_transient(): ...
def test_reset_is_transient(): ...
def test_dns_failure_is_transient(): ...

# ✅ one behaviour, its cases in a table
@pytest.mark.parametrize(
    "error", [TimeoutError(), ConnectionResetError(), socket.gaierror()]
)
def test_network_errors_are_transient(error):
    assert classify(error) is Outcome.TRANSIENT
```

## The same code gives the same result

**A test passes or fails on the code alone**: on any machine, in any
order, alone or in the suite. A test that sometimes goes red on correct
code teaches everyone to rerun red, and the real failure hides among the
reruns. It is fixed or deleted, never retried.

- **No sleep to wait for something.** Wait on the thing itself - a future,
  a queue item, an event, a poll with a deadline that fails loudly. In
  asyncio, await the task or an `asyncio.Event`; an `asyncio.sleep` only
  hopes the other coroutine has run.
- **The clock is a dependency**, injected or frozen - `time-machine` or
  `freezegun` in Python, a fake clock in Go, tokio's paused time in Rust -
  never read live and compared against.
- **Randomness is seeded**, and the seed is printed on a failure so the
  case replays. Property-based tools do both already.
- **No test depends on another having run.** Each builds its own state and
  leaves none behind: no module-level mutable state, a temporary directory
  from the framework (`tmp_path`, `t.TempDir()`), no fixed port or path
  that two tests share.
- **A retry on a test is the flake written down.** Find the race and fix
  the code or the test.

## The repo's idiom first, then the language's

**A new test reads like the tests beside it.** Before the first test in a
repo, read its existing ones - their layout, runner, fixtures, helpers and
names - and follow them, even where you would choose otherwise. A better
pattern is proposed on its own, never brought in by one new test. With no
tests to follow, the language's idiom:

- **Python**: pytest with plain `assert`, which prints both sides on a
  failure; fixtures for setup, `parametrize` for cases,
  `pytest.raises(..., match=...)` for errors; async tests through the
  async plugin the repo uses.
- **Go**: the standard `testing` package; table-driven tests with a `t.Run`
  per case; `t.Helper()` in a helper, so a failure points at the test's
  line; `t.Cleanup` and `t.TempDir()`; a test of the exported API alone in
  the `_test` package, which keeps it black box.
- **Rust**: unit tests in a `#[cfg(test)] mod tests` beside the code, tests
  of the public API under `tests/`, and `assert_eq!` over
  `assert!(a == b)`, so a failure prints both sides.

---

# Enums over strings

**A fixed set of values is an enum; a string literal standing for one of
them is a smell.**

**A docstring that lists the enum's values is a copy of the enum**, and the
parameter typed as the enum needs no list at all.
