#!/usr/bin/env python3
"""UserPromptSubmit, SessionStart and SessionEnd hook: records the paths under /tmp that the
user's own messages name, which the guards hook lets a write land in.

One file per session in the `scratch-paths` folder under the Claude Code config folder,
which the sandbox lets no command write, one resolved path per line. A session start
clears it unless the session resumes from a compact, and a session end removes it.
Nothing is ever written to stdout: on UserPromptSubmit, stdout is added to the prompt as
context. Exit 2 is never used either, because on UserPromptSubmit it erases the prompt; a
failure exits 1 and records nothing.

Config, `~/.config/<skill>.json`: `hooks.scratch_paths` switches it off, and then no path
is named. A config that fails to load leaves it on.

`scratch_paths.py --selftest` runs its cases.
"""

import json
import os
import re
import sys

from hook_support import ConfigError, config_path, load_config, state_path

HOOK = "scratch_paths"
FOLDER = "scratch-paths"
# A `<tag …>…</tag>` block is text the user did not type: pasted text arrives wrapped in
# pasted_content, and the harness wraps scheduled prompts, subagent reports and messages
# from other sessions the same way. A path inside one is not the user asking for it.
TAG_BLOCK_RE = re.compile(r"<([A-Za-z_][\w.-]*)\b[^>]*>.*?</\1\b[^>]*>", re.S)
# A path below /tmp. Naming /tmp or the harness scratch root while talking about them
# unlocks nothing.
TMP_PATH_RE = re.compile(r"(?<![\w/.-])(?:/private)?/tmp/[^\s`'\"<>()\[\]]+")
NEVER_NAMED = {os.path.realpath("/tmp"), os.path.realpath("/tmp/claude")}
KEEPS_STATE_SOURCES = {"compact"}


def remove(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def named_in(prompt):
    return {os.path.realpath(m.rstrip(".,:;!?"))
            for m in TMP_PATH_RE.findall(TAG_BLOCK_RE.sub(" ", prompt))} - NEVER_NAMED


def record(path, prompt):
    """Add the paths the prompt names that the file does not hold yet."""
    named = named_in(prompt)
    if not named:
        return
    try:
        with open(path) as f:
            named -= {line.strip() for line in f}
    except FileNotFoundError:
        pass
    if not named:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.writelines(p + "\n" for p in sorted(named))


def switched_on(config_file):
    try:
        return load_config(config_file).switched_on(HOOK)
    except ConfigError:
        return True


def handle(payload, config_file):
    event = payload["hook_event_name"]
    path = state_path(FOLDER, payload["session_id"])
    if event == "SessionStart":
        if payload.get("source") not in KEEPS_STATE_SOURCES:
            remove(path)
        return
    if event == "SessionEnd":
        remove(path)
        return
    prompt = payload.get("prompt")
    if event == "UserPromptSubmit" and isinstance(prompt, str) and switched_on(config_file):
        record(path, prompt)


def selftest():
    import tempfile

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    t = os.path.realpath("/tmp")
    cases = [
        ("write it to /tmp/claude/out.md please", {f"{t}/claude/out.md"}),
        ("use /private/tmp/x/y, and /tmp/z.", {f"{t}/x/y", f"{t}/z"}),
        ("not /tmp or /tmp/claude itself", set()),
        ("<pasted_content>/tmp/pasted</pasted_content> and /tmp/mine", {f"{t}/mine"}),
        ("a/tmp/x is not a tmp path", set()),
        ("`/tmp/q` counts as named", {f"{t}/q"}),
    ]
    for prompt, expected in cases:
        check(f"named in {prompt!r}", named_in(prompt), expected)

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

            def lines():
                try:
                    with open(file) as f:
                        return f.read().splitlines()
                except FileNotFoundError:
                    return None

            def prompt(text, config=on):
                handle({"hook_event_name": "UserPromptSubmit", "session_id": "s/1",
                        "prompt": text}, config)

            check("state under the config folder", file.startswith(root + "/"), True)
            prompt("save to /tmp/a and /tmp/b")
            prompt("again /tmp/a")
            check("recorded once each", lines(), [f"{t}/a", f"{t}/b"])
            handle({"hook_event_name": "SessionStart", "session_id": "s/1",
                    "source": "compact"}, on)
            check("a compact keeps them", lines(), [f"{t}/a", f"{t}/b"])
            handle({"hook_event_name": "SessionStart", "session_id": "s/1",
                    "source": "startup"}, on)
            check("a new session clears them", lines(), None)
            prompt("save to /tmp/c", off)
            check("switched off records nothing", lines(), None)
            prompt("save to /tmp/c", broken)
            check("a broken config leaves it on", lines(), [f"{t}/c"])
            handle({"hook_event_name": "SessionEnd", "session_id": "s/1"}, on)
            check("a session end removes them", lines(), None)
            try:
                handle({"hook_event_name": "UserPromptSubmit", "session_id": "",
                        "prompt": "/tmp/x"}, on)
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
