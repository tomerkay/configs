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

## The same code gives the same result

**A test passes or fails on the code alone**: on any machine, in any
order, alone or in the suite. A test that sometimes goes red on correct
code teaches everyone to rerun red, and the real failure hides among the
reruns. It is fixed or deleted, never retried.

- **Wait on the thing itself, never a sleep**: a future, an event, a poll
  with a deadline that fails loudly.
- **The clock is injected or frozen, and randomness is seeded**, with the
  seed printed on a failure so the case replays.
- **No test depends on another having run**: each builds its own state, in
  a temporary directory from the framework, and shares no port or path.
- **A retry on a test is the flake written down.** Find the race and fix
  the code or the test.

## The repo's idiom first, then the language's

**A new test reads like the tests beside it.** Before the first test in a
repo, read its existing ones - their layout, runner, fixtures, helpers and
names - and follow them, even where you would choose otherwise. A better
pattern is proposed on its own, never brought in by one new test. With no
tests to follow, the language's idiom:

- **Python**: pytest with plain `assert`, fixtures, `parametrize` and
  `pytest.raises(..., match=...)`.
- **Go**: `testing` with table-driven `t.Run` cases, `t.Helper()`,
  `t.Cleanup`, `t.TempDir()`, and the `_test` package for the exported API.
- **Rust**: `#[cfg(test)] mod tests` beside the code, `tests/` for the
  public API, and `assert_eq!` over `assert!(a == b)`.
