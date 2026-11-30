#!/usr/bin/env python3
"""What the skills' hooks would decide for a Bash command, without running it:

    decide.py [--open] <command>...

For every `tkay-` skill in the folder this skill sits in, it reads hooks/hooks.json and
runs each PreToolUse hook that runs on Bash and has a `--decide` mode, as a process of its
own, with `--decide [--open] <command>` from the working directory. It prints each hook's answer,
the combined one - a deny over an ask over nothing, as Claude Code combines them - and the
command's rating. A hook with no `--decide` mode is left out, a hook its config switches
off says so, and one that fails to answer counts as a deny, as it would on a live call.
`--open` is passed through to the hooks, for a hook that decides by a gate's state.

`decide.py --selftest` runs its cases.
"""

import json
import os
import re
import subprocess
import sys

from command_parser import CONFIG_PATH, classify_command, configure
from hook_support import ASK, DENY, RANK

HOOK_DIR = os.path.dirname(os.path.abspath(__file__))
SKILLS_DIR = os.path.dirname(os.path.dirname(HOOK_DIR))
SCRIPT_RE = re.compile(r'"\$\{CLAUDE_PLUGIN_ROOT\}/([^"]+\.py)"')
# The skills whose hooks it runs: any other skill's hook may not take --decide.
SKILL_PREFIX = "tkay-"
OFF = "off"


def runs_on_bash(matcher):
    return matcher in ("", "*") or re.search(matcher, "Bash") is not None


def bash_hooks(skills_dir):
    """(label, script) for each PreToolUse hook on Bash with a --decide mode, by skill."""
    for skill in sorted(os.listdir(skills_dir)):
        if not skill.startswith(SKILL_PREFIX):
            continue
        root = os.path.join(skills_dir, skill)
        try:
            with open(os.path.join(root, "hooks", "hooks.json")) as f:
                entries = json.load(f).get("hooks", {}).get("PreToolUse", [])
        except (OSError, ValueError):
            continue
        for entry in entries:
            if not runs_on_bash(entry.get("matcher", "")):
                continue
            for hook in entry.get("hooks", []):
                found = SCRIPT_RE.search(hook.get("command", ""))
                if not found:
                    continue
                script = os.path.join(root, found.group(1))
                try:
                    with open(script) as f:
                        if "--decide" not in f.read():
                            continue
                except OSError:
                    continue
                yield f"{skill}/{os.path.basename(script)}", script


def ask_hook(script, command, gate_open):
    """The hook's answer as (decision, reason): decision is deny, ask, off or None."""
    args = [sys.executable, script, "--decide"] + (["--open"] if gate_open else []) + [command]
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=30)
        answer = json.loads(done.stdout.strip().splitlines()[-1])
        return answer["decision"], answer["reason"]
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError, KeyError) as exc:
        return DENY, f"failed to answer: {type(exc).__name__}: {exc}"


def combined(answers):
    """The strictest answer among those that decide, or None."""
    deciding = [a for a in answers if a[0] in RANK and a[0] is not None]
    return max(deciding, key=lambda a: RANK[a[0]]) if deciding else None


def shown(answer):
    if answer is None or answer[0] is None:
        return "-"
    return answer[0] if answer[1] is None else f"{answer[0]}: {answer[1]}"


def describe(command, gate_open, skills_dir=SKILLS_DIR):
    lines = [f"{classify_command(command)}  {command}"]
    answers = []
    for label, script in bash_hooks(skills_dir):
        answer = ask_hook(script, command, gate_open)
        answers.append(answer)
        lines.append(f"  {label}: {shown(answer)}")
    lines.append(f"  combined: {shown(combined(answers))}")
    return "\n".join(lines)


def selftest():
    import tempfile

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got!r}"
              + ("" if ok else f" (want {expected!r})"))

    hook_text = (
        "import json, sys\n"
        "argv = sys.argv[1:]\n"
        "assert argv[0] == '--decide'\n"
        "gate_open = argv[1] == '--open'\n"
        "command = argv[-1]\n"
        "answer = {DECIDES}\n"
        "print(json.dumps(answer))\n")

    def skill(root, name, matcher, script, decides=None, text=None):
        os.makedirs(os.path.join(root, name, "hooks"))
        with open(os.path.join(root, name, "hooks", "hooks.json"), "w") as f:
            json.dump({"hooks": {"PreToolUse": [{"matcher": matcher, "hooks": [
                {"type": "command",
                 "command": f'python3 "${{CLAUDE_PLUGIN_ROOT}}/hooks/{script}" || exit 2'}]}]}},
                f)
        with open(os.path.join(root, name, "hooks", script), "w") as f:
            f.write(text if text is not None else hook_text.replace("{DECIDES}", decides))

    with tempfile.TemporaryDirectory() as root:
        skill(root, "tkay-a", "^Bash$", "denier.py",
              "{'decision': 'deny' if 'publish' in command else None, 'reason': 'no publish'}")
        skill(root, "tkay-b", "^(Bash|Edit)$", "asker.py",
              "{'decision': 'ask' if 'rm' in command or gate_open else None, 'reason': 'rm'}")
        skill(root, "tkay-c", "^Edit$", "edit_only.py", "{'decision': 'deny', 'reason': 'x'}")
        skill(root, "tkay-d", "^Bash$", "rater.py", text="print('no decide mode here')\n")
        skill(root, "tkay-e", "^Bash$", "switched.py", "{'decision': 'off', 'reason': None}")
        skill(root, "tkay-f", "^Bash$", "broken.py", "undefined_name + {'decide': 1}")
        # A skill of another family is left out, whatever its hook would answer.
        skill(root, "other", "^Bash$", "other.py", "{'decision': 'deny', 'reason': 'other'}")
        hooks = [label for label, _ in bash_hooks(root)]
        check("tkay- hooks on Bash with a --decide mode", hooks,
              ["tkay-a/denier.py", "tkay-b/asker.py", "tkay-e/switched.py", "tkay-f/broken.py"])
        scripts = dict(bash_hooks(root))
        check("a deny", ask_hook(scripts["tkay-a/denier.py"], "publish x", False),
              (DENY, "no publish"))
        check("nothing", ask_hook(scripts["tkay-a/denier.py"], "ls", False),
              (None, "no publish"))
        check("--open passed through", ask_hook(scripts["tkay-b/asker.py"], "ls", True),
              (ASK, "rm"))
        check("switched off", ask_hook(scripts["tkay-e/switched.py"], "ls", False), (OFF, None))
        check("a hook that fails to answer denies",
              ask_hook(scripts["tkay-f/broken.py"], "ls", False)[0], DENY)
        check("deny over ask", combined([(None, "x"), (ASK, "rm"), (DENY, "no publish"),
                                         (OFF, None)]), (DENY, "no publish"))
        check("ask over nothing", combined([(None, "x"), (ASK, "rm"), (OFF, None)]), (ASK, "rm"))
        check("nothing at all", combined([(None, "x"), (OFF, None)]), None)
        text = describe("publish x && rm x", False, root)
        check("report names each hook and the combined answer",
              [line.split(":")[0].strip() for line in text.splitlines()[1:]],
              ["tkay-a/denier.py", "tkay-b/asker.py", "tkay-e/switched.py", "tkay-f/broken.py",
               "combined"])
        check("report opens with the rating", text.split("  ", 1)[0],
              classify_command("publish x && rm x"))
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    configure(CONFIG_PATH)
    gate_open = argv[:1] == ["--open"]
    commands = argv[1:] if gate_open else argv
    if not commands:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        sys.exit(2)
    for command in commands:
        print(describe(command, gate_open))
