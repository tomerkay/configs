#!/usr/bin/env python3
"""PreToolUse hook on Bash: denies a shell command that writes a file inside a git repo,
in every session, with a reason that says to use the Edit or Write tool.

A file in a repo is changed with the Edit or Write tool, which shows the change as a diff.
A shell write into one - a redirect, a heredoc sent into a file, `tee`, an in-place
editor, an inline Python script that opens a file for writing - draws a permission prompt
instead, and a goal running with nobody there stops on it. A deny goes back to the
session, which retries with the tool.

It refuses:

1. A redirect, `tee` or in-place editor (`sed -i`, `perl -pi`) whose target lies inside a
   git repo, read from the parser's file_writes, which follows a `cd` and an `env -C`. A
   copy, a move or a delete into a repo is how work installs, and passes.
2. Inline Python - `python3 -c <code>`, or a script read from standard input - whose code
   writes a file inside a repo. The check reads the code's text: `open(..., "w")` and its
   other write modes, `write_text` and `write_bytes`, each judged by the path it takes -
   the string it names, the strings assigned to the name it is given, a `+` of strings
   and of names each set once to a string, or the command-line argument a `sys.argv[N]`
   names. A call whose path neither the text nor the command
   line gives - an argument holding a `$` among them - counts when the run starts inside
   a repo, with a reason that says the path could not be read. A write made another way
   passes unseen, as does a script file run by its path.

It never changes a call's input. A config that fails to load denies every call, as does
a crash.

Config, `~/.config/<skill>.json`: `hooks.repo_writes` switches it off.

`repo_writes.py --selftest` runs its cases; `--decide [--open] <command>` prints what it
decides for one Bash command.
"""

import os
import re
import sys

from command_parser import (
    CHDIR_PROGRAMS, HARMLESS_TARGETS, IN_PLACE_EDITORS, PYTHON_RE, REDIRECT,
    SHELL_EXPANSION_CHARS, UnsplittableLine, cd_target, file_writes, invocations_with_moves,
    python_run, top_level_segments, with_assigned_path,
)
from hook_support import DENY, ConfigError, config_path, decide_cli, load_config, run_hook

HOOK = "repo_writes"

SHELL_WRITE_REASON = (
    "A shell write into a file inside a git repo - a redirect, a heredoc sent into a file, "
    "tee, sed -i or perl -pi - draws a permission prompt. Change the file with the Edit "
    "tool, or write it with the Write tool. Output kept for later goes to a file outside "
    "every repo.")
INLINE_PYTHON_REASON = (
    "Inline Python that opens a file inside a git repo for writing draws a permission "
    "prompt. Change the file with the Edit tool, one Edit call per change, or write it "
    "with the Write tool; inline Python that only reads and prints is fine. Output meant "
    "for a file outside every repo: print it, and redirect the output there.")
UNREAD_PATH_REASON = (
    "This inline Python writes a file whose path the hook cannot read from the code, and it "
    "starts inside a git repo, so the write may land there and draw a permission prompt. For "
    "a file outside every repo, spell the whole path as one string in the call that writes "
    "it. Change a file in a repo with the Edit or Write tool.")

# The writers of file_writes that are shell writes: a copy, a move or a delete into a repo
# is how work installs.
SHELL_WRITERS = {REDIRECT, "tee"} | IN_PLACE_EDITORS
# Python code that writes a file: open() with a mode that writes, or pathlib's writers.
PYTHON_WRITE_RE = re.compile(
    r"""\bopen\s*\([^)]*,\s*(?:mode\s*=\s*)?["'](?:[wax]|r\+)|\.write_(?:text|bytes)\s*\(""")
# The same open(), when its first argument is one plain word or string: that argument.
OPEN_TARGET_RE = re.compile(r"""\bopen\s*\(\s*([^,()]+?)\s*,""")
# What a pathlib writer is called on, when it is a name or a Path of one string or of
# one sys.argv item.
RECEIVER_RE = re.compile(
    r"""(Path\(\s*(?:["'][^"'\n]+["']|sys\.argv\[\d+\])\s*\)|[A-Za-z_]\w*)\s*$""")
STRING_RE = re.compile(r"""(?:Path\(\s*)?["']([^"'\n{}]+)["'](?:\s*\))?""")
NAME_RE = re.compile(r"[A-Za-z_]\w*")
ARGV_RE = re.compile(r"(?:Path\(\s*)?sys\.argv\[(\d+)\](?:\s*\))?")


def inside_repo(path, folder):
    """True when path, opened from folder, lies inside a git work tree: any folder above
    it holds a `.git`. Every repo counts, whatever rules another hook keeps for which
    repos it guards."""
    if path in HARMLESS_TARGETS:
        return False
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(folder, path)
    folder = os.path.realpath(os.path.dirname(path))
    while True:
        if os.path.exists(os.path.join(folder, ".git")):
            return True
        parent = os.path.dirname(folder)
        if parent == folder:
            return False
        folder = parent


def shell_writes_into_repo(command, cwd):
    """True when a redirect, a tee or an in-place editor writes a file inside a repo. A
    target only the shell knows - one still holding a `$` or a backtick, or a relative
    one after a cd that may not stick - is not judged, and a line the lexer cannot split
    is read no further."""
    try:
        for path, folder, writer in file_writes(with_assigned_path(command), cwd):
            if writer not in SHELL_WRITERS or SHELL_EXPANSION_CHARS & set(path):
                continue
            if folder is None and not os.path.isabs(os.path.expanduser(path)):
                continue
            if inside_repo(path, folder):
                return True
    except UnsplittableLine:
        pass
    return False


def inline_python_runs(command, cwd):
    """(code, folder, argv) for every inline Python run in the command: each `-c`
    argument, and, when one reads its script from standard input, every heredoc body,
    once for each such run. folder is where the run starts, following each cd the
    command's own shell runs, or None when only the shell knows. argv is the run's
    sys.argv as the command line spells it."""
    runs, stdin_runs = [], []
    here = cwd
    for prog, args, moves in invocations_with_moves(command):
        if prog in CHDIR_PROGRAMS:
            if moves:
                here = cd_target(here, prog, args)
            continue
        if not PYTHON_RE.fullmatch(prog) or python_run(args) is not None:
            continue
        inline = [i + 1 for i, a in enumerate(args[:-1])
                  if a.startswith("-") and not a.startswith("--") and a.endswith("c")]
        runs += [(args[i], here, ["-c"] + args[i + 1:]) for i in inline]
        if not inline:
            argv = ["-"] + args[args.index("-") + 1:] if "-" in args else [""]
            stdin_runs.append((here, argv))
    if stdin_runs:
        # Which heredoc feeds which run is the shell's to know: each body is judged
        # against every stdin run, so a write any of them could make counts.
        bodies = []
        top_level_segments(command, bodies)
        runs += [(command[start:end], folder, argv)
                 for start, end in bodies for folder, argv in stdin_runs]
    return runs


def joined_path(code, target):
    """The path a `+` of plain strings and names spells, or None when the code leaves any
    part of it in doubt: a name counts only when the whole code binds it once, to a plain
    string."""
    # Most calls never get here, so only those that do pay for the import.
    import ast
    import warnings

    def text_of(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = text_of(node.left), text_of(node.right)
            return None if left is None or right is None else left + right
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return strings.get(node.id) if isinstance(node, ast.Name) else None

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree, wanted = ast.parse(code), ast.parse(target, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None
    strings, bound = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            strings[node.targets[0].id] = node.value.value
        if isinstance(node, ast.Name):
            bound += [node.id] if not isinstance(node.ctx, ast.Load) else []
        elif not isinstance(node, (ast.Constant, ast.Attribute, ast.keyword)):
            # Every other way to bind a name - a parameter, an import, an `except ... as`,
            # a `global` - holds it as a plain string in a field of its node.
            for _, value in ast.iter_fields(node):
                bound += [v for v in (value if isinstance(value, list) else [value])
                          if isinstance(v, str)]
    if "*" in bound:
        return None
    strings = {name: s for name, s in strings.items() if bound.count(name) == 1}
    path = text_of(wanted)
    # A `$` or a backtick may be the shell's to expand before Python reads the code.
    return None if path is None or SHELL_EXPANSION_CHARS & set(path) else path


def written_paths(code, argv):
    """For each write call in the code, the paths it may write, as the code's text and
    the command line give them: the string the call names, every string assigned to the
    name it takes, the `+` of strings joined_path works out, or the argument a
    `sys.argv[N]` names. None for a call whose path neither gives - one built by a call,
    any other expression or an f-string, or an argument only the shell knows."""
    for write in PYTHON_WRITE_RE.finditer(code):
        if write.group().startswith("."):
            found = RECEIVER_RE.search(code, 0, write.start())
        else:
            found = OPEN_TARGET_RE.match(code, write.start())
        target = found.group(1) if found else ""
        string = STRING_RE.fullmatch(target)
        argv_match = ARGV_RE.fullmatch(target)
        if string:
            yield [string.group(1)]
        elif argv_match:
            n = int(argv_match.group(1))
            known = n < len(argv) and not SHELL_EXPANSION_CHARS & set(argv[n])
            yield [argv[n]] if known else None
        elif NAME_RE.fullmatch(target):
            assigned = re.findall(
                rf"""(?m)(?:^|;)\s*{target}\s*=\s*(?:(?:pathlib\.)?Path\(\s*)?"""
                r"""["']([^"'\n{}]+)["']\s*\)?\s*(?=;|$)""",
                code)
            yield assigned or None
        else:
            path = joined_path(code, target) if "+" in target else None
            yield None if path is None else [path]


def inline_python_reason(command, cwd):
    """Why the inline Python in the command is refused, or None: INLINE_PYTHON_REASON for a
    write call whose path lies in a repo, else UNREAD_PATH_REASON for a call whose path
    neither the code's text nor the command line gives, in a run that starts inside one. A
    relative path counts from where the run starts, and is not judged when only the shell
    knows where that is."""
    reason = None
    for code, folder, argv in inline_python_runs(command, cwd):
        for paths in written_paths(code, argv):
            if paths is None:
                if folder is not None and inside_repo("x", folder):
                    reason = UNREAD_PATH_REASON
                continue
            for path in paths:
                if folder is None and not os.path.isabs(os.path.expanduser(path)):
                    continue
                if inside_repo(path, folder):
                    return INLINE_PYTHON_REASON
    return reason


def decide_bash(command, cwd):
    """The deny for the writes the command holds, as (DENY, reason), or None."""
    reasons = []
    if shell_writes_into_repo(command, cwd):
        reasons.append(SHELL_WRITE_REASON)
    python_reason = inline_python_reason(command, cwd)
    if python_reason:
        reasons.append(python_reason)
    return (DENY, " ".join(reasons)) if reasons else None


def decide(payload, config_file=None):
    if payload.get("tool_name") != "Bash":
        return None
    try:
        config = load_config(config_file or config_path(__file__))
    except ConfigError as exc:
        return (DENY, f"{HOOK} failed closed: {exc}")
    if not config.switched_on(HOOK):
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict) or not isinstance(tool_input.get("command"), str):
        raise ValueError("Bash call without a command string")
    return decide_bash(tool_input["command"], payload.get("cwd") or os.getcwd())


# ----- CLI --------------------------------------------------------------------------------

def decide_command(command, _gate_open):
    try:
        if not load_config(config_path(__file__)).switched_on(HOOK):
            return "off"
    except ConfigError:
        pass
    return decide({"tool_name": "Bash", "tool_input": {"command": command},
                   "cwd": os.getcwd()})


def selftest():
    import json
    import subprocess
    import tempfile

    from hook_support import output

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        repo, outside = os.path.join(tmp, "repo"), os.path.join(tmp, "scratch")
        os.makedirs(os.path.join(repo, "sub"))
        os.makedirs(outside)
        subprocess.run(["git", "init", "-q", repo], check=True)
        config = os.path.join(tmp, "config.json")
        with open(config, "w") as f:
            json.dump({}, f)

        def reasons(command, cwd=outside):
            got = decide({"tool_name": "Bash", "tool_input": {"command": command},
                          "cwd": cwd}, config)
            if got is None:
                return set()
            return {name for name, reason in (("shell", SHELL_WRITE_REASON),
                                              ("python", INLINE_PYTHON_REASON),
                                              ("unread path", UNREAD_PATH_REASON))
                    if reason in got[1]}

        # (label, command, cwd, the kinds of write it holds)
        cases = [
            # shell writes
            ("redirect into a repo", f"echo x > {repo}/f.txt", outside, {"shell"}),
            ("append into a repo", f"echo x >> {repo}/sub/f.txt", outside, {"shell"}),
            ("relative redirect from a repo", "go test ./... > out.log", repo, {"shell"}),
            ("heredoc into a repo file", f"cat >> {repo}/t.go <<'EOF'\nx\nEOF", outside,
             {"shell"}),
            ("tee into a repo", f"echo x | tee {repo}/f", outside, {"shell"}),
            ("tee moved into a repo by env -C", f"echo x | env -C {repo} tee f", outside,
             {"shell"}),
            ("sed -i in a repo", f"sed -i '' 's/a/b/' {repo}/f", outside, {"shell"}),
            ("perl -pi in a repo", f"perl -pi -e 's/a/b/' {repo}/f", outside, {"shell"}),
            # an in-place editor run from a repo, judged by the file it names
            ("sed -i '' on a file outside, run in a repo",
             f"sed -i '' 's/a/b/' {outside}/f", repo, set()),
            ("sed -i with a backup suffix on a file outside, run in a repo",
             f"sed -i.bak 's/a/b/' {outside}/f", repo, set()),
            ("sed -i -e on a file outside, run in a repo",
             f"sed -i '' -e 's/a/b/' -e 's/c/d/' {outside}/f", repo, set()),
            ("sed -n -i on two files outside, run in a repo",
             f"sed -n -i '' '/x/p' {outside}/f {outside}/g", repo, set()),
            ("perl -pi -e on a file outside, run in a repo",
             f"perl -pi -e 's/a/b/' {outside}/f", repo, set()),
            ("perl -i -pe on a file outside, run in a repo",
             f"perl -i -pe 's/a/b/' {outside}/f", repo, set()),
            ("perl -pi -E on a file outside, run in a repo",
             f"perl -pi -E 's/a/b/' {outside}/f", repo, set()),
            ("ruby -i -pe on a file outside, run in a repo",
             f"ruby -i -pe 'next' {outside}/f", repo, set()),
            ("sed -i '' on a relative file, run in a repo", "sed -i '' 's/a/b/' f", repo,
             {"shell"}),
            ("sed -i -e on a relative file, run in a repo", "sed -i -e 's/a/b/' f", repo,
             {"shell"}),
            ("sed -i -f on a relative file, run in a repo",
             f"sed -i -f {outside}/fix.sed f", repo, {"shell"}),
            ("sed -ie on a relative file, run in a repo", "sed -ie 's/a/b/' f", repo,
             {"shell"}),
            ("sed -i on the second of two files, the first outside, run in a repo",
             f"sed -i '' 's/a/b/' {outside}/f g", repo, {"shell"}),
            ("perl -i -pe on a relative file, run in a repo", "perl -i -pe 's/a/b/' f", repo,
             {"shell"}),
            ("perl -pi -E on a relative file, run in a repo", "perl -pi -E 's/a/b/' f", repo,
             {"shell"}),
            ("ruby -i -pe on a relative file after a flag ending in e, run in a repo",
             "ruby -i -pe 'next' -rdate f", repo, {"shell"}),
            ("redirect after a cd into a repo", f"cd {repo} && make > build.log", outside,
             {"shell"}),
            ("redirect to an assigned path outside",
             f"P={outside}/x.patch; cd {repo} && git diff > $P", outside, set()),
            ("redirect into a new folder in a repo", f"echo x > {repo}/new/f", outside,
             {"shell"}),
            ("heredoc to a path in a variable, run in a repo",
             f"D={outside}/spike; cat > $D/probe.yaml <<'EOF'\nx: 'y'\nEOF", repo, set()),
            ("log to a path in a variable, run in a repo",
             f"L={outside}/logs; R={repo}\n{{ git -C $R status; }} > $L/x.log 2>&1", repo,
             set()),
            ("stdin script, relative path, after a cd out of the repo",
             f"cd {outside} && python3 - <<'EOF'\nopen(\"n.md\",\"w\").write(\"x\")\nEOF",
             repo, set()),
            ("stdin script, relative path, after a cd into the repo",
             f"cd {repo}/sub && python3 - <<'EOF'\nopen(\"n.go\",\"w\").write(\"x\")\nEOF",
             outside, {"python"}),
            ("redirect outside every repo", f"go -C {repo} test ./... > {outside}/t.log 2>&1",
             outside, set()),
            ("relative redirect after env -C", f"env -C {repo} make > {outside}/m.log",
             outside, set()),
            ("stderr to null from a repo", "ls 2>/dev/null", repo, set()),
            ("sed without -i in a repo", f"sed 's/a/b/' {repo}/f", outside, set()),
            ("cp into a repo", f"cp {outside}/a {repo}/f", outside, set()),
            ("mv into a repo", f"mv {outside}/a {repo}/f", outside, set()),
            ("git commit from a message file",
             f"git -C {repo} commit -F {outside}/msg.txt", outside, set()),
            # inline Python
            ("stdin script rewriting a repo file",
             f"python3 - <<'EOF'\np=\"{repo}/api.go\"\ns=open(p).read()\n"
             "open(p,\"w\").write(s)\nEOF", outside, {"python"}),
            ("stdin script, relative path, run in a repo",
             "python3 - <<'EOF'\np=\"x_test.go\"\ns=open(p).read()\n"
             "open(p, 'w').write(s)\nEOF", repo, {"python"}),
            ("-c script appending to a repo file",
             f"python3 -c 'open(\"{repo}/f\", \"a\").write(\"x\")'", outside, {"python"}),
            ("write_text on a repo path",
             f"python3 - <<'EOF'\nfrom pathlib import Path\nPath(\"{repo}/f\")"
             ".write_text(\"x\")\nEOF", outside, {"python"}),
            ("open with mode keyword",
             f"python3 -c 'open(\"{repo}/f\", mode=\"w\")'", outside, {"python"}),
            ("stdin script writing outside every repo",
             f"python3 - <<'EOF'\nopen(\"{outside}/f\",\"w\").write(\"x\")\nEOF", repo, set()),
            ("stdin script reading a repo file, writing outside, run in a repo",
             f"python3 - <<'EOF'\ns=open(\"{repo}/api.go\").read()\n"
             f"open(\"{outside}/out.txt\",\"w\").write(s)\nEOF", repo, set()),
            ("stdin script writing to an assigned path outside, run in a repo",
             f"python3 - <<'EOF'\nsrc=\"{repo}/api.go\"\nout=\"{outside}/out.txt\"\n"
             "open(out,\"w\").write(open(src).read())\nEOF", repo, set()),
            ("path outside assigned before a `;`, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/x.py'; s=open(p).read()\n"
             "open(p,'w').write(s)\nEOF", repo, set()),
            ("path outside assigned after a `;`, run in a repo",
             f"python3 -c 'import json; p=\"{outside}/f\"; open(p,\"w\")'", repo, set()),
            ("repo path assigned on the -c line",
             f"python3 -c 'p=\"{repo}/f\"; open(p,\"w\")'", outside, {"python"}),
            ("one of two paths on a line in a repo",
             f"python3 -c 'p=\"{outside}/f\";p=\"{repo}/f\"; open(p,\"w\")'", outside,
             {"python"}),
            ("path built after a `;`, run in a repo",
             "python3 -c 'import os; p=os.getcwd(); open(p,\"w\")'", repo, {"unread path"}),
            ("stdin script writing to an assigned repo path",
             f"python3 - <<'EOF'\np=\"{repo}/api.go\"\ns=open(p).read()\n"
             "with open(p, \"w\") as f:\n    f.write(s)\nEOF", outside, {"python"}),
            ("write to a path the code builds, beside an unrelated string, in a repo",
             "python3 - <<'EOF'\nimport os\nx=\"/x\"\n"
             "open(os.environ[\"T\"],\"w\").write(x)\nEOF", repo, {"unread path"}),
            ("a name and a string joined, outside, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\nopen(p+'n.txt','w').write('x')\nEOF", repo,
             set()),
            ("the same on one -c line",
             f"python3 -c \"p='{outside}/'; open(p + 'n.txt', 'w')\"", repo, set()),
            ("two names and two strings joined, outside, run in a repo",
             f"python3 - <<'EOF'\nd = '{outside}'\nn = 'a'\n"
             "open(d + '/' + n + '.txt', 'w')\nEOF", repo, set()),
            ("a name and a string joined, inside a repo",
             f"python3 - <<'EOF'\np='{repo}/'\nopen(p+'n.txt','w').write('x')\nEOF", outside,
             {"python"}),
            ("a joined path that climbs back into the repo",
             f"python3 - <<'EOF'\np='{outside}/'\nopen(p+'../repo/f','w')\nEOF", outside,
             {"python"}),
            ("a joined relative path, run in a repo",
             "python3 - <<'EOF'\np='sub/'\nopen(p+'n.txt','w')\nEOF", repo, {"python"}),
            ("a joined name assigned twice, run in a repo",
             f"python3 - <<'EOF'\np='{repo}/'\np='{outside}/'\nopen(p+'n','w')\nEOF", repo,
             {"unread path"}),
            ("a name set twice from joins, outside, run in a repo",
             f"python3 - <<'EOF'\nd='{outside}/'\np=d+'a'\nopen(p,'w')\np=d+'b'\n"
             "open(p,'w')\nEOF", repo, {"unread path"}),
            ("a path the code builds, then a repo path, run in a repo",
             "python3 - <<'EOF'\nimport os\nopen(os.environ['T'],'w')\n"
             f"open('{repo}/f','w')\nEOF", repo, {"python"}),
            ("a joined name changed by +=, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\np+='../repo/'\nopen(p+'n','w')\nEOF", repo,
             {"unread path"}),
            ("a joined name a loop also binds, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\nfor p in ['', 'sub/']:\n"
             "    open(p+'n','w')\nEOF", repo, {"unread path"}),
            ("a joined name a parameter also binds, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\ndef w(p):\n    open(p+'n','w')\nw('')\nEOF",
             repo, {"unread path"}),
            ("a joined name an import also binds, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\nfrom x import y as p\nopen(p+'n','w')\nEOF",
             repo, {"unread path"}),
            ("a joined name a star import may bind, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\nfrom x import *\nopen(p+'n','w')\nEOF",
             repo, {"unread path"}),
            ("a joined name a tuple also binds, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\np, q = '', ''\nopen(p+'n','w')\nEOF",
             repo, {"unread path"}),
            ("a joined name set from a call, run in a repo",
             "python3 - <<'EOF'\nimport os\np=os.getcwd()\nopen(p+'/n','w')\nEOF", repo,
             {"unread path"}),
            ("a joined part the shell expands, run in a repo",
             f"python3 - <<EOF\np='{outside}/'\nopen(p+'$X','w')\nEOF", repo, {"unread path"}),
            ("a join in code that does not parse, run in a repo",
             f"python3 - <<'EOF'\np='{outside}/'\nopen(p+'n','w'\nif\nEOF", repo, {"unread path"}),
            ("write to a path the code builds, run outside every repo",
             "python3 - <<'EOF'\nimport os\nopen(os.environ[\"T\"],\"w\").write(\"x\")\nEOF",
             outside, set()),
            ("write_text on a name assigned a repo Path",
             f"python3 - <<'EOF'\nfrom pathlib import Path\np = Path(\"{repo}/f\")\n"
             "p.write_text(\"x\")\nEOF", outside, {"python"}),
            ("write_text on a name assigned a repo pathlib.Path",
             f"python3 - <<'EOF'\nimport pathlib\np = pathlib.Path(\"{repo}/f\")\n"
             "p.write_text(\"x\")\nEOF", outside, {"python"}),
            ("write_text on a name assigned a pathlib.Path outside, run in a repo",
             f"python3 - <<'EOF'\nimport pathlib\np = pathlib.Path(\"{outside}/f\")\n"
             "p.write_text(\"x\")\nEOF", repo, set()),
            ("write_text on a pathlib.Path of a string outside, run in a repo",
             f"python3 - <<'EOF'\nimport pathlib\npathlib.Path(\"{outside}/f\")"
             ".write_text(\"x\")\nEOF", repo, set()),
            ("-c script writing to an argument outside, run in a repo",
             f"python3 -c 'import sys; open(sys.argv[1], \"w\").write(\"x\")' {outside}/o.yaml",
             repo, set()),
            ("-c script writing to its second argument, inside a repo",
             f"python3 -c 'import sys; open(sys.argv[2], \"w\")' {outside}/a {repo}/f",
             outside, {"python"}),
            ("stdin script writing to an argument outside, run in a repo",
             f"python3 - {outside}/o <<'EOF'\nimport sys\nopen(sys.argv[1],\"w\").write(\"x\")\n"
             "EOF", repo, set()),
            ("two stdin scripts, the second writing to an argument inside a repo",
             f"python3 - {outside}/a <<'EOF'\nimport sys\nopen(sys.argv[1],\"w\")\nEOF\n"
             f"python3 - {repo}/f <<'EOF'\nimport sys\nopen(sys.argv[1],\"w\")\nEOF",
             outside, {"python"}),
            ("write_text on a Path of an argument inside a repo",
             f"python3 -c 'import sys; from pathlib import Path; "
             f"Path(sys.argv[1]).write_text(\"x\")' {repo}/f", outside, {"python"}),
            ("an argument only the shell knows, run in a repo",
             "python3 -c 'import sys; open(sys.argv[1], \"w\")' \"$OUT/f\"", repo, {"unread path"}),
            ("an argument only the shell knows, run outside every repo",
             "python3 -c 'import sys; open(sys.argv[1], \"w\")' \"$OUT/f\"", outside, set()),
            ("an argument index past the command line, run in a repo",
             "python3 -c 'import sys; open(sys.argv[3], \"w\")' a", repo, {"unread path"}),
            ("printed output redirected outside every repo, run in a repo",
             f"python3 -c 'print(1)' > {outside}/g.yaml", repo, set()),
            ("stdin script that only reads, in a repo",
             "python3 - <<'EOF'\nprint(open(\"x.go\").read())\nEOF", repo, set()),
            ("-c script that only prints, in a repo", "python3 -c 'print(1)'", repo, set()),
            ("relative write, run outside every repo",
             "python3 -c 'open(\"f\",\"w\")'", outside, set()),
            ("a script file run by its path", f"python3 {outside}/fix.py {repo}/f", repo,
             set()),
            ("python -m in a repo", "python3 -m pytest -q", repo, set()),
            ("heredoc to another program naming open()",
             f"cat <<'EOF'\nopen(\"{repo}/f\",\"w\")\nEOF", outside, set()),
            # writes the check does not see: each passes, and the docstring says so
            ("unseen: Path.open on a repo path",
             f"python3 - <<'EOF'\nfrom pathlib import Path\n"
             f"Path(\"{repo}/f\").open(\"w\").write(\"x\")\nEOF", outside, set()),
            ("unseen: open() on a path a nested call builds",
             f"python3 - <<'EOF'\nimport os\n"
             f"open(os.path.join(\"{repo}\", \"f\"), \"w\").write(\"x\")\nEOF", outside,
             set()),
            ("unseen: a redirect inside bash -c, in a repo", "bash -c 'echo x > f'", repo,
             set()),
            # a path the code's text gives in a spelling the patterns miss: the run's
            # folder decides, so each passes outside a repo and is denied inside one
            ("spelling: a comment after the assigned path",
             f"python3 - <<'EOF'\np = \"{repo}/f\"  # the file\n"
             "open(p, \"w\").write(\"x\")\nEOF", outside, set()),
            ("spelling: Path(name).write_text",
             f"python3 - <<'EOF'\nfrom pathlib import Path\np = \"{repo}/f\"\n"
             "Path(p).write_text(\"x\")\nEOF", outside, set()),
            ("spelling: a loop over the path",
             f"python3 - <<'EOF'\nfor p in [\"{repo}/f\"]:\n"
             "    open(p, \"w\").write(\"x\")\nEOF", outside, set()),
            ("spelling: a comma in the path",
             f"python3 -c 'open(\"{repo}/a,b\", \"w\")'", outside, set()),
            ("spelling: open with keyword arguments",
             f"python3 -c 'open(file=\"{repo}/f\", mode=\"w\")'", outside, set()),
            ("spelling: a loop over the path, run in a repo",
             "python3 - <<'EOF'\nfor p in [\"f\"]:\n    open(p, \"w\").write(\"x\")\nEOF",
             repo, {"unread path"}),
            # targets only the shell knows are not judged
            ("skipped: a redirect to a path holding a variable, in a repo",
             "echo x > \"$OUT/f\"", repo, set()),
            ("skipped: a relative redirect after a cd only the shell knows, in a repo",
             "cd \"$X\" && echo y > f", repo, set()),
            ("skipped: a relative inline write after a cd only the shell knows, in a repo",
             "cd \"$X\" && python3 -c 'open(\"f\",\"w\")'", repo, set()),
            # both at once
            ("inline Python and a redirect",
             f"python3 -c 'open(\"{repo}/f\",\"w\")' > {repo}/log", outside,
             {"shell", "python"}),
            # plain reads
            ("plain read", f"git -C {repo} log --oneline -3", outside, set()),
            ("pipe", f"grep -rn x {repo} | head", outside, set()),
        ]
        for label, command, cwd, want in cases:
            check(label, reasons(command, cwd), want)

        check("other tools pass", decide({"tool_name": "Read", "tool_input": {}}, config), None)
        with open(config, "w") as f:
            json.dump({"hooks": {HOOK: False}}, f)
        check("switched off", reasons(f"echo x > {repo}/f"), set())
        with open(config, "w") as f:
            f.write("{not json")
        got = decide({"tool_name": "Bash", "tool_input": {"command": "ls"}}, config)
        check("broken config fails closed", (got[0], got[1].startswith(HOOK)), (DENY, True))

    out = output({"tool_name": "Bash", "tool_input": {}},
                 lambda p: decide(p, "/nonexistent/config.json"), HOOK)["hookSpecificOutput"]
    check("malformed Bash call fails closed",
          (out["permissionDecision"], out["permissionDecisionReason"].startswith(HOOK)),
          (DENY, True))
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if not decide_cli(sys.argv[1:], decide_command):
        run_hook(decide, HOOK)
