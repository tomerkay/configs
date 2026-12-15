#!/usr/bin/env python3
"""PermissionRequest hook: records each permission prompt a session is about to show.

A session never sees its own prompts: an approved one leaves no trace in what it reads, so
it cannot say afterwards which of its commands stopped for the user. This hook keeps that
record, one file per session in the `permission-prompts` folder under the Claude Code
config folder, one JSON object per line:

    when    the local time the prompt came up
    tool    the tool that asked
    mode    the session's permission mode
    cwd     the session's working directory
    asked   what was asked: a Bash command, a file tool's path, or the tool's input

It decides nothing and prints nothing, so the prompt comes up exactly as it would without
it, and a failure of its own never stops a call: it exits non-zero and writes no line.

Config, `~/.config/<skill>.json`: `hooks.prompt_log` switches it off. A config that fails
to load leaves it on.

`prompt_log.py --selftest` runs its cases.
"""

import json
import os
import sys
import time

from hook_support import PATH_FIELD, ConfigError, config_path, load_config, state_path

HOOK = "prompt_log"
FOLDER = "permission-prompts"
# What one line keeps of a long command or input: enough to tell which call it was.
ASKED_LIMIT = 2000


def asked(tool_name, tool_input):
    """What the prompt was about, as one string."""
    if not isinstance(tool_input, dict):
        return ""
    if tool_name == "Bash" and isinstance(tool_input.get("command"), str):
        return tool_input["command"]
    path = tool_input.get(PATH_FIELD.get(tool_name, ""))
    if isinstance(path, str):
        return path
    return json.dumps(tool_input, ensure_ascii=False, sort_keys=True)


def entry(payload, now):
    tool_name = payload.get("tool_name") or ""
    return {
        "when": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
        "tool": tool_name,
        "mode": payload.get("permission_mode") or "",
        "cwd": payload.get("cwd") or "",
        "asked": asked(tool_name, payload.get("tool_input"))[:ASKED_LIMIT],
    }


def record(payload, now, config_file=None):
    """Append the prompt's line to its session's file. False when the hook is off."""
    try:
        if not load_config(config_file or config_path(__file__)).switched_on(HOOK):
            return False
    except ConfigError:
        pass
    path = state_path(FOLDER, payload.get("session_id"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(entry(payload, now), ensure_ascii=False) + "\n")
    return True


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

        def lines(session):
            try:
                with open(os.path.join(tmp, FOLDER, session)) as f:
                    return [json.loads(line) for line in f]
            except FileNotFoundError:
                return []

        base = {"session_id": "s1", "permission_mode": "auto", "cwd": "/work"}
        record({**base, "tool_name": "Bash", "tool_input": {"command": "rm -r build"}}, 0, config)
        record({**base, "tool_name": "Edit", "tool_input": {"file_path": "/work/a.go"}}, 0, config)
        record({**base, "tool_name": "mcp__x__send", "tool_input": {"b": 2, "a": 1}}, 0, config)
        got = lines("s1")
        check("one line per prompt", len(got), 3)
        check("a Bash prompt keeps its command", (got[0]["tool"], got[0]["asked"]),
              ("Bash", "rm -r build"))
        check("a file tool's prompt keeps its path", got[1]["asked"], "/work/a.go")
        check("another tool's prompt keeps its input", got[2]["asked"], '{"a": 1, "b": 2}')
        check("the mode and the folder are kept", (got[0]["mode"], got[0]["cwd"]),
              ("auto", "/work"))
        check("the time is local and readable", len(got[0]["when"]), len("2026-01-01 00:00:00"))

        record({**base, "session_id": "s2", "tool_name": "Bash",
                "tool_input": {"command": "x" * 5000}}, 0, config)
        check("a long command is cut", len(lines("s2")[0]["asked"]), ASKED_LIMIT)
        check("sessions keep separate files", len(lines("s1")), 3)

        record({"session_id": "s3", "tool_name": "Bash"}, 0, config)
        check("a prompt with no input is still recorded", lines("s3")[0]["asked"], "")

        try:
            record({"tool_name": "Bash", "tool_input": {"command": "ls"}}, 0, config)
            raised = False
        except ValueError:
            raised = True
        check("a payload with no session raises and writes nothing", raised, True)

        with open(config, "w") as f:
            json.dump({"hooks": {HOOK: False}}, f)
        check("switched off writes nothing",
              (record({**base, "session_id": "s4", "tool_name": "Bash",
                       "tool_input": {"command": "ls"}}, 0, config), lines("s4")), (False, []))
        with open(config, "w") as f:
            f.write("{not json")
        record({**base, "session_id": "s5", "tool_name": "Bash",
                "tool_input": {"command": "ls"}}, 0, config)
        check("a broken config leaves it on", len(lines("s5")), 1)
    if saved is None:
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
    else:
        os.environ["CLAUDE_CONFIG_DIR"] = saved
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    record(json.load(sys.stdin), time.time())
