#!/usr/bin/env python3
"""PreToolUse hook on Bash, Edit, Write, NotebookEdit and EnterWorktree: the house rules a
command can break whoever allowed it, in every state of the session.

It denies a push, which the user runs; a commit, merge, cherry-pick, revert or am on a
repo's default branch, outside the repos the config lists as worked on it; an `rm` of only
the harness's own scratch, which is per session and left behind anyway, so the delete
costs the org policy's rm prompt and buys nothing; an `rm` chained with other work, which
puts the whole command behind that prompt; and a write under /tmp outside a path the
user's own messages named, which the scratch_paths hook records, since a file there can
vanish mid-session. It asks before a new worktree, made only on the user's words, before
a commit in a repo whose path is built at run time, and before an `rm` that names a
scratch path beside one outside it.

It never changes a call's input. A config that fails to load denies every call it guards,
as does a crash.

Config, `~/.config/<skill>.json`: `hooks.guards` switches it off; `repos_on_default_branch`
lists the repos committed on their default branch by design. With no file, no repo is.

`guards.py --selftest` runs its cases; `--decide [--open] <command>` prints what it decides
for one Bash command.
"""

import os
import subprocess
import sys

from command_parser import (
    CHDIR_PROGRAMS, cd_target, command_lines, git_subcommand_args, help_only, invocations,
    invocations_with_moves, positionals, program_of, pushes_branch, resolved_dir, rm_paths,
    split_line, strip_prefix, uv_run_invocations, with_assigned_path,
)
from hook_support import (
    ASK, DENY, ON_WORDS, PATH_FIELD, ConfigError, config_path, decide_cli, load_config,
    output, read_lines, run_hook, strictest,
)

HOOK = "guards"
GUARDED_TOOLS = {"Bash", "EnterWorktree"} | set(PATH_FIELD)
# The folder under the Claude Code config folder where the scratch_paths hook records the
# /tmp paths each session's user named.
NAMED_PATHS_FOLDER = "scratch-paths"

PUSH_REASON = ("a push is the user's to run: print the exact command for them as a bracketed "
               "`! <command>` and attempt nothing else - no remote lookup, no other route")
WORKTREE_REASON = ("adds a worktree, which keeps its branch checked out and undeletable until "
                   f"the worktree is removed: {ON_WORDS}")
DEFAULT_BRANCH_REASON = ("commits on {branch}, the default branch of {repo}: create a branch "
                         "first (never work on the default branch)")
UNRESOLVED_REPO_REASON = ("commits in a repo whose path is built at run time, so the hook "
                          "cannot tell whether it is a default branch")
RM_CHAINED_REASON = ("rm runs in a call of its own: the org policy prompts on every rm, so an rm "
                     "chained with other work puts the whole command behind that prompt")
SCRATCH_RM_REASON = ("the harness scratch under /tmp/claude is per session and left behind "
                     "anyway: drop the rm and run the rest, since an rm here only raises the "
                     "org policy's prompt")
RM_ESCAPES_REASON = "rm names a path outside the scratch root next to a scratch path"
TMP_WRITE_REASON = ("/tmp can vanish mid-session: write the file under this session's "
                    "~/.cache/claude-handoff/<YYYY-MM-DD>-<slug>/ directory, or pipe it into "
                    "the next command")

# The harness's own scratch, per session.
SCRATCH_PREFIXES = ("/tmp/claude/", "/private/tmp/claude/")
SCRATCH_ROOTS = tuple(os.path.realpath(p.rstrip("/")) + "/" for p in SCRATCH_PREFIXES)
TMP_ROOT = os.path.realpath("/tmp") + "/"
# Bash writers whose every positional path the hook can read without path-sniffing.
TMP_WRITERS = {"mkdir", "touch", "cp", "mv", "tee"}
# Anything the shell would expand into a path this hook cannot see: variables, command
# substitution, the home directory, brace expansion.
UNRESOLVABLE_CHARS = set("$`~{")
# Commands that record a commit on whatever branch is checked out.
COMMIT_MAKERS = {"commit", "merge", "cherry-pick", "revert", "am"}
COMMIT_MAKER_NON_COMMITS = {"--abort", "--quit", "--skip", "--dry-run"}
BRANCH_CREATING_FLAGS = ("-c", "-C", "--create", "--force-create", "-b", "-B", "--orphan")


# ----- rm and /tmp ------------------------------------------------------------------------

def inside_scratch(path):
    # GOTCHA: a relative path, `~` or `$VAR` is not resolvable here, so it counts as outside.
    return os.path.isabs(path) and os.path.realpath(path).startswith(SCRATCH_ROOTS)


def scratch_rm_count(command):
    """How many rm invocations in the command, nested ones included, delete only literal
    paths inside the harness scratch root."""
    count = 0
    for prog, args in invocations(command):
        if prog != "rm" or UNRESOLVABLE_CHARS & set("".join(args)):
            continue
        paths = rm_paths(args)
        count += bool(paths) and all(inside_scratch(p) for p in paths)
    return count


def rm_chained(command):
    """True when an rm shares the command with a program other than rm, a cd or a no-op."""
    progs = [prog for prog, _ in invocations(command)
             if prog not in CHDIR_PROGRAMS | {"true", ":"}]
    return "rm" in progs and any(prog != "rm" for prog in progs)


def rm_escapes_scratch(command):
    for line in command_lines(command):
        try:
            segments, _ = split_line(line)
        except ValueError:
            return any(p in line for p in SCRATCH_PREFIXES)
        for words in segments:
            words = strip_prefix(words)
            if not words or program_of(words) != "rm":
                continue
            paths = rm_paths(words[1:])
            if (any(p.startswith(SCRATCH_PREFIXES) for p in paths)
                    and not all(inside_scratch(p) for p in paths)):
                return True
    return False


def unnamed_tmp(path, named):
    """True when path lands under /tmp and inside no path the user named."""
    if not os.path.isabs(path):
        return False
    real = os.path.realpath(path)
    if not real.startswith(TMP_ROOT):
        return False
    return not any(real == n or real.startswith(n.rstrip("/") + "/") for n in named)


def writes_unnamed_tmp(command, named):
    """True when a redirect, or a cp/mv destination or a mkdir/touch/tee path, lands under
    /tmp outside the paths the user named. An `rm` there is cleanup."""
    for line in command_lines(command):
        try:
            segments, targets = split_line(line)
        except ValueError:
            return "/tmp/" in line
        if any(unnamed_tmp(t, named) for t in targets):
            return True
        for words in segments:
            words = strip_prefix(words)
            if not words or program_of(words) not in TMP_WRITERS:
                continue
            paths = positionals(words[1:])
            if program_of(words) in ("cp", "mv"):
                paths = paths[-1:]
            if any(unnamed_tmp(p, named) for p in paths):
                return True
    return False


# ----- branches ---------------------------------------------------------------------------

def adds_worktree(prog, args):
    if prog != "git":
        return False
    rest = git_subcommand_args(args)
    return rest[:1] == ["worktree"] and positionals(rest[1:])[:1] == ["add"]


def git_out(repo_dir, *args):
    """A git read in repo_dir, or None when git cannot answer it."""
    try:
        proc = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True,
                              text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def default_branch(repo_dir):
    remote_head = git_out(repo_dir, "symbolic-ref", "--quiet", "--short",
                          "refs/remotes/origin/HEAD")
    if remote_head:
        return remote_head.split("/", 1)[-1]
    for name in ("main", "master"):
        if git_out(repo_dir, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}"):
            return name
    return None


def switched_to(sub, rest):
    """The branch a `git switch` or `git checkout` in the same command moves to, or None."""
    pos = positionals(rest)
    for flag in BRANCH_CREATING_FLAGS:
        if flag in rest:
            i = rest.index(flag)
            return rest[i + 1] if i + 1 < len(rest) else None
    if "--" in rest or len(pos) != 1:
        return None
    return pos[0] if sub in ("switch", "checkout") else None


def default_branch_commits(command, cwd, exempt):
    """A deny row for each commit the command makes on a repo's default branch, outside the
    repos in exempt.

    The working directory follows every `cd` and `git -C` in the command, and a branch
    switched to earlier in the same command counts as checked out. A git or filesystem
    lookup that fails adds no row: the hook denies everything when it raises. A path
    built by a substitution or a variable cannot be resolved here, so a commit made
    there asks instead.
    """
    out = []
    here = cwd
    switched = {}
    for prog, args, moves in invocations_with_moves(command):
        if prog in CHDIR_PROGRAMS:
            here = cd_target(here, prog, args) if moves else None
            continue
        if prog != "git":
            continue
        repo_dir, rest = here, list(args)
        while rest and rest[0] in ("-C", "-c", "--git-dir", "--work-tree", "--no-pager", "-P"):
            if rest[0] == "-C" and len(rest) > 1:
                repo_dir = resolved_dir(repo_dir, rest[1])
            rest = rest[2:] if rest[0] in ("-C", "-c", "--git-dir", "--work-tree") else rest[1:]
        if not rest:
            continue
        sub, rest = rest[0], rest[1:]
        if repo_dir is None:
            if sub in COMMIT_MAKERS and not COMMIT_MAKER_NON_COMMITS & set(rest):
                out.append((ASK, UNRESOLVED_REPO_REASON))
            continue
        top = git_out(repo_dir, "rev-parse", "--show-toplevel")
        if not top:
            continue
        top = os.path.realpath(top)
        if sub in ("switch", "checkout"):
            target = switched_to(sub, rest)
            created = any(f in rest for f in BRANCH_CREATING_FLAGS)
            # A bare `checkout <name>` restores a file unless <name> is a branch.
            if target and (created or git_out(repo_dir, "rev-parse", "--verify", "--quiet",
                                              f"refs/heads/{target}")):
                switched[top] = target
            continue
        if sub not in COMMIT_MAKERS or COMMIT_MAKER_NON_COMMITS & set(rest):
            continue
        if top in exempt:
            continue
        branch = switched.get(top) or git_out(repo_dir, "symbolic-ref", "--quiet", "--short", "HEAD")
        if branch and branch == default_branch(repo_dir):
            out.append((DENY, DEFAULT_BRANCH_REASON.format(branch=branch, repo=top)))
    return out


# ----- the hook ---------------------------------------------------------------------------

def decide_bash(command, cwd, named, exempt):
    command = with_assigned_path(command)
    out = []
    if scratch_rm_count(command):
        out.append((DENY, SCRATCH_RM_REASON))
    elif rm_chained(command):
        out.append((DENY, RM_CHAINED_REASON))
    if writes_unnamed_tmp(command, named):
        out.append((DENY, TMP_WRITE_REASON))
    for prog, args in (inner for outer in invocations(command)
                       for inner in uv_run_invocations(*outer)):
        if pushes_branch(prog, args) and not help_only(prog, args):
            out.append((DENY, PUSH_REASON))
        if adds_worktree(prog, args):
            out.append((ASK, WORKTREE_REASON))
    out.extend(default_branch_commits(command, cwd, exempt))
    if rm_escapes_scratch(command):
        out.append((ASK, RM_ESCAPES_REASON))
    return out


def decide_call(tool_name, tool_input, cwd, named, exempt):
    """The strictest row for one call, as (decision, reason), or None."""
    if tool_name == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            raise ValueError("Bash call without a command string")
        return strictest(decide_bash(command, cwd, named, exempt))
    if tool_name in PATH_FIELD:
        path = tool_input.get(PATH_FIELD[tool_name])
        return (DENY, TMP_WRITE_REASON) if isinstance(path, str) and unnamed_tmp(path, named) \
            else None
    if tool_name == "EnterWorktree":
        return (ASK, WORKTREE_REASON)
    return None


def exempt_repos(config):
    return tuple(os.path.realpath(os.path.expanduser(p))
                 for p in config.strings("repos_on_default_branch"))


def decide(payload, config_file=None):
    tool_name = payload.get("tool_name")
    if tool_name not in GUARDED_TOOLS:
        return None
    try:
        config = load_config(config_file or config_path(__file__))
        exempt = exempt_repos(config)
    except ConfigError as exc:
        return (DENY, f"{HOOK} failed closed: {exc}")
    if not config.switched_on(HOOK):
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input missing")
    named = read_lines(NAMED_PATHS_FOLDER, payload.get("session_id"))
    return decide_call(tool_name, tool_input, payload.get("cwd") or os.getcwd(), named, exempt)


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
    import tempfile

    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    def kind(decision):
        return decision[0] if decision else None

    s = SCRATCH_ROOTS[0]
    # (command, whether it holds an rm of only harness scratch, which is denied)
    count_cases = [
        (f"go list ./... > {s}deps.txt; grep x {s}deps.txt; rm -f {s}deps.txt", True),
        (f"rm -rf {s}build && make test", True),
        ("rm -rf /tmp/claude/build; make test", True),
        (f"a; rm -- {s}x {s}y; b", True),
        (f"(cd y && rm -rf {s}x)", True),
        (f"echo $(rm -rf {s}x)", True),
        (f'bash -c "make; rm -rf {s}x"', True),
        (f"cat <<EOF > {s}f\nhello\nEOF\nrm -rf {s}f", True),
        (f"if true; then\n  rm -rf {s}x\nfi", True),
        (f"rm -rf {s}x 2>/dev/null || true", True),
        ("a; rm -f $TMPDIR/x", False),
        (f"a; rm -rf {s}x ~/repos", False),
        (f"a; rm -rf {s}../../etc", False),
        (f"a; rm -rf {s}{{x,../..}}", False),
        (f"a; rm -rf {s}x /tmp/y", False),
        ("a; rmdir x", False),
        (f"python3 gate.py 'a; rm -rf {s}x'", False),
        (f"git commit -m 'drop; rm -rf {s}x'", False),
        (f"cat <<'EOF' > {s}f\nrm -rf {s}x\nEOF", False),
    ]
    for command, expected in count_cases:
        check(f"scratch rm {command!r}", bool(scratch_rm_count(command)), expected)

    named = (os.path.realpath("/tmp/claude/a.diff"), os.path.realpath("/tmp/claude/out"),
             os.path.realpath("/tmp/n.txt"))
    cases = [
        # (tool, input, expected decision, expected reason or None for any)
        ("Bash", f"rm {s}x", DENY, SCRATCH_RM_REASON),
        ("Bash", f"ls && rm -rf {s}build", DENY, SCRATCH_RM_REASON),
        ("Bash", "rm /x/a && echo done", DENY, RM_CHAINED_REASON),
        ("Bash", "find /x -name '*.orig' -exec rm {} +", DENY, RM_CHAINED_REASON),
        ("Bash", "cd /x && rm a", None, None),
        ("Bash", "rm /x/a /x/b", None, None),
        ("Bash", "touch /tmp/probe.md", DENY, TMP_WRITE_REASON),
        ("Bash", f"echo hi > {s}x", DENY, TMP_WRITE_REASON),
        ("Bash", "git show x > /tmp/claude/a.diff", None, None),
        ("Bash", "git show x > /private/tmp/claude/a.diff", None, None),
        ("Bash", "mkdir -p /tmp/claude/out/d", None, None),
        ("Bash", "git show x > /tmp/claude/a.diff2", DENY, TMP_WRITE_REASON),
        ("Bash", "cp /tmp/claude/x /y/x", None, None),
        ("Write", {"file_path": "/tmp/claude/out/x.md"}, None, None),
        ("Write", {"file_path": "/tmp/claude/outside.md"}, DENY, TMP_WRITE_REASON),
        ("Write", {"file_path": "/tmp/n.txt"}, None, None),
        ("Edit", {"file_path": "/x/y.md"}, None, None),
        ("Bash", f"rm -rf {s}x ~/repos", ASK, RM_ESCAPES_REASON),
        ("Bash", "git push origin b", DENY, PUSH_REASON),
        ("Bash", "git -C /x push", DENY, PUSH_REASON),
        ("Bash", "git lfs push origin b", DENY, PUSH_REASON),
        ("Bash", "bash -c 'git push'", DENY, PUSH_REASON),
        ("Bash", "git push --help", None, None),
        ("Bash", "git fetch origin", None, None),
        ("Bash", "git worktree add ../y b", ASK, WORKTREE_REASON),
        ("Bash", "git worktree list", None, None),
        ("EnterWorktree", {}, ASK, WORKTREE_REASON),
        ("Read", {"file_path": "/tmp/x"}, None, None),
        ("mcp__x__frob", {}, None, None),
    ]
    for tool, tool_input, expected, reason in cases:
        got = decide_call(tool, {"command": tool_input} if tool == "Bash" else tool_input,
                          "/", named, ())
        check(f"{tool} {tool_input}", (kind(got), got[1] if got and reason else None),
              (expected, reason))

    with tempfile.TemporaryDirectory() as root:
        def repo(name, branch, remote_head=True):
            path = os.path.join(root, name)
            subprocess.run(["git", "init", "-q", "-b", branch, path], check=True)
            subprocess.run(["git", "-C", path, "-c", "user.email=t@t", "-c", "user.name=t",
                            "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                            "-m", "x"], check=True)
            if remote_head:
                subprocess.run(["git", "-C", path, "update-ref", f"refs/remotes/origin/{branch}",
                                "HEAD"], check=True)
                subprocess.run(["git", "-C", path, "symbolic-ref", "refs/remotes/origin/HEAD",
                                f"refs/remotes/origin/{branch}"], check=True)
            return path

        on_main = repo("on-main", "main")
        on_feature = repo("on-feature", "main")
        subprocess.run(["git", "-C", on_feature, "switch", "-q", "-c", "feat"], check=True)
        on_master = repo("on-master", "master", remote_head=False)
        exempt = repo("exempt", "main")
        not_repo = os.path.join(root, "plain")
        os.makedirs(not_repo)
        branch_cases = [
            # (cwd, command, expected decision)
            (not_repo, f"git -C {on_main} commit -m x", DENY),
            (on_main, "git commit -m x", DENY),
            (not_repo, f"cd {on_main} && git add -A && git commit -m x", DENY),
            (not_repo, f"git -C {on_main} merge feat", DENY),
            (not_repo, f"git -C {on_master} commit -m x", DENY),
            (on_feature, "git commit -m x", None),
            (not_repo, f"git -C {on_main} switch -c feat2 && git -C {on_main} commit -m x", None),
            (not_repo, f"git -C {on_feature} switch main && git -C {on_feature} commit -m x", DENY),
            (not_repo, f"git -C {on_main} merge --abort", None),
            (not_repo, f"git -C {on_main} checkout README.md && git -C {on_main} commit -m x", DENY),
            (not_repo, f"git -C {exempt} commit -m x", None),
            (not_repo, f"git -C $(echo {on_main}) commit -m x", ASK),
            (not_repo, f"cd $(echo {on_main}) && git commit -m x", ASK),
            (on_main, f"(cd {on_feature}) && git commit -m x", ASK),
            (on_main, f"cd {on_feature} && git commit -m x", None),
            (on_feature, f"pushd {on_main} && git commit -m x", DENY),
            (not_repo, "git commit -m x", None),
        ]
        exempt_list = (os.path.realpath(exempt),)
        for cwd, command, expected in branch_cases:
            got = decide_call("Bash", {"command": command}, cwd, (), exempt_list)
            check(f"branch {command!r} in {os.path.basename(cwd)}", kind(got), expected)

        # Each config state, read through the hook's own entry point.
        def write(name, text):
            path = os.path.join(root, name)
            with open(path, "w") as f:
                f.write(text)
            return path

        configs = {
            "valid": write("valid.json", json.dumps({"repos_on_default_branch": [exempt]})),
            "missing": os.path.join(root, "missing.json"),
            "unparsed": write("unparsed.json", "["),
            "wrong type": write("wrong.json", json.dumps({"repos_on_default_branch": exempt})),
            "off": write("off.json", json.dumps({"hooks": {"guards": False}})),
        }

        def run(command, config):
            return decide({"tool_name": "Bash", "tool_input": {"command": command},
                           "cwd": not_repo, "session_id": "s"}, configs[config])

        check("valid config: exempt repo commits", kind(run(f"git -C {exempt} commit -m x",
                                                            "valid")), None)
        check("missing config: no repo exempt", kind(run(f"git -C {exempt} commit -m x",
                                                         "missing")), DENY)
        for label in ("unparsed", "wrong type"):
            got = run("ls", label) or (None, "")
            check(f"{label} config: every call denied", (kind(got), HOOK in got[1]), (DENY, True))
        check("broken config: Read left alone",
              decide({"tool_name": "Read", "tool_input": {}}, configs["unparsed"]), None)
        check("switched off", run("git push", "off"), None)

    def hook(payload):
        return decide(payload, os.path.join("/nonexistent", "config.json"))

    out = output({"tool_name": "Bash", "tool_input": {}}, hook, HOOK)["hookSpecificOutput"]
    check("malformed Bash call fails closed",
          (out["permissionDecision"], out["permissionDecisionReason"].startswith(HOOK)),
          (DENY, True))
    for mode, opens_with_rating in (("auto", True), ("default", False)):
        out = (output({"tool_name": "Bash", "permission_mode": mode,
                       "tool_input": {"command": "git worktree add ../y b"}},
                      hook, HOOK) or {}).get("hookSpecificOutput", {})
        check(f"ask reason in {mode} mode",
              out.get("permissionDecisionReason", "").startswith("🟠 WRITE · "),
              opens_with_rating)
        check(f"input unchanged in {mode} mode", "updatedInput" in out, False)
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if not decide_cli(sys.argv[1:], decide_command):
        run_hook(decide, HOOK)
