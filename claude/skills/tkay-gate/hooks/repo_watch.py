#!/usr/bin/env python3
"""PreToolUse, PostToolUse and PostToolUseFailure hook on Bash: reports a repo change made
before `LFG!`.

gate.py denies the repo changes it can read from a command's text. A script, an
interpreter or a container runs past it, since nothing in its text says what it writes.
While the gate is closed, this hook records the working repo's state before each Bash
command - `git status`, each dirty file's mtime and size, HEAD and every branch, tag
and stash ref - and compares it after, whether the command succeeded or failed. A
difference is reported to the user and to Claude, and git holds the undo. It is a broken
gate when the command made it; the snapshot cannot tell, so a change another session
made in the same repo while the command ran is reported the same way. A tag a
`git fetch` brought in is not reported when the command runs nothing the parser rates a
write: the gate passes a fetch, and the tags on the commits it brings are part of it.

Only the repo the command starts in is watched; a script that writes into a second repo
is not seen. A repo outside the gate's repo roots, or under a scratch root, is outside the
gate and never watched. One snapshot file per call sits in the `repo-watch` folder under
the Claude Code config folder, and one older than a day is pruned.

The gate state, the roots and the config are gate.py's. Config, `~/.config/<skill>.json`:
`hooks.repo_watch` switches it off; a config that fails to load leaves it reporting
nothing, since the gate then denies every call it guards. A failure exits 1, which Claude
Code reports and ignores.

`repo_watch.py --selftest` runs its cases.
"""

import contextlib
import json
import os
import re
import subprocess
import sys
import time

import gate
from hook_support import claude_dir

HOOK = "repo_watch"
FOLDER = "repo-watch"
STALE_SECONDS = 24 * 3600


def git_out(repo, *args):
    proc = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                          timeout=10)
    return proc.stdout if proc.returncode == 0 else None


def watched_repo(cwd):
    """The top of the repo cwd is in, or None outside a repo root or inside scratch."""
    if not cwd:
        return None
    top = git_out(cwd, "rev-parse", "--show-toplevel")
    if not top:
        return None
    top = os.path.realpath(top.strip())
    if (top + "/").startswith(gate.GATE_SCRATCH_ROOTS) or not gate.inside_roots(top):
        return None
    return top


def dirty_paths(status_lines):
    """The paths `git status --porcelain=v1` lists that still exist, renames by new name."""
    paths = []
    for line in status_lines:
        path = line[3:].split(" -> ")[-1]
        if "D" not in line[:2]:
            paths.append(path)
    return paths


def snapshot(repo):
    """The repo's state: status, every dirty file's mtime and size, HEAD and its refs.

    The modification time and size of each dirty file catch a second edit to a file
    that is already modified, which leaves its status line as it was.
    """
    status = (git_out(repo, "status", "--porcelain=v1", "--untracked-files=all") or "")
    status = status.splitlines()
    content = []
    for path in dirty_paths(status):
        try:
            st = os.stat(os.path.join(repo, path))
        except OSError:
            continue
        content.append(f"{path} {st.st_mtime_ns} {st.st_size}")
    refs = git_out(repo, "for-each-ref", "--format=%(refname) %(objectname)",
                   "refs/heads", "refs/tags", "refs/stash")
    head = git_out(repo, "rev-parse", "--symbolic-full-name", "HEAD")
    head_oid = git_out(repo, "rev-parse", "--verify", "--quiet", "HEAD")
    return {"status": status, "content": content, "refs": (refs or "").splitlines(),
            "head": f"{(head or '').strip()} {(head_oid or '').strip()}"}


def read_only_fetch(command):
    """True when the command runs a `git fetch` and nothing the parser rates a write."""
    return gate.classify_command(command) == gate.READ and any(
        prog == "git" and gate.git_subcommand_args(args)[:1] == ["fetch"]
        for prog, args in gate.command_parser.invocations(command))


def changes(before, after, fetched=False):
    """What differs between two snapshots, one line per change.

    A tag a fetch brought in is not one: the gate lets through only a fetch that moves
    no local branch, and the tags on the commits it brings are what it is for. A tag
    that moved or went away is still a change, fetch or not.
    """
    out = []
    if before["head"] != after["head"]:
        out.append(f"HEAD {before['head'].strip()} -> {after['head'].strip()}")
    for key in ("refs", "status", "content"):
        gone = [line for line in before[key] if line not in after[key]]
        new = [line for line in after[key] if line not in before[key]]
        if key == "refs" and fetched:
            new = [line for line in new if not line.startswith("refs/tags/")]
        out += [f"- {line}" for line in gone] + [f"+ {line}" for line in new]
    return out


def state_path(watch_dir, payload):
    """One file per tool call, so parallel Bash calls never read each other's snapshot."""
    name = f"{payload['session_id']}-{payload.get('tool_use_id', '')}"
    return os.path.join(watch_dir, re.sub(r"[^A-Za-z0-9_.-]", "_", name))


def prune(watch_dir):
    """Drop snapshots no PostToolUse consumed: a call the gate denied never runs one."""
    try:
        names = os.listdir(watch_dir)
    except FileNotFoundError:
        return
    cutoff = time.time() - STALE_SECONDS
    for name in names:
        path = os.path.join(watch_dir, name)
        with contextlib.suppress(FileNotFoundError):
            if os.path.getmtime(path) < cutoff:
                os.remove(path)


def handle(payload, gate_open, watch_dir):
    """The hook's JSON output for one event, or None."""
    path = state_path(watch_dir, payload)
    if payload["hook_event_name"] == "PreToolUse":
        repo = None if gate_open else watched_repo(payload.get("cwd"))
        if repo is None:
            return None
        prune(watch_dir)
        os.makedirs(watch_dir, exist_ok=True)
        with open(path, "w") as f:
            json.dump({"repo": repo, "before": snapshot(repo)}, f)
        return None
    try:
        with open(path) as f:
            recorded = json.load(f)
    except FileNotFoundError:
        return None
    os.remove(path)
    command = (payload.get("tool_input") or {}).get("command") or ""
    found = changes(recorded["before"], snapshot(recorded["repo"]), read_only_fetch(command))
    if not found:
        return None
    shown = "\n".join(found[:10]) + ("\n..." if len(found) > 10 else "")
    return {
        "systemMessage": (f"⚠️ Before LFG!, {recorded['repo']} changed while a Bash "
                          f"command ran:\n{shown}"),
        "hookSpecificOutput": {
            "hookEventName": payload["hook_event_name"],
            "additionalContext": (
                f"The repo watch saw {recorded['repo']} change while this command ran, with "
                f"the LFG! gate closed:\n{shown}\nAnother session working in the same repo "
                "can make the same change. If this command could have written it, that is a "
                "broken gate: say so in one sentence, stop, and tell the user exactly what "
                "changed, as the gate's rule for breaking it says. If it could not, tell the "
                "user in one line that another process changed the repo."),
        },
    }


def main():
    payload = json.load(sys.stdin)
    if payload.get("tool_name") != "Bash":
        return
    config = gate.start()
    if config is None or not config.switched_on(HOOK):
        return
    result = handle(payload, gate.gate_is_open(payload.get("session_id")),
                    os.path.join(claude_dir(), FOLDER))
    if result:
        print(json.dumps(result))


def selftest():
    import tempfile
    failures = 0
    total = 0

    def check(name, got, expected):
        nonlocal failures, total
        total += 1
        ok = got == expected
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name} -> {got}"
              + ("" if ok else f" (want {expected})"))

    # Outside the harness's temporary folder, which is scratch whatever the config says.
    cache = os.path.expanduser("~/.cache")
    os.makedirs(cache, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as root:
        repo = os.path.join(root, "repo")
        watch_dir = os.path.join(root, "watch")
        plain = os.path.join(root, "plain")
        os.makedirs(plain)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        with open(os.path.join(repo, "a.txt"), "w") as f:
            f.write("a\n")
        subprocess.run(["git", "-C", repo, "-c", "user.email=t@t", "-c", "user.name=t", "-c",
                        "commit.gpgsign=false", "add", "a.txt"], check=True)
        subprocess.run(["git", "-C", repo, "-c", "user.email=t@t", "-c", "user.name=t", "-c",
                        "commit.gpgsign=false", "commit", "-q", "-m", "x"], check=True)

        def run(cwd, gate_open, action, after="PostToolUse", command=""):
            base = {"session_id": "s", "tool_use_id": "t", "tool_name": "Bash", "cwd": cwd,
                    "tool_input": {"command": command}}
            handle({**base, "hook_event_name": "PreToolUse"}, gate_open, watch_dir)
            action()
            result = handle({**base, "hook_event_name": after}, gate_open, watch_dir)
            return "reported" if result else None

        def edit_tracked():
            with open(os.path.join(repo, "a.txt"), "a") as f:
                f.write("b\n")

        def write_outside():
            with open(os.path.join(plain, "x"), "w") as f:
                f.write("x")

        def branch():
            subprocess.run(["git", "-C", repo, "branch", "feat"], check=True)

        remote = os.path.join(root, "remote.git")
        subprocess.run(["git", "clone", "-q", "--bare", repo, remote], check=True)
        subprocess.run(["git", "-C", remote, "tag", "v1"], check=True)
        subprocess.run(["git", "-C", repo, "remote", "add", "origin", remote], check=True)

        def fetch():
            subprocess.run(["git", "-C", repo, "fetch", "-q", "origin"], check=True)

        def tag(name):
            return lambda: subprocess.run(["git", "-C", repo, "tag", name], check=True)

        def config(text):
            path = os.path.join(root, "config.json")
            with open(path, "w") as f:
                f.write(text)
            return gate.start(path)

        # A repo under a scratch root, or outside the repo roots, is never watched.
        config(json.dumps({"repo_roots": [root], "scratch_roots": [root]}))
        check("repo under a scratch root", run(repo, False, edit_tracked), None)
        config(json.dumps({"repo_roots": [plain]}))
        check("repo outside the repo roots", run(repo, False, edit_tracked), None)
        config(json.dumps({"repo_roots": [root]}))
        check("edit of a tracked file, gate closed", run(repo, False, edit_tracked),
              "reported")
        check("write outside the repo, gate closed", run(repo, False, write_outside), None)
        check("new branch, gate closed", run(repo, False, branch), "reported")
        check("edit by a command that then failed, gate closed",
              run(repo, False, edit_tracked, "PostToolUseFailure"), "reported")
        check("edit of a tracked file, gate open", run(repo, True, edit_tracked), None)
        check("cwd outside any repo", run(plain, False, edit_tracked), None)
        check("tag brought in by a fetch, gate closed",
              run(repo, False, fetch, command="git fetch origin"), None)
        check("tag made with no fetch in the command, gate closed",
              run(repo, False, tag("v2"), command="./release.sh"), "reported")
        check("tag made by a script beside a fetch, gate closed",
              run(repo, False, tag("v3"), command="git fetch origin && ./release.sh"),
              "reported")
        check("edit beside a fetch, gate closed",
              run(repo, False, edit_tracked, command="git fetch origin"), "reported")
        check("no state left behind", os.listdir(watch_dir), [])
        # A config with no repo roots watches every repo.
        config("{}")
        check("no roots: edit of a tracked file, gate closed",
              run(repo, False, edit_tracked), "reported")
        check("a broken config loads nothing", config("{"), None)
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    try:
        main()
    except Exception as exc:
        print(f"{HOOK}: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
