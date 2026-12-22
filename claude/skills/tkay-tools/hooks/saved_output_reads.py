#!/usr/bin/env python3
"""PreToolUse hook on Read: sends back, once, a read of a whole saved tool output.

When a tool prints more than a reply can hold, Claude Code saves the output to a file in a
`tool-results` folder under the session's project folder and shows only its start. A read
of that whole file puts all of it into the context, where a search of it or a part of it
usually answers the question.

A Read of such a file that names no `offset` and no `limit` is denied the first time a
session asks for it, with a reason that says to search the file or to read a part of it.
The session can always have the whole file: the path is kept in the session's state file,
one JSON string per line in the `saved-output-reads` folder under the Claude Code config
folder, and the same read asked again passes. A read that names a range always passes.

The path is written before the deny is answered, and a failure of the hook's own exits
non-zero with no answer, which lets the read through. So no read is denied twice, and none
by a broken hook.

Config, `~/.config/<skill>.json`: `hooks.saved_output_reads` switches it off. A config
that fails to load leaves it on.

`saved_output_reads.py --selftest` runs its cases.
"""

import json
import os
import sys

from hook_support import (DENY, ConfigError, answer, claude_dir, config_path, load_config,
                          read_lines, state_path)

HOOK = "saved_output_reads"
FOLDER = "saved-output-reads"
SAVED_OUTPUTS = "tool-results"
REASON = ("This file is a saved tool output, and a read of all of it puts all of it into the "
          "context. Search it for what you need, or read a part of it with offset and limit. "
          "If you do need the whole file, ask for this same read again: it passes the second "
          "time.")


def saved_output(path):
    """Whether path is a file in a `tool-results` folder under the config folder's projects."""
    projects = os.path.realpath(os.path.join(claude_dir(), "projects"))
    folder = os.path.dirname(os.path.realpath(path))
    if os.path.commonpath([projects, folder]) != projects:
        return False
    return SAVED_OUTPUTS in os.path.relpath(folder, projects).split(os.sep)


def whole_read(tool_input):
    return tool_input.get("offset") is None and tool_input.get("limit") is None


def remember(session_id, line):
    file = state_path(FOLDER, session_id)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "a") as f:
        f.write(line + "\n")


def decide(payload, config_file=None):
    """The deny for a session's first whole read of a saved tool output, as (DENY, reason),
    or None."""
    tool_input = payload.get("tool_input")
    if payload.get("tool_name") != "Read" or not isinstance(tool_input, dict):
        return None
    path = tool_input.get("file_path")
    if not isinstance(path, str) or not whole_read(tool_input) or not saved_output(path):
        return None
    try:
        if not load_config(config_file or config_path(__file__)).switched_on(HOOK):
            return None
    except ConfigError:
        pass
    session_id = payload.get("session_id")
    line = json.dumps(os.path.realpath(path))
    if line in read_lines(FOLDER, session_id):
        return None
    remember(session_id, line)
    return DENY, REASON


def selftest():
    import tempfile

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    saved = os.environ.get("CLAUDE_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CLAUDE_CONFIG_DIR"] = tmp
        config = os.path.join(tmp, "config.json")
        with open(config, "w") as f:
            json.dump({}, f)
        outputs = os.path.join(tmp, "projects", "some-project", "some-session", SAVED_OUTPUTS)
        elsewhere = os.path.join(tmp, "elsewhere", SAVED_OUTPUTS)
        os.makedirs(outputs)
        os.makedirs(elsewhere)

        def read(path, session="s1", **ranges):
            got = decide({"session_id": session, "tool_name": "Read",
                          "tool_input": {"file_path": path, **ranges}}, config)
            return got[0] if got else None

        first = os.path.join(outputs, "first.txt")
        check("the first whole read of a saved output is denied", read(first), DENY)
        check("the same read asked again passes", read(first), None)
        check("and passes every time after", read(first), None)
        check("another session is denied its own first read", read(first, session="s2"), DENY)

        ranged = os.path.join(outputs, "ranged.txt")
        check("a read with a limit passes", read(ranged, limit=50), None)
        check("a read with an offset passes", read(ranged, offset=200), None)
        check("a ranged read is not remembered as the first whole read", read(ranged), DENY)

        nulls = os.path.join(outputs, "nulls.txt")
        check("an offset and a limit of null are a whole read",
              read(nulls, offset=None, limit=None), DENY)

        nested = os.path.join(outputs, "deeper", "nested.txt")
        check("a file in a folder below the saved outputs is one too", read(nested), DENY)

        spaced = os.path.join(outputs, "trailing space.txt ")
        check("a path that ends in a space is denied once",
              (read(spaced), read(spaced)), (DENY, None))

        check("a file beside the saved outputs passes",
              read(os.path.join(os.path.dirname(outputs), "notes.txt")), None)
        check("a tool-results folder outside the config folder passes",
              read(os.path.join(elsewhere, "out.txt")), None)
        check("another tool passes",
              decide({"session_id": "s1", "tool_name": "Bash",
                      "tool_input": {"command": f"cat {first}"}}, config), None)
        check("a Read with no path passes",
              decide({"session_id": "s1", "tool_name": "Read", "tool_input": {}}, config), None)
        check("a Read with no input passes",
              decide({"session_id": "s1", "tool_name": "Read"}, config), None)

        got = answer({}, decide({"session_id": "s3", "tool_name": "Read",
                                 "tool_input": {"file_path": first}}, config))
        check("the deny is a PreToolUse answer with the reason",
              (got["hookSpecificOutput"]["permissionDecision"],
               got["hookSpecificOutput"]["permissionDecisionReason"]), (DENY, REASON))

        try:
            decide({"tool_name": "Read", "tool_input": {"file_path": first}}, config)
            raised = False
        except ValueError:
            raised = True
        check("a payload with no session raises, so the read is not denied", raised, True)

        with open(config, "w") as f:
            json.dump({"hooks": {HOOK: False}}, f)
        check("switched off passes", read(os.path.join(outputs, "off.txt")), None)
        with open(config, "w") as f:
            f.write("{not json")
        check("a broken config leaves it on", read(os.path.join(outputs, "broken.txt")), DENY)
    if saved is None:
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
    else:
        os.environ["CLAUDE_CONFIG_DIR"] = saved
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    hook_payload = json.load(sys.stdin)
    hook_answer = answer(hook_payload, decide(hook_payload))
    if hook_answer is not None:
        json.dump(hook_answer, sys.stdout)
