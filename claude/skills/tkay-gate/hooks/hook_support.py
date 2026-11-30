"""What every deciding hook of a skill shares: its config file and switches, the per-session
state files of the hooks that keep one, the strictest of several decisions, the JSON a
PreToolUse hook answers with, and the `--decide` line a hook prints for one command.

A skill's config is `~/.config/<skill>.json`, the skill being the `name` in the
`.claude-plugin/plugin.json` beside its `hooks/` folder. It is read on every call, so a
change to it applies to the next one, and nothing writes it but the user: the skill's
config guard asks on every change to it. Its `hooks` key holds a boolean per hook; a hook
that key leaves out, or names with a value that is not a boolean, is on.
"""

import json
import os
import re
import sys

from command_parser import AUTO_MODE, classify_command

DENY, ASK = "deny", "ask"
RANK = {None: 0, ASK: 1, DENY: 2}
# The file tools, by the field of their input that names the file they change.
PATH_FIELD = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
# How an ask that needs the user's words for one command ends.
ON_WORDS = ("run it only when the user's message allowed this command in words, otherwise "
            "print it as `! <command>`")


class ConfigError(Exception):
    """The config file exists but does not parse, or a key holds the wrong type."""


class Config:
    """A skill's config as one hook reads it: missing (no file), or the parsed object.
    Reading a key of the wrong type raises ConfigError, so a broken key is found by the
    hook that relies on it."""

    def __init__(self, file, data):
        self.file, self.data = file, data

    @property
    def missing(self):
        return self.data is None

    def switched_on(self, hook):
        switches = (self.data or {}).get("hooks")
        value = switches.get(hook) if isinstance(switches, dict) else None
        return value is not False

    def strings(self, key):
        value = (self.data or {}).get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ConfigError(f"{key} in {self.file} is not a list of strings")
        return value

    def path(self, key):
        value = (self.data or {}).get(key)
        if value is not None and not isinstance(value, str):
            raise ConfigError(f"{key} in {self.file} is not a path")
        return None if value is None else os.path.expanduser(value)


def skill_dir(hook_file):
    """The skill folder a hook runs from: the parent of its hooks/ folder, taken from the
    path it was started by, never the file a link points to."""
    return os.path.dirname(os.path.dirname(os.path.abspath(hook_file)))


def skill_name(hook_file):
    with open(os.path.join(skill_dir(hook_file), ".claude-plugin", "plugin.json")) as f:
        return json.load(f)["name"]


def config_path(hook_file):
    return os.path.expanduser(f"~/.config/{skill_name(hook_file)}.json")


def load_config(path):
    """The config at path: missing when there is no file, ConfigError when it does not parse
    or is not a JSON object."""
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        return Config(path, None)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path} does not parse: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} does not hold a JSON object")
    return Config(path, data)


def claude_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def state_path(folder, session_id):
    """The state file of one session in a folder under the Claude Code config folder, which
    the sandbox lets no command write. ValueError for a payload with no session."""
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", str(session_id or ""))
    if not name:
        raise ValueError("empty session_id")
    return os.path.join(claude_dir(), folder, name)


def read_lines(folder, session_id):
    """The lines of a session's state file, or () when it has none."""
    if not isinstance(session_id, str) or not session_id:
        return ()
    try:
        with open(state_path(folder, session_id)) as f:
            return tuple(line.strip() for line in f if line.strip())
    except FileNotFoundError:
        return ()


def strictest(decisions):
    """The first deny, else the first ask, as (decision, reason), or None."""
    return max(decisions, key=lambda d: RANK[d[0]]) if decisions else None


def answer(payload, decision):
    """The PreToolUse output for a decision, or None when there is none. In auto mode an ask
    about a Bash command opens its reason with the command's rating, since the rating is
    written into no call's input there."""
    if decision is None:
        return None
    kind, reason = decision
    tool_input = payload.get("tool_input")
    if (kind == ASK and payload.get("permission_mode") == AUTO_MODE
            and payload.get("tool_name") == "Bash" and isinstance(tool_input, dict)
            and isinstance(tool_input.get("command"), str)):
        reason = f"{classify_command(tool_input['command'])} · {reason}"
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": kind,
                                   "permissionDecisionReason": reason}}


def output(payload, decide, hook):
    """The answer of decide(payload), a (decision, reason) or None. Anything decide raises
    denies the call, naming the hook that failed."""
    try:
        decision = decide(payload)
    except Exception as exc:
        decision = (DENY, f"{hook} failed closed: {type(exc).__name__}: {exc}")
    return answer(payload, decision)


def run_hook(decide, hook):
    """Read a PreToolUse payload from stdin and print output(payload, decide, hook)."""
    result = output(json.load(sys.stdin), decide, hook)
    if result is not None:
        json.dump(result, sys.stdout)


def decide_cli(argv, decide_command):
    """The `--decide [--open] <command>` mode: print what the hook decides for one Bash
    command run from the working directory, as one JSON object with `decision` (deny, ask,
    off or null) and `reason`. decide_command(command, gate_open) returns a (decision,
    reason), None, or the string "off" for a hook its config switches off. True when argv
    asked for this mode."""
    if argv[:1] != ["--decide"]:
        return False
    rest = argv[1:]
    gate_open = rest[:1] == ["--open"]
    if gate_open:
        rest = rest[1:]
    if len(rest) != 1:
        print("usage: --decide [--open] <command>", file=sys.stderr)
        sys.exit(2)
    got = decide_command(rest[0], gate_open)
    if got == "off":
        out = {"decision": "off", "reason": None}
    else:
        out = {"decision": got[0] if got else None, "reason": got[1] if got else None}
    print(json.dumps(out, ensure_ascii=False))
    return True
