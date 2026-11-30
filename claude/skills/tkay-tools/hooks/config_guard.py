#!/usr/bin/env python3
"""PreToolUse hook on Bash, Edit, Write and NotebookEdit: asks before a change to the config
of the skill it runs from, `~/.config/<skill>.json`, which decides what that skill's hooks
allow and which code they load. Every skill with a config runs its own copy, linked into
its own hooks/ folder, so each one guards its own file and no other.

It only asks, never denies, and never changes a call's input. A crash denies the call.

`config_guard.py --selftest` runs its cases; `--decide <command>` prints what it decides
for one Bash command.
"""

import os
import sys

from command_parser import changes_file, config_file_matcher, with_assigned_path
from hook_support import ASK, PATH_FIELD, config_path, decide_cli, output, run_hook

HOOK = "config_guard"
CONFIG = config_path(__file__)
NAME = os.path.basename(CONFIG)
REASON = (f"changes {NAME}, which decides what this skill's hooks allow and which code they "
          "load: run it only when the user's message allowed this change in words, otherwise "
          "print it as `! <command>`")


def changes_config(command, cwd):
    return changes_file(with_assigned_path(command), config_file_matcher(CONFIG), NAME, cwd)


def decide(payload):
    tool_name, tool_input = payload.get("tool_name"), payload.get("tool_input")
    if tool_name == "Bash":
        if not isinstance(tool_input, dict) or not isinstance(tool_input.get("command"), str):
            raise ValueError("Bash call without a command string")
        hit = changes_config(tool_input["command"], payload.get("cwd") or os.getcwd())
    elif tool_name in PATH_FIELD:
        path = (tool_input or {}).get(PATH_FIELD[tool_name])
        hit = isinstance(path, str) and config_file_matcher(CONFIG)(path)
    else:
        return None
    return (ASK, REASON) if hit else None


def selftest():
    home = os.path.expanduser("~")
    folder = os.path.dirname(CONFIG)
    short = "~/.config/" + NAME if folder == os.path.join(home, ".config") else CONFIG
    cases = [
        # (tool, input, expected decision)
        ("Write", {"file_path": CONFIG}, ASK),
        ("Edit", {"file_path": CONFIG}, ASK),
        ("NotebookEdit", {"notebook_path": CONFIG}, ASK),
        ("Bash", f"printf '{{}}' > {CONFIG}", ASK),
        ("Bash", f"cp /x/c.json {short}", ASK),
        ("Bash", f"mv {short} /x/old.json", ASK),
        ("Bash", f"sed -i '' s/a/b/ {short}", ASK),
        ("Bash", f"cat {short}", None),
        ("Bash", f"cp {short} /x/c.json", None),
        ("Bash", f"ln -sf /x/c.json {short}", ASK),
        ("Bash", f"install -m 600 /x/c.json {short}", ASK),
        ("Bash", f"dd if=/x/c.json of={CONFIG}", ASK),
        ("Bash", f"rsync -a /x/c.json {short}", ASK),
        ("Bash", f"rm -f {CONFIG}", ASK),
        ("Bash", f"cp /x/{NAME} {folder}/", ASK),
        ("Bash", f"mv /x/{NAME} {folder}/", ASK),
        ("Bash", f"cd {folder} && cp /x/c.json {NAME}", ASK),
        ("Bash", f"cd {folder} && ln -s /x/{NAME}", ASK),
        ("Bash", f"env -C {os.path.dirname(folder)} cp /x/{NAME} {os.path.basename(folder)}",
         ASK),
        # The path a first statement assigns is read in place of its variable.
        ("Bash", f"C={CONFIG}; printf x > $C", ASK),
        # A copy of the file elsewhere, and any other config, is not this one.
        ("Bash", f"cp /x/c.json /x/staged/{NAME}", None),
        ("Write", {"file_path": f"/x/staged/{NAME}"}, None),
        ("Write", {"file_path": os.path.join(folder, "other.json")}, None),
        ("Bash", "cp /x/a /x/b /x/dir", None),
        ("Read", {"file_path": CONFIG}, None),
        ("mcp__x__write", {"path": CONFIG}, None),
    ]
    failures = 0
    for tool, tool_input, expected in cases:
        payload = {"tool_name": tool, "cwd": "/",
                   "tool_input": {"command": tool_input} if tool == "Bash" else tool_input}
        got = (decide(payload) or (None,))[0]
        ok = got == expected
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {tool} {tool_input} -> {got}"
              + ("" if ok else f" (want {expected})"))
    # A malformed call fails closed, and the reason names the hook.
    out = output({"tool_name": "Bash", "tool_input": {}}, decide, HOOK)
    reason = out["hookSpecificOutput"]["permissionDecisionReason"]
    ok = out["hookSpecificOutput"]["permissionDecision"] == "deny" and reason.startswith(HOOK)
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} malformed Bash call -> {reason}")
    total = len(cases) + 1
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


def decide_command(command, _gate_open):
    return decide({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": os.getcwd()})


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if not decide_cli(sys.argv[1:], decide_command):
        run_hook(decide, HOOK)
