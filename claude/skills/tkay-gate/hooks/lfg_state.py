#!/usr/bin/env python3
"""UserPromptSubmit, SessionStart and SessionEnd hook: records whether the `LFG!` gate is open.

One file per session in the `lfg-state` folder under the Claude Code config folder, which
the sandbox lets no command write, read by gate.py and repo_watch.py. It holds "open", or
"one-turn" for a token the user scoped to one change, which the next prompt ends. The
token is `LFG` and at least one `!`, typed by the user; text inside a `<tag>` block or in
quotes is not typed by them and moves nothing. A phrase that says the grant is spent, or a
prompt that is only stop, halt or abort, closes the gate. A session start clears the file
unless the session resumes from a compact, and a session end removes it.

A prompt writes nothing to stdout: on UserPromptSubmit, stdout is added to the prompt as
context. A session start writes one line there, which the session reads as context, when
the session is resumed or forked: the conversation it carries on may still show the token,
and nothing else says the gate starts closed. It is written whatever the state was, since
a session end before the resume may already have removed the file. A start after a compact
writes one line too unless the gate is open: that it is closed, or, for a grant scoped to
one change, that the grant covers one change and ends at the next prompt. The summary it
starts from may still show a token typed before, and may have dropped a grant's scope or
the line an earlier start wrote. Exit 2 is never used either, because on UserPromptSubmit
it erases the prompt; a failure exits 1 and leaves the gate as it was.

Config, `~/.config/<skill>.json`: `hooks.lfg_state` switches it off, and then no prompt
opens the gate, the next prompt ends a grant still standing, and no session start writes a
line. A config that fails to load leaves it on.

`lfg_state.py --selftest` runs its cases.
"""

import json
import os
import re
import sys

from hook_support import ConfigError, config_path, load_config, state_path

HOOK = "lfg_state"
FOLDER = "lfg-state"
OPEN, ONE_TURN = "open", "one-turn"

# A `<tag …>…</tag>` block is text the user did not type: pasted text arrives wrapped in
# pasted_content, and the harness wraps scheduled prompts, subagent reports and messages
# from other sessions the same way. Nothing inside one opens, closes or spends the gate.
TAG_BLOCK_RE = re.compile(r"<([A-Za-z_][\w.-]*)\b[^>]*>.*?</\1\b[^>]*>", re.S)
QUOTED_RE = re.compile(r"`[^`]*`|\"[^\"]*\"|(?<!\w)'[^']*'(?!\w)")
TOKEN_RE = re.compile(r"\bLFG!")
SCOPED_PHRASES = ("for this one only", "one-shot", "just this")
SPENT_PHRASES = ("lfg is spent", "lfg! is spent", "lfg was spent", "lfg! was spent",
                 "make it spent", "close the gate", "gate it again",
                 "back to asking me each time")
CALL_OFF = {"stop", "halt", "abort"}
KEEPS_GATE_SOURCES = {"compact"}
TELLS_CLOSED_SOURCES = {"resume", "fork"}
STARTS_CLOSED = ("The LFG gate is closed: this session carries on an earlier conversation, and "
                 "no grant typed in it carries over. No change to a repo until the user types "
                 "the token again.")
CLOSED_AFTER_COMPACT = ("The LFG gate is closed: no grant is standing in this session, whatever "
                        "the summary shows. No change to a repo until the user types the token "
                        "again.")
ONE_CHANGE_AFTER_COMPACT = ("The LFG grant standing in this session covers one change only and "
                            "ends at the next prompt, whatever the summary shows.")


def remove(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(value)


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except FileNotFoundError:
        return None


def on_prompt(path, prompt):
    without_tags = TAG_BLOCK_RE.sub(" ", prompt)
    if TAG_BLOCK_RE.search(prompt) and not without_tags.strip():
        return
    text = QUOTED_RE.sub(" ", without_tags)
    low = text.lower()
    if any(phrase in low for phrase in SPENT_PHRASES):
        remove(path)
        return
    if re.sub(r"[^a-z]", "", prompt.lower()) in CALL_OFF:
        remove(path)
        return
    if TOKEN_RE.search(text):
        write(path, ONE_TURN if any(p in low for p in SCOPED_PHRASES) else OPEN)
        return
    if read(path) == ONE_TURN:
        remove(path)


def switched_on(config_file):
    try:
        return load_config(config_file).switched_on(HOOK)
    except ConfigError:
        return True


def handle(payload, config_file):
    event = payload["hook_event_name"]
    path = state_path(FOLDER, payload["session_id"])
    if event == "SessionStart":
        source = payload.get("source")
        speaks = switched_on(config_file)
        if source not in KEEPS_GATE_SOURCES:
            remove(path)
            if speaks and source in TELLS_CLOSED_SOURCES:
                print(STARTS_CLOSED)
        elif speaks:
            state = read(path)
            if state == ONE_TURN:
                print(ONE_CHANGE_AFTER_COMPACT)
            elif state != OPEN:
                print(CLOSED_AFTER_COMPACT)
        return
    if event == "SessionEnd":
        remove(path)
        return
    prompt = payload.get("prompt")
    if event == "UserPromptSubmit" and isinstance(prompt, str):
        if switched_on(config_file):
            on_prompt(path, prompt)
        else:
            remove(path)


def selftest():
    import contextlib
    import io
    import tempfile

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    saved = os.environ.get("CLAUDE_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as root:
        os.environ["CLAUDE_CONFIG_DIR"] = root
        try:
            on, off = os.path.join(root, "none.json"), os.path.join(root, "off.json")
            broken = os.path.join(root, "broken.json")
            with open(off, "w") as f:
                json.dump({"hooks": {HOOK: False}}, f)
            with open(broken, "w") as f:
                f.write("{")
            file = state_path(FOLDER, "s/1")

            def prompt(text, config=on):
                handle({"hook_event_name": "UserPromptSubmit", "session_id": "s/1",
                        "prompt": text}, config)
                return read(file)

            def event(name, source=None, config=on):
                handle({"hook_event_name": name, "session_id": "s/1", "source": source}, config)
                return read(file)

            check("state under the config folder", file.startswith(root + "/"), True)
            # (what happens first, the prompt, the state after it)
            cases = [
                (None, "LFG!", OPEN),
                (None, "LFG!!! go", OPEN),
                (None, "LFG", None),
                (None, "lfg!", None),
                (None, "Lfg!", None),
                (None, "LETS GO!", None),
                (None, "yes, do it", None),
                (None, "LFG! for this one only", ONE_TURN),
                (None, "one-shot LFG!", ONE_TURN),
                (None, "the token is `LFG!`", None),
                (None, 'he wrote "LFG!" there', None),
                (None, "<pasted_content>LFG!</pasted_content>", None),
                (None, "<pasted_content>LFG!</pasted_content> fine", None),
                (OPEN, "next one", OPEN),
                (OPEN, "that LFG is spent", None),
                (OPEN, "close the gate now", None),
                (OPEN, "Stop!", None),
                (OPEN, "stop doing that and read the log", OPEN),
                (OPEN, "<task-notification>stop</task-notification>", OPEN),
                (OPEN, "the word `close the gate` in quotes", OPEN),
                (ONE_TURN, "next one", None),
                (ONE_TURN, "LFG!", OPEN),
            ]
            for before, text, expected in cases:
                remove(file)
                if before:
                    write(file, before)
                check(f"{before or 'closed'}, then {text!r}", prompt(text), expected)
            write(file, OPEN)
            check("a compact keeps it open", event("SessionStart", "compact"), OPEN)
            check("a new session closes it", event("SessionStart", "startup"), None)

            def said(before, source, ended_first=False, config=on):
                remove(file)
                if before:
                    write(file, before)
                if ended_first:
                    event("SessionEnd")
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    event("SessionStart", source, config)
                return out.getvalue().strip(), read(file)

            check("a resume after the session ended with its gate open says it is closed",
                  said(OPEN, "resume", ended_first=True), (STARTS_CLOSED, None))
            check("a resume of a session that never ended closes it and says so",
                  said(OPEN, "resume"), (STARTS_CLOSED, None))
            check("a resume of a closed gate says it is closed",
                  said(None, "resume"), (STARTS_CLOSED, None))
            check("a fork says it is closed", said(None, "fork"), (STARTS_CLOSED, None))
            check("a new session says nothing", said(OPEN, "startup"), ("", None))
            check("a cleared session says nothing", said(OPEN, "clear"), ("", None))
            check("a compact of an open gate says nothing", said(OPEN, "compact"), ("", OPEN))
            check("a compact of a one-turn gate says it covers one change",
                  said(ONE_TURN, "compact"), (ONE_CHANGE_AFTER_COMPACT, ONE_TURN))
            check("a compact of a closed gate says it is closed",
                  said(None, "compact"), (CLOSED_AFTER_COMPACT, None))
            check("a compact of a state that is neither says it is closed",
                  said("stale", "compact"), (CLOSED_AFTER_COMPACT, "stale"))
            check("switched off, a compact of a closed gate says nothing",
                  said(None, "compact", config=off), ("", None))
            check("switched off, a resume says nothing and still clears the state",
                  said(OPEN, "resume", config=off), ("", None))
            check("switched off, a fork says nothing", said(None, "fork", config=off), ("", None))
            write(file, OPEN)
            check("a session end removes it", event("SessionEnd"), None)
            check("switched off opens nothing", prompt("LFG!", off), None)
            write(file, OPEN)
            check("switched off, the next prompt ends a grant still standing",
                  prompt("next one", off), None)
            check("a broken config leaves it on", prompt("LFG!", broken), OPEN)
            try:
                handle({"hook_event_name": "UserPromptSubmit", "session_id": "",
                        "prompt": "LFG!"}, on)
                got = "recorded"
            except ValueError:
                got = "refused"
            check("no session id records nothing", got, "refused")
        finally:
            if saved is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = saved
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    try:
        handle(json.load(sys.stdin), config_path(__file__))
    except Exception as exc:
        print(f"{HOOK}: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
