#!/usr/bin/env python3
"""UserPromptSubmit and Stop hook: says beside a prompt I typed that the context is nearly
full, once each time it fills, so the reply can make the offer references/context-offer.md
gives. It would sooner say it once too often than miss a compaction, and would sooner stay
silent than speak in a run nobody watches. When a reply ends, it also tells me of each
compaction since the last reply ended.

When a reply ends it works out how full the context is and keeps that in a file of its own:
the tokens of the last reply, read from the end of the session's log, against the size the
context compacts at. That size is read, never guessed: the smallest usable size set where
the hook can read one - the CLAUDE_CODE_AUTO_COMPACT_WINDOW variable, `autoCompactWindow` in
the user's settings file, and each size saved for a model under `modelSettings` there. Which
of them Claude Code uses for a reply depends on rules the hook does not copy, and the smallest
puts the line early at worst, never late. With automatic compaction off - `autoCompactEnabled`
false, or DISABLE_AUTO_COMPACT or DISABLE_COMPACT switched on - the size is the whole context
window, which Claude Code hands the hook. A size that is no usable number of tokens - `auto`,
or one below the smallest Claude Code takes - is left out, as Claude Code leaves it out. With
no usable size at all, Claude Code picks one the hook cannot see, and the hook gives no line.
A size given for one launch, or by a project's or a managed settings file, goes
unseen too. A prompt is answered from the hook's file alone, so a prompt costs no read of
the log.

The line says which of two things is ahead: an automatic compaction, or, with automatic
compaction off, a context that fills with nothing to compact it, where the session stops
until I run `/compact`. It is due again once a reply ends with the context below the mark.

It never speaks in a session that set a goal. Such a session is marked by the prompt that
sets one with `/goal`, by the check-in Claude Code sends a session whose goal waits on
background work, and by the note Claude Code writes into the log when a goal is set, which
the hook looks for in what it reads of the log: the last READ_BYTES of it, so a goal set
before the hook started is found unless more than that was written since; such a run gets no
line all the same, since nobody types in it and what does reach it as a prompt is passed
over. Nor does
it speak while the session has a scheduled job, as Claude Code lists them when a reply
ends, since a scheduled job's prompt reads like a typed one. Nor beside a prompt nobody
typed: a message another agent sends, or a notice that background work ended, reaches this
hook as a prompt that holds an `<agent-message>` or a `<task-notification>` tag, and such a
prompt is passed over whole.

When a reply ends it prints one thing at most: a message Claude Code shows me, that the
context was compacted since the last reply ended, automatically or by `/compact`, with the
tokens before and after as Claude Code wrote them into the log. It waits on no answer, so it
comes in every session, a goal's included. A compaction from before the hook first ran in the
session is not reported, nor is one with more than READ_BYTES of log written after it by the
time the reply ends.

Beside a prompt it can add a line and nothing else. A failure exits 1, which Claude Code
reports and ignores - never 2, which would block.

State: one file per session in the `context-offer-state` folder under the Claude Code config
folder, which nothing else writes; a session's file is removed once it has gone unwritten
for STALE_AFTER_DAYS, when a later session first runs. Switch: `{"hooks": {"context-offer":
false}}` in `~/.config/tkay-replies.json` turns the hook off; with no such file it is on.

`--room` prints how full the context of the session named by CLAUDE_CODE_SESSION_ID was when
its last reply ended, for a session that sizes work before it starts. `--selftest` runs the
cases.
"""

import io
import json
import os
import re
import sys
import tempfile
import time

CONFIG_FILE = os.path.expanduser("~/.config/tkay-replies.json")
STATE_FOLDER = "context-offer-state"
# A first guess, with no session measured yet: late enough that a short session never sees
# the line, early enough to leave room for the reply that makes the offer and a handoff file.
OFFER_AT_PERCENT = 80
# Longer than a session is left open between two replies, so a live session keeps its file.
STALE_AFTER_DAYS = 30
# More than a session writes to its log between a compaction and the end of the reply it
# came in, so that reply's end still finds it, and reading it costs the same however long the
# session is. To measure it again: over past session logs, the bytes from each compaction
# entry to the next prompt somebody typed.
READ_BYTES = 16 * 1024 * 1024
# How Claude Code marks, in the log, the entry it writes when the context is compacted.
COMPACTION_SUBTYPE = "compact_boundary"
# The id becomes part of a file name, so one that is not a plain id is refused.
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9-]+$")
# Claude Code wraps such a prompt in lines of its own, so anything beside the tag proves no typing.
NOT_TYPED_RE = re.compile(r"^\s*<(agent-message|task-notification)\b", re.MULTILINE)
GOAL_CHECK_IN = "Goal check-in:"
# The line as typed, and the form Claude Code records a built-in command in.
GOAL_RE = re.compile(r"^/goal\s+(.+)$|<command-name>/goal</command-name>.*?"
                     r"<command-args>(.*?)</command-args>", re.DOTALL)
# What `/goal` takes in place of a condition to remove a goal.
GOAL_CLEARS = {"clear", "stop", "off", "reset", "none", "cancel"}
# How the note Claude Code writes into the log when a goal is set begins.
GOAL_SET_NOTE = "A session-scoped Stop hook is now active with condition"
SIZE_RE = re.compile(r"^(\d+(?:\.\d+)?)([km]?)$", re.IGNORECASE)
SIZE_UNITS = {"": 1, "k": 1000, "m": 1000000}
# Claude Code ignores a size below this one.
SMALLEST_SIZE = 100000
# The values that switch one of Claude Code's on-off variables on.
SWITCHED_ON = {"1", "true", "yes", "on"}

COMPACTION_NEAR = "The context is {used}% of the way to an automatic compaction."
NOTHING_COMPACTS = ("The context is {used}% full and automatic compaction is off: nothing will "
                    "compact it, and the session stops when it fills, until I run /compact.")
REMINDER = ("{ahead} Unless this is a run nobody watches - a goal, a loop, a scheduled task - "
            "this reply makes the offer the tkay-replies skill's references/context-offer.md "
            "gives, before any work that would use the room left.")
COMPACTED = "⚠️ The context was compacted{how} since the last reply ended{tokens}."
# What started a compaction, as its log entry names it.
COMPACTED_HOW = {"auto": " automatically", "manual": " by /compact"}
COMPACTED_SEVERAL = " {count} times"
COMPACTED_TOKENS = ": about {before:,} tokens became about {after:,}"


def claude_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def switched_on():
    """False only when the config file names this hook with false."""
    try:
        with open(CONFIG_FILE) as config:
            switches = json.load(config).get("hooks")
    except FileNotFoundError:
        return True
    return not isinstance(switches, dict) or switches.get("context-offer") is not False


def as_tokens(value):
    """A size as Claude Code takes one - 400000, "400000", "400k", "1M" - or None for anything
    else, `auto` and a size below the smallest Claude Code uses included."""
    if isinstance(value, str):
        match = SIZE_RE.match(value.strip())
        value = int(float(match.group(1)) * SIZE_UNITS[match.group(2).lower()]) if match else None
    if isinstance(value, bool) or not isinstance(value, int) or value < SMALLEST_SIZE:
        return None
    return value


def switched_off_by(variable):
    return (os.environ.get(variable) or "").strip().lower() in SWITCHED_ON


def compaction_limit(window_tokens):
    """The tokens at which the context is full, or None when no usable size is set where the
    hook can read one, and whether a compaction then comes by itself."""
    try:
        with open(os.path.join(claude_dir(), "settings.json")) as file:
            settings = json.load(file)
    except FileNotFoundError:
        settings = {}
    if settings.get("autoCompactEnabled") is False or switched_off_by("DISABLE_AUTO_COMPACT") \
            or switched_off_by("DISABLE_COMPACT"):
        return window_tokens, False
    per_model = settings.get("modelSettings")
    saved = [entry.get("autoCompactWindow") for entry in per_model.values()
             if isinstance(entry, dict)] if isinstance(per_model, dict) else []
    sizes = [as_tokens(size) for size in [
        os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW") or None,
        settings.get("autoCompactWindow"), *saved]]
    sizes = [size for size in sizes if size is not None]
    if not sizes:
        return None, True
    return min(*sizes, window_tokens), True


def state_file(session_id):
    return os.path.join(claude_dir(), STATE_FOLDER, f"{session_id}.json")


def read_state(session_id):
    """The hook's record of the session, or None when it has none yet."""
    try:
        with open(state_file(session_id)) as file:
            return json.load(file)
    except FileNotFoundError:
        return None


def write_state(session_id, state):
    """Replaces the file whole, so a reader never meets half of it."""
    folder = os.path.dirname(state_file(session_id))
    os.makedirs(folder, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as file:
        json.dump(state, file)
    os.replace(file.name, state_file(session_id))


def remove_stale(now):
    """Removes the file of every session that nothing wrote for a long time."""
    folder = os.path.join(claude_dir(), STATE_FOLDER)
    if not os.path.isdir(folder):
        return
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        try:
            if now - os.path.getmtime(path) > STALE_AFTER_DAYS * 86400:
                os.remove(path)
        except FileNotFoundError:
            # Another session's hook removed it between the listing and this line.
            continue


def log_lines(log_path):
    """The lines in the last READ_BYTES of the session's log, the newest first."""
    try:
        with open(log_path, "rb") as log:
            log.seek(0, os.SEEK_END)
            start = max(0, log.tell() - READ_BYTES)
            log.seek(start)
            lines = log.read().split(b"\n")
    except (FileNotFoundError, TypeError):
        return []
    if start:
        # The read began inside a line.
        lines = lines[1:]
    return reversed(lines)


def log_entry(line):
    """The entry a line of the log holds, or an empty one when it holds none."""
    try:
        entry = json.loads(line)
    except ValueError:
        # Claude Code can be writing the last line at this moment.
        return {}
    return entry if isinstance(entry, dict) else {}


def read_log(log_path):
    """From what is read of the log: the tokens of the last reply, or None when it holds none;
    whether it holds Claude Code's note that a goal was set; and the entries of its
    compactions, the newest first."""
    tokens, goal_set, compactions = None, False, []
    for line in log_lines(log_path):
        # Parsing is the cost of the read, so only a line that can hold something still
        # looked for is parsed.
        if COMPACTION_SUBTYPE.encode() not in line and GOAL_SET_NOTE.encode() not in line \
                and (tokens is not None or b'"usage"' not in line):
            continue
        entry = log_entry(line)
        if entry.get("type") == "system" and entry.get("subtype") == COMPACTION_SUBTYPE:
            compactions.append(entry)
        message = entry.get("message")
        if not isinstance(message, dict):
            continue
        usage = message.get("usage")
        if tokens is None and entry.get("type") == "assistant" and isinstance(usage, dict) \
                and not entry.get("isSidechain"):
            tokens = sum(usage.get(name) or 0 for name in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        content = message.get("content")
        if entry.get("type") == "user" and entry.get("isMeta") and isinstance(content, str) \
                and content.startswith(GOAL_SET_NOTE):
            goal_set = True
    return tokens, goal_set, compactions


def is_token_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def compaction_notice(compactions):
    """The message for these compactions, given the newest first: how the context was
    compacted, and the tokens before the oldest and after the newest when the log has both."""
    def recorded(entry):
        details = entry.get("compactMetadata")
        return details if isinstance(details, dict) else {}

    newest, oldest = recorded(compactions[0]), recorded(compactions[-1])
    how = COMPACTED_HOW.get(str(newest.get("trigger")), "") if len(compactions) == 1 \
        else COMPACTED_SEVERAL.format(count=len(compactions))
    before, after = oldest.get("preTokens"), newest.get("postTokens")
    tokens = COMPACTED_TOKENS.format(before=before, after=after) \
        if is_token_count(before) and is_token_count(after) else ""
    return COMPACTED.format(how=how, tokens=tokens)


def note_reply_end(payload, session_id, now):
    """Records, when a reply ends, how full the context is and whether anybody watches, and
    returns the message for the compactions since the last reply ended, or None."""
    state = read_state(session_id)
    first_run = state is None
    if first_run:
        remove_stale(now)
        state = {}
    before = dict(state)
    tokens, goal_set, compactions = read_log(payload.get("transcript_path"))
    # A session whose record names no compaction yet has reported none: every one in the
    # log came before the hook could tell me of it, and is passed over.
    reports = "newest_compaction" in state
    unreported = []
    for entry in compactions:
        if entry.get("uuid") == state.get("newest_compaction"):
            break
        unreported.append(entry)
    state["newest_compaction"] = compactions[0].get("uuid") if compactions \
        else state.get("newest_compaction")
    if goal_set:
        state["goal_set"] = True
    state["scheduled"] = bool(payload.get("session_crons"))
    window = (payload.get("context_window") or {}).get("context_window_size")
    if tokens is not None and isinstance(window, int) and not isinstance(window, bool) \
            and window > 0:
        limit, compacts = compaction_limit(window)
        used = None if limit is None else tokens * 100 / limit
        state.update(used=used, tokens=tokens, limit=limit, compacts=compacts)
        if used is not None and used < OFFER_AT_PERCENT:
            # A reply that ends below the mark makes the line due again, so a line a stale
            # reading drew never stands in for the one due when the context fills again.
            state["said"] = False
    if first_run or state != before:
        write_state(session_id, state)
    return compaction_notice(unreported) if reports and unreported else None


def sets_goal(typed):
    match = GOAL_RE.search(typed) if typed.startswith(("/goal", "<command-name>")) else None
    condition = (match.group(1) or match.group(2) or "").strip() if match else ""
    return bool(condition) and condition.lower() not in GOAL_CLEARS


def reminder_for(prompt, session_id):
    """The line to put beside this prompt, or None; records what the prompt changed."""
    typed = "" if NOT_TYPED_RE.search(prompt) else prompt.strip()
    state = read_state(session_id) or {}
    if state.get("goal_set"):
        return None
    if sets_goal(typed) or (not typed and GOAL_CHECK_IN in prompt):
        write_state(session_id, {**state, "goal_set": True})
        return None
    used = state.get("used")
    if not typed or state.get("scheduled") or used is None or used < OFFER_AT_PERCENT \
            or state.get("said"):
        return None
    write_state(session_id, {**state, "said": True})
    ahead = COMPACTION_NEAR if state["compacts"] else NOTHING_COMPACTS
    return REMINDER.format(ahead=ahead.format(used=round(used)))


def main():
    payload = json.load(sys.stdin)
    prompt, session_id = payload.get("prompt"), payload.get("session_id")
    if not isinstance(session_id, str) or not SESSION_ID_RE.match(session_id) \
            or not switched_on():
        return
    if payload.get("hook_event_name") == "Stop":
        notice = note_reply_end(payload, session_id, time.time())
        if notice:
            print(json.dumps({"systemMessage": notice}))
        return
    if not isinstance(prompt, str):
        return
    reminder = reminder_for(prompt, session_id)
    if reminder:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": reminder}}))


def room():
    """Prints how full this session's context was when its last reply ended."""
    session_id = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not SESSION_ID_RE.match(session_id):
        print("The room left is not known: CLAUDE_CODE_SESSION_ID names no session.")
        return
    state = read_state(session_id) or {}
    if state.get("tokens") is None:
        print("The room left is not known: no reply of this session has ended since the hook "
              "started.")
        return
    if state.get("used") is None:
        print(f"The room left is not known: about {state['tokens']} tokens are in the context, "
              "and no usable auto-compact size is set where the hook reads one, so it gives "
              "no warning either.")
        return
    limit = ("the automatic compaction limit" if state["compacts"]
             else "the whole context window, since automatic compaction is off")
    print(f"The context is {round(state['used'])}% full, counted against {limit}: about "
          f"{state['tokens']} tokens are in it, and about "
          f"{max(0, state['limit'] - state['tokens'])} more fit.")


def selftest():
    ok = True

    def check(name, got, expected):
        nonlocal ok
        if got != expected:
            ok = False
            print(f"FAIL {name}: got {got!r}, expected {expected!r}")

    def reply(tokens, sidechain=False):
        return {"type": "assistant", "isSidechain": sidechain,
                "message": {"role": "assistant", "content": [{"type": "text", "text": "hi"}],
                            "usage": {"input_tokens": 2, "cache_creation_input_tokens": 8,
                                      "cache_read_input_tokens": tokens - 10,
                                      "output_tokens": 5}}}

    def goal_note(meta=True):
        return {"type": "user", "isMeta": meta,
                "message": {"role": "user", "content": GOAL_SET_NOTE + ': "all tests pass"'}}

    report = ('<agent-message from="a1">\n[Subagent hand-back] The text below is the final '
              "report of a subagent.\n  done\n</agent-message>")
    framed = ('Another Claude session sent a message:\n' + report
              + '\n\nThat "other Claude session" is an agent working for you.')
    notice = "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n</task-notification>"
    check_in = ("<task-notification>\n<summary>Goal check-in: background work still running"
                "</summary>\n</task-notification>")
    recorded_goal = ("<command-name>/goal</command-name>\n<command-message>goal</command-message>\n"
                     "<command-args>all tests pass</command-args>")

    global CONFIG_FILE
    config_file, config_dir = CONFIG_FILE, os.environ.get("CLAUDE_CONFIG_DIR")

    class Session:
        """A throwaway Claude Code folder with one session's log in it."""

        def __init__(self, settings=None):
            self.home = tempfile.TemporaryDirectory()
            os.environ["CLAUDE_CONFIG_DIR"] = self.home.name
            self.log = os.path.join(self.home.name, "log.jsonl")
            open(self.log, "w").close()
            if settings is not None:
                with open(os.path.join(self.home.name, "settings.json"), "w") as file:
                    json.dump(settings, file)

        def logs(self, *entries):
            with open(self.log, "a") as file:
                for entry in entries:
                    file.write((entry if isinstance(entry, str) else json.dumps(entry)) + "\n")

        def ends(self, tokens=None, session_id="s1", jobs=(), now=1000.0, window=1000000):
            if tokens is not None:
                self.logs(reply(tokens))
            return note_reply_end(
                {"transcript_path": self.log, "session_crons": list(jobs),
                 "context_window": {"context_window_size": window}}, session_id, now)

        def says(self, prompt="hello", session_id="s1"):
            return reminder_for(prompt, session_id)

        def said(self, prompt="hello", session_id="s1"):
            return self.says(prompt, session_id) is not None

    limit = {"autoCompactEnabled": True, "autoCompactWindow": 900000}

    session = Session(limit)
    check("a prompt before any reply ended is quiet", session.said(), False)
    session.ends(450000)
    check("half full is quiet", session.said(), False)
    check("the reading is the last reply's tokens against the limit in the settings",
          (read_state("s1")["tokens"], read_state("s1")["limit"], read_state("s1")["used"]),
          (450000, 900000, 50.0))
    session.ends(720000)
    check("another agent's report is passed over", session.said(report), False)
    check("so is one with lines around its tags", session.said(framed), False)
    check("so is a notice that background work ended", session.said(notice), False)
    check("at the mark a typed prompt gets the line, and a compaction is what is ahead",
          session.says(), REMINDER.format(
              ahead="The context is 80% of the way to an automatic compaction."))
    check("once", session.said(), False)
    session.ends(800000)
    check("a reply that ends still nearly full brings no second line", session.said(), False)
    session.ends(100000)
    check("a reply that ends below the mark is quiet", session.said(), False)
    session.ends(850000)
    check("and nearly full again gets the line again", session.said(), True)
    session.ends(100000, jobs=[{"id": "1"}])
    session.ends(880000, jobs=[{"id": "1"}])
    check("a session with a scheduled job is quiet", session.said("say hi"), False)
    session.ends(880000)
    check("and the first typed prompt after the job ends gets the line", session.said(), True)
    session.logs(reply(100000, sidechain=True), "{half a line")
    session.ends()
    check("a subagent's reply and a line caught half written leave the reading as it was",
          read_state("s1")["tokens"], 880000)

    near = "The context is 90% of the way to an automatic compaction."
    off = ("The context is 90% full and automatic compaction is off: nothing will compact it, "
           "and the session stops when it fills, until I run /compact.")
    variables = ("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "DISABLE_AUTO_COMPACT", "DISABLE_COMPACT")
    kept = {name: os.environ.pop(name, None) for name in variables}
    for name, settings, variable, tokens, expected in [
        ("with automatic compaction off, the whole window is the limit and nothing compacts",
         {"autoCompactEnabled": False, "autoCompactWindow": 900000}, None, 900000, off),
        ("a variable that switches automatic compaction off does the same",
         {"autoCompactWindow": 900000}, ("DISABLE_AUTO_COMPACT", "1"), 900000, off),
        ("so does the variable that switches all compaction off",
         {"autoCompactWindow": 900000}, ("DISABLE_COMPACT", "1"), 900000, off),
        ("a switch-off variable set to 0 leaves the size in charge",
         {"autoCompactWindow": 900000}, ("DISABLE_AUTO_COMPACT", "0"), 810000, near),
        ("with no size in the settings there is no line", {}, None, 900000, None),
        ("with no settings file there is no line", None, None, 900000, None),
        ("a size too small for Claude Code to use gives no line", {"autoCompactWindow": 5000},
         None, 900000, None),
        ("a size too small is left out beside a usable one",
         {"autoCompactWindow": 900000, "modelSettings": {"model-a": {"autoCompactWindow": 5000}}},
         None, 810000, near),
        ("auto saved for a model, with no other size set, gives no line",
         {"modelSettings": {"model-a": {"autoCompactWindow": "auto"}}}, None, 900000, None),
        ("a limit above the window counts as the window", {"autoCompactWindow": 5000000}, None,
         900000, near),
        ("a smaller size saved for any model is the one counted against",
         {"autoCompactWindow": 900000, "modelSettings": {"model-a": {"autoCompactWindow": 400000},
                                                         "model-b": {"effortLevel": "high"}}},
         None, 360000, near),
        ("a size saved for a model counts with no general size set",
         {"modelSettings": {"model-a[1m]": {"autoCompactWindow": "400k"}}}, None, 360000, near),
        ("auto saved for a model is left out, and the general size is counted against",
         {"autoCompactWindow": 900000, "modelSettings": {"model-a": {"autoCompactWindow": "auto"}}},
         None, 810000, near),
        ("a smaller size in the variable is the one counted against",
         {"autoCompactWindow": 900000}, ("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "200k"), 180000, near),
        ("a larger size in the variable leaves the smaller setting in charge",
         {"autoCompactWindow": 400000}, ("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "1M"), 360000, near),
        ("a variable that holds no usable size is left out, as Claude Code leaves it out",
         {"autoCompactWindow": 900000}, ("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "200"), 810000, near),
    ]:
        session = Session(settings)
        if variable:
            os.environ[variable[0]] = variable[1]
        session.ends(tokens)
        check(name, session.says(), expected and REMINDER.format(ahead=expected))
        if variable:
            del os.environ[variable[0]]
    for name, value in kept.items():
        if value is not None:
            os.environ[name] = value

    for name, prompt, marks in [
        ("a goal marks the session", "/goal all tests pass", True),
        ("a goal as Claude Code records a built-in command marks it", recorded_goal, True),
        ("a goal's check-in marks it", check_in, True),
        ("a recorded goal removal marks nothing",
         "<command-name>/goal</command-name>\n<command-args>clear</command-args>", False),
        ("removing a goal marks nothing", "/goal clear", False),
        ("a goal typed beside another agent's report marks nothing",
         report + "\n/goal all tests pass", False),
        ("a bare /goal marks nothing", "/goal", False),
        ("a word that starts with goal marks nothing", "/goalkeeper is the name", False),
        ("a goal named mid-sentence marks nothing", "set /goal all tests pass", False),
    ]:
        session = Session(limit)
        session.ends(850000)
        typed = not NOT_TYPED_RE.search(prompt)
        check(name + ": the prompt itself", session.said(prompt), typed and not marks)
        check(name + ": the next prompt", session.said(), not typed and not marks)
        session.ends(100000)
        session.ends(850000)
        check(name + ", after a compaction too", session.said(), not marks)

    session = Session(limit)
    session.logs(goal_note())
    session.ends(850000)
    check("a goal set before the hook first ran is found in the log", session.said(), False)

    session = Session(limit)
    session.ends(100000)
    session.logs(goal_note())
    session.ends(850000)
    check("a goal set later is found at the next reply's end", session.said(), False)

    session = Session(limit)
    session.logs(goal_note(meta=False),
                 {"type": "assistant", "message": {"role": "assistant", "content": [
                     {"type": "text", "text": GOAL_SET_NOTE + " is how the note begins"}]}})
    session.ends(850000)
    check("the note's words in a message somebody wrote mark nothing", session.said(), True)

    def compaction(uuid, trigger="auto", before=900000, after=40000):
        return {"type": "system", "subtype": COMPACTION_SUBTYPE, "uuid": uuid,
                "compactMetadata": {"trigger": trigger, "preTokens": before,
                                    "postTokens": after}}

    session = Session(limit)
    session.logs(compaction("c1"))
    check("a compaction from before the hook first ran is not reported",
          session.ends(40000), None)
    check("a reply with no compaction in it reports nothing", session.ends(850000), None)
    session.logs(compaction("c2"))
    check("a compaction that came by itself is reported with its tokens", session.ends(40000),
          "⚠️ The context was compacted automatically since the last reply ended: about 900,000 "
          "tokens became about 40,000.")
    check("once", session.ends(50000), None)
    session.logs(compaction("c3", trigger="manual", before=300000, after=20000))
    check("one I ran is reported as mine", session.ends(20000),
          "⚠️ The context was compacted by /compact since the last reply ended: about 300,000 "
          "tokens became about 20,000.")
    session.logs(compaction("c4", before=910000, after=45000), reply(880000),
                 compaction("c5", before=905000, after=50000))
    check("several in one reply are counted, from the first's tokens to the last's",
          session.ends(60000),
          "⚠️ The context was compacted 2 times since the last reply ended: about 910,000 tokens "
          "became about 50,000.")
    session.logs({"type": "system", "subtype": COMPACTION_SUBTYPE, "uuid": "c6"})
    check("one whose entry holds no tokens is reported without them", session.ends(60000),
          "⚠️ The context was compacted since the last reply ended.")
    session.logs({"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "text", "text": json.dumps(compaction("c7"))}]}})
    check("a compaction entry quoted in a message somebody wrote reports nothing",
          session.ends(60000), None)
    session.logs(compaction("c8"), "x" * (READ_BYTES // 2))
    check("one with a long stretch of log after it is still found",
          session.ends(60000) is not None, True)
    session.logs(compaction("c9"), "x" * READ_BYTES)
    check("one further back than the hook reads is missed", session.ends(60000), None)

    session = Session(limit)
    session.logs(compaction("c1"))
    write_state("s1", {"used": 50.0})
    check("a session the hook recorded before it reported compactions reports no old one",
          session.ends(40000), None)
    session.logs(compaction("c2"))
    check("and reports the next", session.ends(40000) is not None, True)

    session = Session(limit)
    session.ends(850000, session_id="old", now=0.0)
    os.utime(state_file("old"), (0, 0))
    session.ends(850000, session_id="live", now=0.0)
    day = 86400
    os.utime(state_file("live"), ((STALE_AFTER_DAYS - 1) * day, (STALE_AFTER_DAYS - 1) * day))
    session.ends(850000, session_id="new", now=(STALE_AFTER_DAYS + 1) * day)
    check("a new session removes the file of one long unwritten, and no other",
          sorted(os.listdir(os.path.dirname(state_file("new")))), ["live.json", "new.json"])

    def run(function, payload=None):
        stdin, stdout = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(json.dumps(payload)), io.StringIO()
        try:
            function()
            return sys.stdout.getvalue().strip()
        finally:
            sys.stdin, sys.stdout = stdin, stdout

    session = Session(limit)
    CONFIG_FILE = os.path.join(session.home.name, "missing.json")
    session.logs(reply(850000))
    stop = {"hook_event_name": "Stop", "session_id": "s2", "transcript_path": session.log,
            "session_crons": [], "context_window": {"context_window_size": 1000000}}
    check("the end of a reply with no compaction prints nothing", run(main, stop), "")
    session.logs(compaction("c1"), reply(850000))
    check("the end of a reply the context was compacted in prints a message for me",
          json.loads(run(main, stop)),
          {"systemMessage": "⚠️ The context was compacted automatically since the last reply "
                            "ended: about 900,000 tokens became about 40,000."})
    check("a missing prompt is quiet", run(main, {"session_id": "s2"}), "")
    check("a session id that is no plain id is refused",
          run(main, {"prompt": "hello", "session_id": "../s2"}), "")
    out = run(main, {"prompt": "hello", "session_id": "s2"})
    check("the line is printed as added context",
          json.loads(out)["hookSpecificOutput"]["additionalContext"], REMINDER.format(
              ahead="The context is 94% of the way to an automatic compaction."))
    check("the end of a reply whose log is missing prints nothing and keeps the reading",
          (run(main, {**stop, "transcript_path": session.log + ".gone"}),
           read_state("s2")["tokens"]), ("", 850000))
    check("no file is written under a refused session id",
          os.listdir(os.path.dirname(state_file("s2"))), ["s2.json"])

    CONFIG_FILE = os.path.join(session.home.name, "config.json")
    for name, config, expected in [
        ("a config that names the hook with false turns it off",
         {"hooks": {"context-offer": False}}, False),
        ("a config that leaves the hook out leaves it on", {"hooks": {"other": False}}, True),
    ]:
        with open(CONFIG_FILE, "w") as file:
            json.dump(config, file)
        session.ends(100000, session_id="s3")
        session.ends(850000, session_id="s3")
        check(name, bool(run(main, {"prompt": "hello", "session_id": "s3"})), expected)
    CONFIG_FILE = os.path.join(session.home.name, "missing.json")

    session_id = os.environ.get("CLAUDE_CODE_SESSION_ID")
    for name, room_session, settings, tokens, expected in [
        ("the room of a session with no reply ended is not known", "s4", limit, None,
         "The room left is not known: no reply of this session has ended since the hook "
         "started."),
        ("the room of a session id that is no plain id is not known", "../s4", limit, None,
         "The room left is not known: CLAUDE_CODE_SESSION_ID names no session."),
        ("the room of a session with no size set says so", "s8", {}, 300000,
         "The room left is not known: about 300000 tokens are in the context, and no usable "
         "auto-compact size is set where the hook reads one, so it gives no warning either."),
        ("the room is the tokens that still fit under the limit", "s5", limit, 720000,
         "The context is 80% full, counted against the automatic compaction limit: about "
         "720000 tokens are in it, and about 180000 more fit."),
        ("past the limit no room is left", "s6", limit, 936000,
         "The context is 104% full, counted against the automatic compaction limit: about "
         "936000 tokens are in it, and about 0 more fit."),
        ("with automatic compaction off the room is counted against the window", "s7",
         {"autoCompactEnabled": False}, 900000,
         "The context is 90% full, counted against the whole context window, since automatic "
         "compaction is off: about 900000 tokens are in it, and about 100000 more fit."),
    ]:
        session = Session(settings)
        if tokens is not None:
            session.ends(tokens, session_id=room_session)
        os.environ["CLAUDE_CODE_SESSION_ID"] = room_session
        check(name, run(room), expected)
    os.environ.pop("CLAUDE_CODE_SESSION_ID")
    if session_id is not None:
        os.environ["CLAUDE_CODE_SESSION_ID"] = session_id

    CONFIG_FILE = config_file
    os.environ.pop("CLAUDE_CONFIG_DIR")
    if config_dir is not None:
        os.environ["CLAUDE_CONFIG_DIR"] = config_dir
    print("selftest passed" if ok else "selftest FAILED")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    try:
        room() if sys.argv[1:] == ["--room"] else main()
    except Exception as error:  # noqa: BLE001 - any failure of the hook must exit 1, never 2
        print(f"context-offer: {error!r}", file=sys.stderr)
        sys.exit(1)
