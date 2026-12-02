# The ping-pong: the coder's answer to a review

**After a review's findings are fixed, the coder writes a ping-pong: what
was done for each thing the review asked, where, how it was checked, or
why it was left.** The next review of the same work reads it to go
straight to each fix, and checks every line of it against the code: it is
the coder's claim, never the review's verdict, as a commit message is.

## Writing it

- **One file per round, in the fixing session's own scratch directory**,
  outside the repo: `ping-pong-<n>.md`, the next free number there. Its
  title names the review it answers, so it needs no number of the
  review's, and no session writes into another's directory.
- **One row per item the review raised, in its order, keyed on its own
  numbering** - a To do row's number, a thread, a bot's finding - or on
  the item's first words when it has no number, so the next review lines
  each row up with what it asked.
- **The reply that reports the fixes ends by naming the file's path.**

```
# Ping-pong on <the review's file or link>

| # | What was to do | State | Commit | Where it changed | How I checked it |
|---|---|---|---|---|---|
| **TD1** | <the item as the review wrote it> | ✅ Fixed | <sha> | <file, function> | <the test run, or the trace> |
| **TD2** | <the item> | ❌ Not fixed: <why the code shows the finding wrong> | - | - | <the read that shows it> |
| **TD3** | decide: <the question> | 🙋 <the answer given> | <sha> | <file, function> | <the run> |
| **TD4** | run <the run> | 🧪 Ran: <passed, or how it failed> | - | - | <its log> |
| **TD5** | <the item> | ⏸ Waiting on you: <the decision> | - | - | - |
| **TD6** | <the item> | ⛔ Stopped: <what the fix broke> | - | <file, function> | <the run that showed it> |
| **TD7** | <an optional item> | ⏸ Left: <why, such as not cheap> | - | - | - |

## Changed beyond the review
- **<sha>**: <what else a fixing commit changed that no item asked for, and why>
```

- **State** takes the values the template shows; every item the review
  raised gets a row, an optional one left unfixed included.
- **"Changed beyond the review" lists every change no item asked for**,
  or says "None.": it is the part the next review reads most closely.

## Reading it

- **A repeat review handed a ping-pong reads it before the code changed
  since**, and checks each row: the fix is in the commit and the place it
  names, it closes what the item asked, and the check it names would show
  it. A row the code does not bear out is a finding on the commit that
  claimed it, or on the commit that should carry the fix when the row
  names none. The item is open again at the colour it had: a false claim
  changes no colour, as a message that does not hold changes none.
- **Its own verdict on each item is its own**, from the code, whatever
  the row says; where the two disagree, the item's row says so, naming
  what the ping-pong claimed.
- **A ping-pong in another shape is read the same way**, as claims to
  check, and with none the review reads the changes as it would anyway.
