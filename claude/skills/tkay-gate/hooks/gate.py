#!/usr/bin/env python3
"""PreToolUse hook on Bash, Edit, Write, NotebookEdit and EnterWorktree: the `LFG!` gate. It
also runs on SessionStart, to warn when it has no config.

Before `LFG!` - while the state lfg_state.py records for the session is not open - it
denies a change to a git repo with the refusal line: an Edit, Write or NotebookEdit of a
file in one, EnterWorktree, and a Bash command whose text changes one. It only allows,
asks or denies, and never changes a call's input.

What a Bash command can change is the command parser's to say, which this hook imports
and never copies. The gate passes a read; a command that changes only state outside every
repo - a cluster, a remote, a registry, processes - and saves no file of its own, which
the hooks that guard that state judge; opaque code - an interpreter, a container, a
script, a test run - whose repo changes repo_watch.py reports, unless a test run's own
flags write beside the tests; and a write that lands in a scratch root or outside every
repo root. A file with more than one name counts as neither, and a hard link out of a
repo is held: the second name is the repo file itself, and no path shows it. Every other
write holds: a program the parser has never met asks instead of
denying, so a read it has not met never gets the refusal line; one held only by a path
the shell builds at run time is told to write it out; a fetch into a ref of its own is
told to read FETCH_HEAD. A path a command assigns to a variable in its first statement,
unquoted and absolute, is read in place of every `$NAME` after it. A clone that lands
outside the repo roots and outside scratch asks in every gate state.

A gitignored file counts as outside the repo, except under the Claude Code config folder,
which keeps this hook's own state in files it ignores, and in any `.claude/` folder,
whose settings grant permissions.

Config, `~/.config/<skill>.json`: `hooks.gate` switches it off; `repo_roots` lists the
folders whose repos it guards; `scratch_roots` the folders that count as scratch beside
the harness's own (its temporary folder, its plans and its memory folders);
`workplace_extension` names a file of rows a workplace adds to the parser's tables, and
may add REMOTE_ONLY_CLIS, a set of cloud clients the gate passes whatever their verb. With
no file it guards every git work tree, counts only the harness's own folders as scratch,
and says so at session start. A file or an extension that does not load denies every
call it guards, naming why, as does a crash.

`gate.py --selftest` runs its cases; `--decide [--open] <command>` prints what it decides
for one Bash command, with the gate closed or open.
"""

import json
import os
import re
import shlex
import stat
import subprocess
import sys

import command_parser
from command_parser import (
    CHDIR_PROGRAMS, CHILD_WRAPPERS, DANGER_PROGRAMS, GH_GLOBAL_VALUE_FLAGS, HANDLERS,
    HARMLESS_TARGETS, KUBECTL_GLOBAL_VALUE_FLAGS, LOOP_HEADERS, PUBLISHING_SCRIPTS, PYTHON_RE,
    READ, READ_PROGRAMS, RUNS_CODE, SCRIPT_HANDLERS, SCRIPT_OUTPUTS, SHELL_EXPANSION_CHARS,
    SHELLS, TAR_EXTRACT_LONG, TAR_EXTRACT_SHORT, WRITE_PROGRAMS, cd_sticks, cd_target,
    changes_only_outside_repos, classify_command, classify_program, classify_words,
    command_lines, cp_paths, env_chdir, git_global_width, git_merge_file_writes,
    git_subcommand_args, git_trace_files,
    go_may_rewrite_module, go_without_dir, helm_words, ln_paths, mode_paths, parse_line,
    path_from, positionals, program_of, python_script, resolved_dir, rm_paths, shell_body,
    split_globals, split_prefix, strip_prefix, unknown_programs_as, uv_run_command,
    uv_run_tail, uv_runs, with_assigned_path,
)
from hook_support import (
    ASK, DENY, PATH_FIELD, answer, claude_dir, config_path, decide_cli,
    load_config, read_lines, skill_name, strictest,
)

HOOK = "gate"
CONFIG = config_path(__file__)
GUARDED_TOOLS = {"Bash", "EnterWorktree"} | set(PATH_FIELD)

REFUSAL = 'YOU MUST WRITE "LFG!" for me to actually start implementing.'
# A Bash command's write target is often not in its text, so the gate can deny a command
# that changes no repo, and a session that only takes another route leaves the misread unfixed.
BASH_REFUSAL = (REFUSAL + " If this command changes no repo, the hook misread it: record "
                "that as a bycatch row before anything else.")
# The folder under the Claude Code config folder where lfg_state.py records each session's
# gate state.
STATE_FOLDER = "lfg-state"
OPEN_STATES = {"open", "one-turn"}

# Bash writers whose every positional path the gate can read without path-sniffing.
SCRATCH_WRITERS = {"mkdir", "touch", "cp", "mv", "tee", "rm"}
# Writers of a mode or an owner, never of content: their first positional is the mode or
# the owner, and the paths follow it.
MODE_WRITERS = {"chmod", "chown", "chgrp"}
# The rsync options that reach past its target: each deletes its sources, writes a file
# elsewhere, runs another program, writes through a link inside the target, or gives a
# file outside the target a second name there.
RSYNC_OPTIONS_PAST_TARGET = {
    "--remove-source-files", "--remove-sent-files", "--log-file", "--backup-dir",
    "--partial-dir", "--temp-dir", "--write-batch", "--only-write-batch", "--rsh",
    "--rsync-path", "--keep-dirlinks", "--link-dest"}
# An ln word that asks for a symlink: -s among ln's switches that take no value.
LN_SYMBOLIC_SWITCHES_RE = re.compile(r"-[bdfFhiLnPrTvw]*s[bdfFhiLnPrTvws]*")
# The same options in their short form: -e, -T and -K.
RSYNC_SHORT_OPTIONS_PAST_TARGET = set("eTK")
# An RSYNC_* variable can set one of those options - RSYNC_PARTIAL_DIR, RSYNC_RSH - and the
# words of the rsync itself never show it.
RSYNC_ENV_RE = re.compile(r"\bRSYNC_[A-Za-z0-9_]*=")
# A glob can expand into a repo whatever the literal path around it says.
GLOB_CHARS = set("*?[")
# The unzip switches that leave where it writes alone. `-:` lets a name in the archive climb
# out with `../`, and `-T` writes the archive itself, so neither is here.
UNZIP_SAFE_SHORT = set("qonujabCLX")
# These variables hold default switches the words of the unzip never show.
UNZIP_ENV_RE = re.compile(r"\bUNZIP(?:OPT)?=")
# GOTCHA: the lexer strips quotes, so a `~` the shell leaves literal ('~', "~", \~) reaches the
# scratch check looking like one it expands, and the shell expands `~` with its own HOME, which
# the command may set. A command holding either expands no `~` at all; one that only reads
# `$HOME` or `${HOME}` sets nothing.
NO_HOME_EXPANSION_RE = re.compile(r"""['"\\]~|(?<!\$)(?<!\$\{)HOME|\$\{HOME[^}]""")
# An assignment can reach the body of a `sh -c` after it, whose own text never shows it.
ASSIGNMENT_RE = re.compile(r"(?<![-\w])[A-Za-z_]\w*\+?=")
# The words that open and close a loop's body, where a statement runs again after those below.
LOOP_BODY_RE = re.compile(r"(?:^|[;&|\n])\s*(?:do|done)\b")
CLONE_VALUE_FLAGS = {"-u", "--upstream-remote-name", "-g", "--group"}

# What the config sets, once per process: the folders whose repos the gate guards, by
# their names as written and resolved, and the scratch roots. The first scratch root is
# the harness's temporary folder, which stands in for a path built at run time.
REPO_ROOT_NAMES = ()
REPO_ROOTS = ("/",)
GATE_SCRATCH_ROOTS = ()
CLAUDE_HOME = ""
MEMORY_ROOT_RE = re.compile(r"$^")
# Why the config or the extension it names did not load, or None.
CONFIG_ERROR = None


def root(path):
    """path resolved, with one trailing slash, so a prefix test matches only what lies
    inside it."""
    return os.path.realpath(os.path.expanduser(path)).rstrip("/") + "/"


def apply_config(config):
    """Set the roots and load the extension a config names; ConfigError or the extension's
    own error when either does not load. A config that names no repo root - a missing one
    included - guards every git work tree, and one that names no scratch root counts only
    the harness's own folders as scratch."""
    global REPO_ROOT_NAMES, REPO_ROOTS, GATE_SCRATCH_ROOTS, CLAUDE_HOME, MEMORY_ROOT_RE
    home = claude_dir()
    harness = ("/tmp/claude", os.path.join(home, "plans"))
    names = tuple(config.strings("repo_roots"))
    REPO_ROOT_NAMES = names
    # No roots named guards every repo: "/" holds every path.
    REPO_ROOTS = tuple(root(p) for p in names) or ("/",)
    GATE_SCRATCH_ROOTS = tuple(root(p) for p in harness + tuple(config.strings("scratch_roots")))
    CLAUDE_HOME = root(home)
    MEMORY_ROOT_RE = re.compile("^" + re.escape(root(os.path.join(home, "projects")))
                                + r"[^/]+/memory/")
    command_parser.load_extension(config.path("workplace_extension"))


def start(config_file=CONFIG):
    """Read the config as the hook does when it starts: the parsed config, or None with
    CONFIG_ERROR set when it does not load."""
    global CONFIG_ERROR
    CONFIG_ERROR = None
    try:
        config = load_config(config_file)
        apply_config(config)
    except Exception as exc:
        CONFIG_ERROR = f"{config_file} did not load: {type(exc).__name__}: {exc}"
        return None
    return config


def under_gate_scratch(path):
    """True when path is a literal absolute path under a gate scratch root. A word the
    shell expands at run time is never inside one: `$X` after a scratch root can carry
    `..` back out of it."""
    if (not isinstance(path, str) or not os.path.isabs(path)
            or SHELL_EXPANSION_CHARS & set(path)):
        return False
    real = os.path.realpath(path)
    return real.startswith(GATE_SCRATCH_ROOTS) or bool(MEMORY_ROOT_RE.match(real))


def has_second_name(path):
    """True when path names an existing regular file with more than one hard link.

    GOTCHA: a write to such a file changes it under its other name too, which may lie in a
    repo, and nothing in the path shows it: a symlink resolves, a hard link does not.
    The check holds for the file a command names, never for what a folder it names holds:
    a copy into a folder, or a recursive mode change, still reaches a second name inside it.
    """
    if not isinstance(path, str) or not os.path.isabs(path):
        return False
    try:
        status = os.stat(path)
    except (OSError, ValueError):
        return False
    return stat.S_ISREG(status.st_mode) and status.st_nlink > 1


def inside_gate_scratch(path):
    """True when a write to path lands in a gate scratch root and nowhere else: the path
    lies under one, and names no file that has a second name."""
    return under_gate_scratch(path) and not has_second_name(path)


# A path with no character any shell expands, and no dash that would make it an option.
PLAIN_PATH_RE = re.compile(r"[\w./][\w./-]*")


def copies_to_dev_null(args):
    """True for a cp of one file onto /dev/null, which changes no file."""
    # GOTCHA: an option, or a word the shell expands into one, can name another target -
    # `-t <dir>` - so only one plain path before it counts.
    return len(args) == 2 and args[1] == "/dev/null" and bool(PLAIN_PATH_RE.fullmatch(args[0]))


def links_file_from_outside_scratch(here, prog, args, targets):
    """True when an ln or a cp gives a file outside the gate scratch roots a second name: a
    hard ln, or a cp told to link. A later write to that name changes the file itself, and
    in the same command line the name does not exist yet when the gate decides."""
    end = args.index("--") if "--" in args else len(args)
    switches = [a for a in args[:end] if a.startswith("-") and not a.startswith("--")]
    if prog == "ln":
        # GOTCHA: only a word made of ln's valueless switches counts as -s: `-Ssuffix`
        # holds an s and makes a hard link.
        hard = "--symbolic" not in args[:end] and not any(
            LN_SYMBOLIC_SWITCHES_RE.fullmatch(a) for a in switches)
    else:
        # GNU cp takes any prefix of a long option that names only one, so --li is --link.
        hard = any("l" in a for a in switches) or any(
            len(a) > 2 and "--link".startswith(a) for a in args[:end])
    if not hard:
        return False
    sources = [p for p in positionals(args[:end]) + args[end + 1:] if p not in targets]
    return not sources or not all(under_gate_scratch(path_from(here, s)) for s in sources)


def inside_roots(path):
    return (os.path.realpath(path) + "/").startswith(REPO_ROOTS)


def writes_outside_roots(here, args):
    """True when the working directory and every path among args lie outside the repo roots.

    A program the gate cannot read may write to its working directory or to any path it is
    given, so both must be known; a word built at run time could point anywhere.
    """
    if here is None or inside_roots(here):
        return False
    for arg in args:
        # A word with a space in it is an inline script, which can write anywhere.
        if (SHELL_EXPANSION_CHARS & set(arg)) or any(c.isspace() for c in arg):
            return False
        value = arg.partition("=")[2] if "=" in arg else arg
        if "/" in value or value.startswith(("~", ".")):
            path = resolved_dir(here, value)
            if path is None or inside_roots(path) or has_second_name(path):
                return False
    return True


def saved_outside_repos(here, target):
    """True when a file a program saves, as its text names it, lands in a gate scratch root
    or outside the repo roots: a literal path, resolved against a known directory."""
    path = path_from(here, target)
    if path is None or SHELL_EXPANSION_CHARS & set(path):
        return False
    return inside_gate_scratch(path) or not (inside_roots(path) or has_second_name(path))


def outside_repos(path):
    """True when path is a literal file in no git work tree.

    An existing directory never is: `rm -r` of one takes any repo inside it along.
    """
    if path is None or (SHELL_EXPANSION_CHARS | GLOB_CHARS) & set(path):
        return False
    real = os.path.realpath(path)
    return not os.path.isdir(real) and not inside_repo(real)


def inside_repo(path):
    """True when path lies in a git work tree under a repo root, outside the scratch roots,
    unless it is an ignored file the session does not trust."""
    if (not isinstance(path, str) or not os.path.isabs(path) or under_gate_scratch(path)
            or not inside_roots(path)):
        return False
    real = os.path.realpath(path)
    here = os.path.dirname(real)
    while True:
        if os.path.exists(os.path.join(here, ".git")):
            return not untrusted_ignored(here, real)
        parent = os.path.dirname(here)
        if parent == here:
            return False
        here = parent


def untrusted_ignored(repo, path):
    """True when the repo ignores path and the session trusts nothing kept there.

    GOTCHA: the gate's own state lives in ignored files under the Claude Code config
    folder, and a repo's .claude/ holds settings.local.json, whose rules grant
    permissions; an ignored file in either would let the session open its own gate.
    """
    if (path + "/").startswith(CLAUDE_HOME) or ".claude" in os.path.relpath(
            path, repo).split(os.sep):
        return False
    return git_ignores(repo, path)


def git_ignores(repo, path):
    """True when the repo ignores path. git check-ignore never counts a file the index holds,
    so a tracked file stays guarded whatever the ignore rules say; a git that cannot answer
    counts as not ignoring it."""
    try:
        done = subprocess.run(["git", "-C", repo, "check-ignore", "-q", "--", path],
                              capture_output=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0


# ----- clones -----------------------------------------------------------------------------

def clone_outside_roots_reason():
    roots = ", ".join(REPO_ROOT_NAMES) or "the repo roots"
    return f"clones a repo outside {roots}, where the gate would not guard it"


GIT_CLONE_VALUE_FLAGS = {"--depth", "-b", "--branch", "-o", "--origin", "--filter",
                         "--reference", "-c", "--config", "--separate-git-dir", "-j", "--jobs",
                         "--shallow-since", "--shallow-exclude", "-u", "--upload-pack",
                         "--template", "--bundle-uri"}


def git_target_dir(here, args):
    """The directory a git invocation changes: the clone's destination for `clone`, the
    `-C` directory or the working directory otherwise, or None when built at run time."""
    repo_dir, rest = here, list(args)
    while rest and git_global_width(rest[0]):
        if rest[0] == "-C" and len(rest) > 1:
            repo_dir = resolved_dir(repo_dir, rest[1])
        rest = rest[git_global_width(rest[0]):]
    if rest[:1] != ["clone"] or repo_dir is None:
        return repo_dir
    clone_args, _ = split_globals(rest[1:], GIT_CLONE_VALUE_FLAGS)
    pos = positionals(clone_args)
    if not pos:
        return None
    dest = pos[1] if len(pos) > 1 else pos[0].rstrip("/").rsplit("/", 1)[-1]
    dest = re.sub(r"\.git$", "", dest) if len(pos) == 1 else dest
    return resolved_dir(repo_dir, dest)


# Every GIT_ variable but the ones known to name no file or folder git writes, the setting that
# names a work tree, and a variable whose name the shell builds, which may be any.
GIT_PLACE_RE = re.compile(
    r"\bGIT_(?!(?:AUTHOR|COMMITTER|EDITOR|SEQUENCE_EDITOR|PAGER|TERMINAL_PROMPT|SSH|ASKPASS"
    r"|MERGE_AUTOEDIT|OPTIONAL_LOCKS)(?:_[A-Z0-9_]+)?\b)[A-Z]|(?i:core\.worktree)"
    r"|\$\{?\w+\}?\w*\+?=|\b(?:export|declare|typeset)\s+(?:-\w+\s+)*[\"']?\$")
GIT_SEPARATE_DIR = "--separate-git-dir"
# The settings a -c may give, by name: any other could name a place or an alias.
GIT_SAFE_SETTING_RE = re.compile(
    r"(?i:(?:user|commit|tag|gpg|advice|color|http|protocol|init|merge|rebase|pull|fetch|log"
    r"|diff|status)\.|core\.(?:editor|pager|autocrlf|quotepath)=)")
# The subcommands whose writes stay in the repo git runs in, whatever words they are given.
GIT_OWN_REPO_SUBCOMMANDS = {
    "add", "am", "branch", "checkout", "cherry-pick", "clean", "commit", "fetch", "gc", "merge",
    "mv", "notes", "pull", "rebase", "reflog", "remote", "reset", "restore", "revert", "rm",
    "stash", "switch", "tag"}


def git_stays_in_its_directory(command, here, args):
    """True when a git command's working directory and -C are the only place it can write.

    Everything else that could point git at a repo has to be known to stay outside the repo
    roots, so an option, a setting or a GIT_ variable the gate does not know answers False.
    """
    rest = git_subcommand_args(args)
    own = args[:len(args) - len(rest)]
    if not rest:
        return True
    sub, given = rest[0], rest[1:]
    if GIT_PLACE_RE.search(command) or sub.startswith("-") or SHELL_EXPANSION_CHARS & set(sub):
        return False
    base = git_target_dir(here, [*own, "status"])
    # A clone leaves the repo it is run from alone.
    if base is None or (sub != "clone" and git_dir_inside_roots(base)):
        return False
    places = []
    for option, value in zip(own, own[1:] + [""]):
        if option == "-c" and not GIT_SAFE_SETTING_RE.match(value):
            return False
        if option.startswith(("--git-dir", "--work-tree")):
            places.append(option.partition("=")[2] or value)
    # A clone's destination is the clone check's, and its source is only read.
    if sub == "clone":
        # git takes any start of an option that fits no other, `--sep` and up here.
        given = [w for before, w in zip(["", *given], given) if w.startswith("--")
                 or (len(before) > 4 and GIT_SEPARATE_DIR.startswith(before))]
    if sub not in GIT_OWN_REPO_SUBCOMMANDS:
        places += [w.partition("=")[2] if w.startswith("--") else w[2:] if w.startswith("-") else w
                   for w in given]
    return all(not SHELL_EXPANSION_CHARS & set(p)
               and not guarded(os.path.join(base, os.path.expanduser(p)))
               for p in places if p)


def guarded(path):
    """True when path lies inside a repo root and outside every gate scratch root."""
    real = os.path.realpath(path) + "/"
    return inside_roots(path) and not real.startswith(GATE_SCRATCH_ROOTS)


def git_dir_inside_roots(directory):
    """True when the repo a directory belongs to keeps its history inside a repo root: a
    worktree's or a separated repo's .git is a file that names it."""
    here = os.path.realpath(directory)
    while True:
        dot_git = os.path.join(here, ".git")
        if os.path.isfile(dot_git):
            try:
                with open(dot_git) as f:
                    named = f.readline().partition("gitdir:")[2].strip()
            except (OSError, UnicodeDecodeError):
                return True
            return guarded(os.path.join(here, named))
        if os.path.exists(dot_git):
            return guarded(dot_git)
        parent = os.path.dirname(here)
        if parent == here:
            return False
        here = parent


def clone_destination(here, prog, args):
    """The directory a git, gh or glab clone lands in, None when it is known only at run
    time, or "" when the command clones nothing."""
    if prog == "git":
        return git_target_dir(here, args) if git_subcommand_args(args)[:1] == ["clone"] else ""
    if prog not in ("gh", "glab"):
        return ""
    rest = args[:args.index("--")] if "--" in args else args
    rest, seen = split_globals(rest, GH_GLOBAL_VALUE_FLAGS | CLONE_VALUE_FLAGS)
    pos = positionals(rest)
    if pos[:2] != ["repo", "clone"]:
        return ""
    if here is None:
        return None
    if len(pos) > 3:
        return resolved_dir(here, pos[3])
    # glab clones every repo of a group into the working directory.
    if "-g" in seen or "--group" in seen:
        return here
    return resolved_dir(here, pos[2].rstrip("/").rsplit("/", 1)[-1]) if len(pos) == 3 else None


def clone_decisions(command, cwd):
    """An ask for each clone that lands outside the repo roots and outside scratch.

    The working directory follows every `cd` the line's own shell runs.
    """
    out = []
    here = cwd
    for line in command_lines(command):
        try:
            segments, _, apart, _ = parse_line(line)
        except ValueError:
            continue
        for segment, moves in zip(segments, cd_sticks(segments, apart)):
            words = strip_prefix(segment)
            if not words:
                continue
            prog = program_of(words)
            if prog in CHDIR_PROGRAMS:
                here = cd_target(here, prog, words[1:]) if moves else None
                continue
            dest = clone_destination(here, prog, words[1:])
            if dest == "":
                continue
            if dest is None or not (inside_roots(dest) or inside_gate_scratch(dest)):
                out.append((ASK, clone_outside_roots_reason()))
    return out


# ----- what passes the closed gate ----------------------------------------------------------

def expand_home(word):
    return os.path.expanduser(word) if word == "~" or word.startswith("~/") else word


INTERPRETERS = {"node", "deno", "bun", "npx", "bunx", "osascript"}
CONTAINER_ENGINES = {"docker", "podman", "nerdctl"}


def runs_opaque_code(words):
    """True for an interpreter, a container or a script: what it writes is not in its text.

    The gate lets these run, and the repo watch reports a repo change one makes. A known
    in-place editor such as `perl -i` or `sed -i` is not one: its target is in its text.
    """
    prog, args = program_of(words), words[1:]
    pos = positionals(args)
    if PYTHON_RE.fullmatch(prog):
        # A script the parser has its own handler for writes where its arguments say.
        script = python_script(args)
        return not (script and os.path.basename(script) in set(SCRIPT_HANDLERS) | PUBLISHING_SCRIPTS)
    if prog in INTERPRETERS:
        return True
    if prog == "uv":
        return uv_runs(args)
    if prog == "go":
        return positionals(go_without_dir(args))[:1] == ["run"]
    if prog == "cargo":
        return pos[:1] == ["run"]
    if prog in CONTAINER_ENGINES:
        return pos[:1] == ["run"] or pos[:2] == ["container", "run"]
    # Each runs the plugin's own install, update or delete hook.
    if prog == "helm":
        _, _, helm_pos = helm_words(args)
        return helm_pos[:1] == ["plugin"] and helm_pos[1:2] in (
            ["install"], ["add"], ["update"], ["up"], ["uninstall"], ["rm"], ["remove"])
    # A shell runs a script file, unless it runs a -c body the parser reads as commands.
    if prog in SHELLS:
        return shell_body(args) is None and bool(pos)
    # A known program called by its path, such as /bin/cp, keeps its own rating.
    return "/" in words[0] and not known_program(prog)


def known_program(prog):
    return (prog in HANDLERS or prog in READ_PROGRAMS or prog in WRITE_PROGRAMS
            or prog in DANGER_PROGRAMS)


# gh and glab groups whose writes land on GitLab or GitHub alone, and the verbs in them that
# write a checkout, a branch or files here instead.
GH_REMOTE_GROUPS = {"api", "mr", "pr", "issue", "ci", "run", "label", "variable", "secret",
                    "workflow", "schedule", "cache"}
GH_LOCAL_SUBS = {"checkout", "clone", "download", "sync", "artifact", "develop"}


def gh_writes_remote_only(args):
    rest, _ = split_globals(args, GH_GLOBAL_VALUE_FLAGS)
    group, sub = (positionals(rest) + ["", ""])[:2]
    return group in GH_REMOTE_GROUPS and sub not in GH_LOCAL_SUBS


def defaults_writes_a_named_domain(args):
    """True when a defaults verb that changes only its domain names that domain, which
    cfprefsd keeps in the user's Library, in no repo.

    A domain may also be a path to any plist, with or without the extension, so one with
    a `/`, a `.plist` or a shell expansion is left to the rules for a path.
    """
    pos = positionals(split_globals(args, {"-host"})[0])
    if len(pos) < 2 or pos[0] not in ("write", "delete", "rename", "import"):
        return False
    domain = pos[1]
    return not ("/" in domain or domain.endswith(".plist")
                or (SHELL_EXPANSION_CHARS | {"~"}) & set(domain))


def claude_plugin_user_scope(args):
    """True for `claude plugin`, which writes the user's plugins folder, unless its scope is
    the project's or the local one, which write the working directory's .claude/settings."""
    rest, seen = split_globals(args, {"-s", "--scope"})
    scope = seen.get("-s", seen.get("--scope", "user"))
    return rest[:1] == ["plugin"] and scope == "user"


def claude_mcp_writes_user_config(args):
    """True for a `claude mcp` add or remove that writes only ~/.claude.json, where the user
    and the local scope both keep their servers. The project scope writes the working
    directory's .mcp.json.

    GOTCHA: a remove with no scope takes the server out of whichever scope has it,
    .mcp.json included.
    """
    rest, seen = split_globals(args, {"-s", "--scope"})
    if rest[:2] not in (["mcp", "add"], ["mcp", "add-json"], ["mcp", "remove"]):
        return False
    scopes = set(seen.values())
    if not scopes:
        return rest[1] != "remove"
    return scopes <= {"user", "local"}


def git_archive_outputs(args):
    """The files a `git archive` invocation writes with -o / --output, or [] for any other git."""
    rest = git_subcommand_args(args)
    if rest[:1] != ["archive"]:
        return []
    outputs, i = [], 1
    while i < len(rest):
        arg = rest[i]
        if arg in ("-o", "--output"):
            outputs.append(rest[i + 1] if i + 1 < len(rest) else "")
            i += 2
            continue
        if arg.startswith("--output="):
            outputs.append(arg.partition("=")[2])
        elif arg.startswith("-o"):
            outputs.append(arg[2:])
        i += 1
    return outputs


def git_merge_file_outputs(args):
    """The file a `git merge-file` invocation overwrites, or [] for any other git and for
    one the gate holds unread."""
    rest = git_subcommand_args(args)
    if rest[:1] != ["merge-file"]:
        return []
    return git_merge_file_writes(rest[1:]) or []


GO_MODULE_FILES = ("go.mod", "go.work")
# The subcommands whose own writes are the module files, vendor/ and a build's binary, and
# nothing a directive or a script decides. `go work sync` rewrites the go.mod of every
# module in the workspace, wherever it sits.
GO_SCRATCH_SUBCOMMANDS = {"mod", "get", "build", "vet", "list", "test"}
GO_PATH_FLAGS = {"-C", "-o", "-modfile"}


def test_run_of(prog, args):
    """The runner and its arguments when the command is a test run, by itself or through
    python -m or uv run, or None."""
    pos = positionals(args)
    if prog == "uv" and uv_runs(args):
        tail = uv_run_tail(args)
        return test_run_of(program_of(tail), tail[1:]) if tail else None
    if PYTHON_RE.fullmatch(prog) and args[:2] == ["-m", "pytest"]:
        return "pytest", args[2:]
    if prog == "go" and positionals(go_without_dir(args))[:1] == ["test"]:
        return prog, args
    if prog == "pytest" or (prog == "cargo" and pos[:1] == ["test"]):
        return prog, args
    return None


# A test rewrites its golden files or snapshots behind a flag named for the update:
# Go's -update, syrupy's --snapshot-update, a crate's own flag after `--`.
UPDATE_FLAG_RE = re.compile(r"--?[A-Za-z0-9_-]*update")


def test_run_writes_beside_tests(here, prog, args):
    """True for a test run whose own flags make it write files beside the tests, outside a
    gate scratch root: an update flag, or Go's -mod=mod rewriting go.mod and go.sum."""
    run = test_run_of(prog, args)
    if run is None:
        return False
    runner, run_args = run
    if not (any(UPDATE_FLAG_RE.match(a) for a in run_args)
            or (runner == "go" and go_may_rewrite_module(run_args))):
        return False
    if runner == "go":
        return not go_writes_into_scratch(here, run_args)
    return here is None or not inside_gate_scratch(os.path.join(here, "."))


def go_writes_into_scratch(here, args):
    """True for a go module or build command whose every write lands in a gate scratch root.

    Go writes go.mod, go.sum and vendor/ in the module root and go.work in the workspace
    root, both found by walking up from the working directory, and a build's binary there
    or at -o. -C moves the working directory, so it is never trusted.
    """
    if here is None or not inside_gate_scratch(os.path.join(here, "go.mod")):
        return False
    pos = positionals(args)
    if not pos or pos[0] not in GO_SCRATCH_SUBCOMMANDS:
        return False
    paths = []
    for i, a in enumerate(args):
        if not a.startswith("-"):
            continue
        name, eq, value = a.partition("=")
        name = "-" + name.lstrip("-")
        if name == "-C":
            return False
        if name in GO_PATH_FLAGS:
            paths.append(value if eq else (args[i + 1] if i + 1 < len(args) else ""))
    if pos[:2] == ["mod", "edit"]:
        paths.extend(pos[2:])
    if not all(p and inside_gate_scratch(path_from(here, p)) for p in paths):
        return False
    d = here
    while True:
        if any(os.path.exists(os.path.join(d, f)) and not inside_gate_scratch(os.path.join(d, f))
               for f in GO_MODULE_FILES):
            return False
        parent = os.path.dirname(d)
        if parent == d:
            return True
        d = parent


# Flags of helm dependency build and update that take no value. A value flag's word reads
# as a positional, so it could pose as the chart path.
HELM_DEPENDENCY_BOOL_FLAGS = {"--skip-refresh", "--verify", "--insecure-skip-tls-verify",
                              "--plain-http", "--debug", "--kube-insecure-skip-tls-verify"}
# A HELM_* variable can move any file helm writes, and the words of a command never show it.
HELM_ENV_RE = re.compile(r"\bHELM_[A-Za-z0-9_]*=")


def helm_dependency_writes_into_scratch(here, args):
    """True for a helm dependency build or update whose every write lands in a gate scratch
    root: the chart's charts/ and Chart.lock, and the repository index and chart caches
    wherever a flag moves them."""
    rest, seen, pos = helm_words(args)
    if pos[:1] != ["dependency"] or pos[1:2] not in (["build"], ["update"], ["up"]) \
            or len(pos) > 3:
        return False
    written = [pos[2] if len(pos) == 3 else "."]
    if "--repository-cache" in seen:
        written.append(seen["--repository-cache"])
    for a in rest:
        name, eq, value = a.partition("=")
        if not a.startswith("-") or name in HELM_DEPENDENCY_BOOL_FLAGS:
            continue
        if not eq:
            return False
        if name == "--content-cache":
            written.append(value)
    return all(inside_gate_scratch(path_from(here, p)) for p in written)


HELM_REPO_STATE_WRITES = {"add", "update", "up", "remove", "rm"}


def helm_repo_writes_outside_repos(here, args):
    """True for a helm repo add, update or remove, which writes only helm's repositories file
    and its caches, when no flag moves one of them outside a gate scratch root."""
    rest, seen, pos = helm_words(args)
    if pos[:1] != ["repo"] or len(pos) < 2 or pos[1] not in HELM_REPO_STATE_WRITES:
        return False
    for a in rest:
        name, eq, value = a.partition("=")
        if name == "--content-cache" and not (eq and inside_gate_scratch(path_from(here, value))):
            return False
    return all(inside_gate_scratch(path_from(here, seen[f]))
               for f in ("--repository-config", "--repository-cache") if f in seen)


# The options of patch a pass is decided for, spelled in full: any other one, an
# abbreviation included, holds the patch, since it may move where patch writes.
PATCH_FLAGS = {"-b", "--backup", "-c", "--context", "-e", "--ed", "-E", "--remove-empty-files",
               "-f", "--force", "-l", "--ignore-whitespace", "-n", "--normal", "-N", "--forward",
               "-R", "--reverse", "-s", "--quiet", "--silent", "-t", "--batch", "-u", "--unified"}
PATCH_VALUE_OPTS = {"-p": "-p", "--strip": "-p", "-i": "-i", "--input": "-i", "-o": "-o",
                    "--output": "-o", "-r": "-r", "--reject-file": "-r", "-z": "-z",
                    "--suffix": "-z", "-F": "-F", "--fuzz": "-F", "-V": "-V",
                    "--version-control": "-V"}
# A line that starts a file's changes in a patch file, past the indentation patch skips.
PATCH_START_RE = re.compile(r"[ \tX]*(?:(\+\+\+|---) |\*\*\* |Index:|diff |Prereq:"
                            r"|\d+(?:,\d+)?[acd](?:\d+(?:,\d+)?)?\s*$)")


def patch_writes(here, args):
    """The files a patch writes, as typed, or [] when the hook cannot name them all: the -o
    file, else the file it is given, and a -r reject file. patch applies every other file's
    changes the patch file holds to the file it names, so the patch file must be readable
    and hold one unified diff of one file."""
    options, files, i = {}, [], 0
    while i < len(args):
        a = args[i]
        name, eq, value = a.partition("=")
        if a.startswith("--") and eq and name in PATCH_VALUE_OPTS:
            options[PATCH_VALUE_OPTS[name]] = value
        elif a in PATCH_VALUE_OPTS and i + 1 < len(args):
            options[PATCH_VALUE_OPTS[a]] = args[i + 1]
            i += 1
        elif not a.startswith("--") and len(a) > 2 and a[:2] in PATCH_VALUE_OPTS:
            options[a[:2]] = a[2:]
        elif a in PATCH_FLAGS:
            pass
        elif a.startswith("-"):
            return []
        else:
            files.append(a)
        i += 1
    patch_file = options.get("-i") or (files[1] if len(files) > 1 else None)
    path = patch_file and path_from(here, patch_file)
    if not path:
        return []
    try:
        with open(path, errors="replace") as f:
            starts = sorted(m.group(1) or "other" for m in map(PATCH_START_RE.match, f) if m)
    except OSError:
        return []
    # One unified diff of one file: patch writes each other file a header names, in any
    # diff format and at any indentation.
    if starts != ["+++", "---"]:
        return []
    out = options.get("-o")
    target = [out] if out else files[:1]
    reject = options.get("-r")
    return target + [reject] if target and reject else target


def rsync_only_target(args):
    """The one path an rsync writes to, or None when its words leave that in doubt.

    GOTCHA: rsync takes an option after its operands, and has more options that take a
    value than the parser lists, so a trailing word can be an option's value and not the
    target. The target is certain only when no option follows the first operand, no option
    reaches past the target, and the target names no host and holds no glob: `localhost:/repo`
    writes a local repo through a remote shell, and a glob can expand to a link into one.
    """
    if "--" in args:
        options, operands = args[:args.index("--")], args[args.index("--") + 1:]
    else:
        value_flags = command_parser.COPY_VALUE_FLAGS["rsync"]
        rest = split_globals(command_parser.split_value_cluster(args, value_flags), value_flags)[0]
        first = next((i for i, a in enumerate(rest) if not a.startswith("-")), len(rest))
        options, operands = args, rest[first:]
        if any(a.startswith("-") for a in operands):
            return None
    for option in options:
        if option.startswith("--"):
            if option.partition("=")[0] in RSYNC_OPTIONS_PAST_TARGET:
                return None
        elif option.startswith("-") and RSYNC_SHORT_OPTIONS_PAST_TARGET & set(option[1:]):
            return None
    if len(operands) < 2 or ":" in operands[-1] or GLOB_CHARS & set(operands[-1]):
        return None
    return operands[-1]


def tar_extracts_into_scratch(here, args):
    """True when tar only extracts, and every -C / --directory lands in a gate scratch root.

    Each one is taken from the directory the one before it left, as tar applies them.
    """
    dirs, extract, i = [], False, 0
    while i < len(args):
        arg = args[i]
        if arg in ("-C", "--directory"):
            if i + 1 == len(args):
                return False
            dirs.append(args[i + 1])
            i += 2
            continue
        if arg.startswith("--"):
            name, _, value = arg.partition("=")
            if name not in TAR_EXTRACT_LONG:
                return False
            if name == "--directory":
                dirs.append(value)
            extract = extract or name in ("--extract", "--get")
        elif arg.startswith("-"):
            if not set(arg[1:]) <= TAR_EXTRACT_SHORT:
                return False
            extract = extract or "x" in arg
        i += 1
    if not extract or not dirs:
        return False
    for d in dirs:
        here = path_from(here, d)
        if not inside_gate_scratch(here):
            return False
    return True


def unzip_extracts_into_scratch(here, args):
    """True when unzip writes only under its -d folder, and that folder is a gate scratch
    root or lies in one. unzip drops a leading `/` and every `../` from the names in the
    archive, and makes the archive's links last, so no name leads out of the folder."""
    if "-d" not in args:
        return False
    at = args.index("-d")
    rest = args[:at] + args[at + 2:]
    if at + 1 == len(args) or any(
            a.startswith("-") and not set(a[1:]) <= UNZIP_SAFE_SHORT for a in rest):
        return False
    folder = args[at + 1]
    return not GLOB_CHARS & set(folder) and inside_gate_scratch(path_from(here, folder))


SED_SAFE_SHORT_FLAGS = set("nrEsuz")
SED_SAFE_LONG_FLAGS = {"--regexp-extended", "--quiet", "--silent", "--separate", "--null-data",
                       "--posix", "--sandbox"}
SED_SAFE_SUBSTITUTE_FLAGS = set("gIipmM0123456789")
# A line number, a /pattern/ or a range of them (`3`, `/x/`, `3,7`, `/x/,$`) only narrows where
# a command runs. GOTCHA: a `/` inside brackets does not end a pattern, so a pattern with a `[`
# is not taken: this would end it early and read the wrong command after it.
SED_ADDRESS = r"(?:\d+|\$|/(?:[^/\\\[\n]|\\[^\n])*/)"
SED_ADDRESS_RE = re.compile(rf"^{SED_ADDRESS}(?:,{SED_ADDRESS})?")


def sed_edits_only_its_file(script):
    """True when script is one or more s or d commands, apart by `;` or a newline, each on
    every line or on the lines an address picks, an s whose flags neither write (w) nor run
    (e) anything: a d only drops lines from the file sed edits."""
    rest = script
    while True:
        rest = SED_ADDRESS_RE.sub("", rest.lstrip(), count=1)
        if rest[:1] == "d":
            tail = rest[1:]
            stop = re.search(r"[;\n]", tail)
            if (tail[:stop.start()] if stop else tail).strip():
                return False
            if not stop or not tail[stop.end():].strip():
                return True
            rest = tail[stop.end():]
            continue
        if len(rest) < 4 or rest[0] != "s" or rest[1] in "\\\n":
            return False
        delim, seen, i = rest[1], 0, 2
        while i < len(rest) and seen < 2:
            if rest[i] == "\\":
                i += 2
                continue
            seen += rest[i] == delim
            i += 1
        if seen < 2:
            return False
        tail = rest[i:]
        stop = re.search(r"[;\n]", tail)
        flags = tail[:stop.start()] if stop else tail
        if not set(flags.rstrip()) <= SED_SAFE_SUBSTITUTE_FLAGS:
            return False
        if not stop or not tail[stop.end():].strip():
            return True
        rest = tail[stop.end():]


def sed_edits_only_scratch(here, args):
    """True when sed edits in place with substitutions and deletes alone, and every file it
    edits lies in a gate scratch root.

    GOTCHA: BSD sed, the one macOS ships, takes the word after a bare -i (or after a flag
    cluster ending in i) as the backup suffix, and GNU sed does not. Only '' or a word
    that starts with a dot is taken as that suffix; any other word there holds the gate,
    since the two seds would read it differently. A suffix with a / in it would put the
    backup in another directory, so it holds the gate too.
    """
    scripts, pos, in_place, i = [], [], False, 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            pos.extend(args[i + 1:])
            break
        if arg in ("-e", "--expression"):
            if i + 1 == len(args):
                return False
            scripts.append(args[i + 1])
            i += 2
            continue
        if arg.startswith("--expression="):
            scripts.append(arg.partition("=")[2])
        elif arg == "--in-place" or arg.startswith("--in-place="):
            in_place = True
            if "/" in arg.partition("=")[2]:
                return False
        elif arg.startswith("--"):
            if arg not in SED_SAFE_LONG_FLAGS:
                return False
        elif arg.startswith("-") and len(arg) > 1:
            flags, has_i, suffix = arg[1:].partition("i")
            if not set(flags) <= SED_SAFE_SHORT_FLAGS or "/" in suffix:
                return False
            if has_i:
                in_place = True
                if not suffix:
                    if i + 1 == len(args):
                        return False
                    suffix = args[i + 1]
                    if not (suffix == "" or suffix.startswith(".")) or "/" in suffix:
                        return False
                    i += 2
                    continue
        else:
            pos.append(arg)
        i += 1
    if not scripts and pos:
        scripts.append(pos.pop(0))
    return (in_place and bool(scripts) and bool(pos)
            and all(sed_edits_only_its_file(s) for s in scripts)
            and all(inside_gate_scratch(path_from(here, p)) for p in pos))


def goflags_of(words):
    """The flags every GOFLAGS assignment among words gives go."""
    return [flag for w in words if w.startswith("GOFLAGS=")
            for flag in w.split("=", 1)[1].split()]


def words_that_set(words):
    """The words of a segment that sets a variable for the commands after it: an assignment
    with no program, an export or a declare, or go's own `go env -w`."""
    prefix, program = split_prefix(words)
    if not program:
        return prefix
    sets = (program_of(program) in ("export", "declare", "typeset")
            or (program_of(program) == "go" and positionals(program[1:])[:1] == ["env"]))
    return program if sets else []


def goflags_set_in(command):
    """The flags of every GOFLAGS a statement of the command sets, wherever it stands."""
    flags = []
    for line in command_lines(command):
        try:
            segments = parse_line(line)[0]
        except ValueError:
            continue
        for words in segments:
            flags += goflags_of(words_that_set(words))
    return flags


def gate_blockers(command, cwd, run_time_dir=None, goflags=()):
    """The words of each program the gate holds, a `tee` of each redirect target outside
    scratch, or [None] for a line it cannot parse; empty when nothing changes a repo by a
    route the text shows.

    A read, a change only to state outside every repo, opaque code, a write that lands in a
    gate scratch root, git run in one or outside the repo roots with nothing that could
    point it elsewhere, an `rm` or a mode change of literal files outside every repo, and any
    other write whose working directory and every named path lie outside the repo roots all
    pass, except a redirect, a mkdir,
    touch, cp, mv or tee, a patch, and a go other than `go env`, each held to scratch
    wherever it writes but for a redirect to a sink such as /dev/null or a plain cp onto
    /dev/null; every write left is held to scratch, and a program the shell names at run
    time is held wherever it runs. The working directory follows
    every `cd`, and is unknown after one that may not stick; a relative redirect target
    counts from it as it stands where the redirect opens.
    run_time_dir, when given, stands for the directory a `cd` moves to when only the shell
    knows it.
    The body of a `sh -c` is judged as commands of its own, run where the shell starts: what
    is held in it holds the command, and a body with nothing held clears the shell only when
    nothing outside it can change what it does. goflags are the flags of a GOFLAGS set
    outside the command, which go reads as its own; one an earlier segment sets joins them.
    """
    # base is the shell's working directory; here is where the segment's command runs,
    # which uv's --directory can move.
    blockers, base = [], cwd
    if LOOP_BODY_RE.search(command):
        goflags = [*goflags, *goflags_set_in(command)]
    for line in command_lines(command):
        try:
            segments, targets, apart, target_at = parse_line(line)
        except ValueError:
            return [None]
        sticks = cd_sticks(segments, apart)
        if not NO_HOME_EXPANSION_RE.search(command):
            segments = [[expand_home(w) for w in segment] for segment in segments]
            targets = [expand_home(t) for t in targets]
        targets_of = {}
        for t, at in zip(targets, target_at):
            targets_of.setdefault(at, []).append(t)
        for index, (words, moves) in enumerate(zip(segments, sticks)):
            # The shell opens a segment's redirects before it runs, so a `cd` in the
            # segment itself moves nothing for them.
            blockers.extend(["tee", t] for t in targets_of.pop(index, ())
                            if t not in HARMLESS_TARGETS
                            and not inside_gate_scratch(path_from(base, t)))
            goflags = [*goflags, *goflags_of(words_that_set(words))]
            # git opens a trace file as the shell opens a redirect's.
            blockers.extend(["tee", t] for t in git_trace_files(words)
                            if not inside_gate_scratch(path_from(base, t)))
            stripped = strip_prefix(words)
            wrappers = set(split_prefix(words)[0])
            here, words = uv_run_command(env_chdir(base, words), stripped)
            child = words != stripped or bool(CHILD_WRAPPERS & wrappers)
            if not words or program_of(words) in LOOP_HEADERS:
                continue
            prog, args = program_of(words), words[1:]
            if prog in CHDIR_PROGRAMS:
                if not child:
                    base = (cd_target(base, prog, args) or run_time_dir) if moves else None
                continue
            if prog == "go" and goflags:
                words = [*words, *goflags]
                args = words[1:]
            body = shell_body(args) if prog in SHELLS else None
            if body is not None:
                held = gate_blockers(body, here, run_time_dir, [*goflags, *goflags_of(wrappers)])
                if held:
                    blockers.extend(held)
                    continue
            level = classify_program(prog, args)
            if level == READ:
                continue
            # What changes only a cluster, a remote, a registry or processes is the hooks'
            # that guard that state, never the gate's.
            if changes_only_outside_repos(prog, args):
                continue
            # A cloud client the workplace extension names changes what its service holds
            # whatever its verb; the one local file it writes, a kubeconfig, is the
            # extension's OUTSIDE_ASKS row, and a redirect was held above.
            if prog in getattr(command_parser.extension, "REMOTE_ONLY_CLIS", ()):
                continue
            # The words after the body are its $0, $1 and on, and it may run them. The clone
            # check reads no body, so a clone it would ask about clears nothing.
            if body is not None and not (
                    args[args.index(body) + 1:] or ASSIGNMENT_RE.search(command)
                    or NO_HOME_EXPANSION_RE.search(command) or GIT_PLACE_RE.search(command)
                    or clone_decisions(body, here)):
                continue
            if test_run_writes_beside_tests(here, prog, args):
                blockers.append(words)
                continue
            if level == RUNS_CODE or runs_opaque_code(words):
                continue
            if prog in ("gh", "glab") and gh_writes_remote_only(args):
                continue
            # xargs adds its input's words to the command it runs, so the files a write
            # through it reaches are not in the text.
            if prog == "xargs":
                blockers.append(words)
                continue
            if prog == "git":
                target = (git_target_dir(here, args)
                          if git_stays_in_its_directory(command, here, args) else None)
                # The directory itself may be a scratch root, so it counts as inside one.
                if target is not None and (os.path.realpath(target) + "/").startswith(
                        GATE_SCRATCH_ROOTS):
                    continue
                # A clone outside the roots is the clone check's to ask about.
                if target is not None and not inside_roots(target):
                    continue
                # Only an absolute output path - archive's -o, merge-file's <current> - is
                # trusted: git resolves a relative one against a directory that -C and its own
                # setup decide, not the text.
                outputs = git_archive_outputs(args) or git_merge_file_outputs(args)
                if outputs and all(inside_gate_scratch(o) for o in outputs):
                    continue
                blockers.append(words)
                continue
            if prog in SCRATCH_WRITERS | MODE_WRITERS:
                paths = rm_paths(args) if prog == "rm" else positionals(args)
                # A cp only reads its sources, so a source inside a repo changes nothing there.
                if prog == "cp":
                    if copies_to_dev_null(args):
                        continue
                    paths = cp_paths(args)
                if prog in MODE_WRITERS:
                    paths = mode_paths(args)
                # An rm takes one name away and leaves the file under its other name as it was.
                in_scratch = under_gate_scratch if prog == "rm" else inside_gate_scratch
                links = prog == "cp" and links_file_from_outside_scratch(here, prog, args, paths)
                if paths and not links and all(in_scratch(path_from(here, p)) for p in paths):
                    continue
                # An rm or a mode change leaves no file behind to hold to scratch, so
                # outside every repo it is not the gate's - but a mode change reaches a file
                # under every name it has.
                if prog in MODE_WRITERS | {"rm"} and paths and all(
                        outside_repos(path_from(here, p)) for p in paths) and not (
                        prog in MODE_WRITERS
                        and any(has_second_name(path_from(here, p)) for p in paths)):
                    continue
            # An ln only reads its targets, so a target inside a repo changes nothing there -
            # unless the link is a hard one, which is the target itself under a second name.
            if prog == "ln":
                paths = ln_paths(args)
                if paths and all(inside_gate_scratch(path_from(here, p)) for p in paths) \
                        and not links_file_from_outside_scratch(here, prog, args, paths):
                    continue
            # An rsync only reads its sources, so a source inside a repo changes nothing there.
            if prog == "rsync" and not RSYNC_ENV_RE.search(command):
                target = rsync_only_target(args)
                if target and inside_gate_scratch(path_from(here, target)):
                    continue
            if prog == "tar" and tar_extracts_into_scratch(here, args):
                continue
            if prog == "unzip" and not UNZIP_ENV_RE.search(command) \
                    and unzip_extracts_into_scratch(here, args):
                continue
            if prog in ("sed", "gsed") and sed_edits_only_scratch(here, args):
                continue
            script = python_script(args) if PYTHON_RE.fullmatch(prog) else None
            output_of = SCRIPT_OUTPUTS.get(os.path.basename(script)) if script else None
            if output_of:
                # A script with a known output writes no other file in a repo.
                out = output_of(args[args.index(script) + 1:])
                if out is None or inside_gate_scratch(path_from(here, out)):
                    continue
            if prog == "go" and go_writes_into_scratch(here, args):
                continue
            if prog == "patch":
                files = patch_writes(here, args)
                if files and all(inside_gate_scratch(path_from(here, f)) for f in files):
                    continue
            if prog == "helm" and not HELM_ENV_RE.search(command) \
                    and (helm_dependency_writes_into_scratch(here, args)
                         or helm_repo_writes_outside_repos(here, args)):
                continue
            if prog == "defaults" and defaults_writes_a_named_domain(args):
                continue
            # go env -w and -u write Go's own user config file, which sits in no repo.
            if prog == "go" and positionals(args)[:1] == ["env"]:
                continue
            # A signal reaches a process, never a file, and ssh-add changes only the agent's keys.
            if prog in ("kill", "pkill", "killall", "ssh-add"):
                continue
            # Both write only under their own prefix, whose clones are the tool's state; brew
            # bundle is the exception, writing a Brewfile into the working directory.
            if prog == "brew" and positionals(args)[:1] != ["bundle"]:
                continue
            # krew writes only under its own root, which KREW_ROOT can move.
            if prog in ("kubectl", "k") and "KREW_ROOT=" not in command and positionals(
                    split_globals(args, KUBECTL_GLOBAL_VALUE_FLAGS)[0])[:1] == ["krew"]:
                continue
            if prog == "claude" and claude_plugin_user_scope(args):
                continue
            # CLAUDE_CONFIG_DIR moves the file this writes, into a repo if it names one.
            if prog == "claude" and "CLAUDE_CONFIG_DIR=" not in command \
                    and claude_mcp_writes_user_config(args):
                continue
            # An HTTP client saves only the files its flags name, so a word the shell builds
            # elsewhere in it - a credential, a URL - points at no file.
            saved = command_parser.local_file_targets(prog, args)
            if saved and all(saved_outside_repos(here, t) for t in saved):
                continue
            # A program the shell names at run time may be any, and change any repo.
            if SHELL_EXPANSION_CHARS & set(prog):
                blockers.append(words)
                continue
            # go generate and go work sync write where directives and the workspace say, so
            # go keeps the rules above.
            if prog not in SCRATCH_WRITERS | MODE_WRITERS | {"go", "patch"} \
                    and writes_outside_roots(here, args):
                continue
            blockers.append(words)
        # A redirect with no command of its own opens where the line ends.
        blockers.extend(["tee", t] for ts in targets_of.values() for t in ts
                        if t not in HARMLESS_TARGETS
                        and not inside_gate_scratch(path_from(base, t)))
    return blockers


def held_for_shell_paths(blockers):
    """True when every program the gate holds would pass with each word the shell builds at
    run time standing for a path in a gate scratch root, so only those words stop it."""
    if any(words is None for words in blockers):
        return False
    stand_in = GATE_SCRATCH_ROOTS[0] + "x"
    rewritten = [[stand_in if SHELL_EXPANSION_CHARS & set(w) else w for w in words]
                 for words in blockers]
    return rewritten != blockers and not gate_blockers(
        "\n".join(shlex.join(words) for words in rewritten), None)


def held_for_shell_dir(command, cwd):
    """True when the command would pass with every `cd` the shell resolves at run time
    landing in a gate scratch root, and with every write path the shell builds standing for
    one, so only words the shell builds stop it."""
    rest = gate_blockers(command, cwd, GATE_SCRATCH_ROOTS[0] + "x")
    return not rest or held_for_shell_paths(rest)


def only_unknown_writes(blockers):
    """True when every program the gate holds is a write only because the classifier has
    never met it; a known write, an unparsed line or an untrusted redirect is not."""
    with unknown_programs_as(READ):
        return all(words is not None and classify_words(words) == READ for words in blockers)


SHELL_PATH_REASON = ("a write path, or the directory a cd before it moves to, is built by the "
                     "shell at run time, so the gate cannot tell whether it lands in a repo: "
                     "write it out literally")
NAMED_REF_FETCH_REASON = ("a fetch into a named ref leaves the ref in the repo: drop the "
                          "`:<dst>` and pin the commit with `git rev-parse FETCH_HEAD`")
BUILT_PROGRAM_REASON = ("the shell names the program at run time, so the gate cannot tell what "
                        "it runs: write its name out")
UNKNOWN_PROGRAM_REASON = "unclassified - fix the handler in the command parser"


def named_ref_fetch(words):
    """True for a git fetch with a destination, every one a full ref outside refs/heads and
    refs/tags: it parks a commit under a ref of its own and moves no branch or tag."""
    words = strip_prefix(words)
    if not words or program_of(words) != "git":
        return False
    rest = git_subcommand_args(words[1:])
    if not rest or rest[0] != "fetch":
        return False
    dests = [p.split(":", 1)[1] for p in positionals(rest[1:])[1:] if ":" in p]
    return bool(dests) and all(d.startswith("refs/")
                               and not d.startswith(("refs/heads/", "refs/tags/"))
                               for d in dests)


# ----- the hook -----------------------------------------------------------------------------

def decide_bash(command, gate_open, cwd):
    command = with_assigned_path(command)
    out = clone_decisions(command, cwd)
    # The rating of a go command does not know of a GOFLAGS set outside its own words.
    if gate_open or (classify_command(command) == READ and "GOFLAGS" not in command):
        return out
    blockers = gate_blockers(command, cwd)
    if not blockers:
        return out
    if all(words and SHELL_EXPANSION_CHARS & set(program_of(words)) for words in blockers):
        out.append((ASK, BUILT_PROGRAM_REASON))
    elif only_unknown_writes(blockers):
        out.append((ASK, UNKNOWN_PROGRAM_REASON))
    elif held_for_shell_paths(blockers) or held_for_shell_dir(command, cwd):
        out.append((DENY, SHELL_PATH_REASON))
    elif all(words is not None and named_ref_fetch(words) for words in blockers):
        out.append((DENY, NAMED_REF_FETCH_REASON))
    else:
        out.append((DENY, BASH_REFUSAL))
    return out


def decide_call(tool_name, tool_input, gate_open, cwd):
    """The strictest row for one call, as (decision, reason), or None."""
    if tool_name == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            raise ValueError("Bash call without a command string")
        return strictest(decide_bash(command, gate_open, cwd))
    if tool_name in PATH_FIELD:
        path = tool_input.get(PATH_FIELD[tool_name])
        held = inside_repo(path) or has_second_name(path)
        return (DENY, REFUSAL) if not gate_open and held else None
    if tool_name == "EnterWorktree":
        return None if gate_open else (DENY, REFUSAL)
    return None


def gate_is_open(session_id):
    lines = read_lines(STATE_FOLDER, session_id)
    return bool(lines) and lines[0] in OPEN_STATES


def decide(payload, config, gate_open=None):
    """The gate's decision on one PreToolUse payload, with the config start() read, in the
    gate state the payload's session has unless gate_open gives one."""
    tool_name = payload.get("tool_name")
    if tool_name not in GUARDED_TOOLS:
        return None
    if CONFIG_ERROR is not None:
        return (DENY, f"{HOOK} failed closed: {CONFIG_ERROR}")
    if not config.switched_on(HOOK):
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input missing")
    if gate_open is None:
        gate_open = gate_is_open(payload.get("session_id"))
    return decide_call(tool_name, tool_input, gate_open, payload.get("cwd") or os.getcwd())


def hook_output(payload, config):
    """The PreToolUse output for a payload: anything decide raises denies the call."""
    try:
        decision = decide(payload, config)
    except Exception as exc:
        decision = (DENY, f"{HOOK} failed closed: {type(exc).__name__}: {exc}")
    return answer(payload, decision)


def shown(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path.startswith(home + "/") else path


def session_start_output(config, config_file=CONFIG):
    """At session start, the warning a missing config earns: the user sees that every repo
    is guarded, and the model asks for the roots before the first repo change."""
    if config is None or not config.missing:
        return None
    skill, where = skill_name(__file__), shown(config_file)
    return {
        "systemMessage": (f"⚠️ {skill}: no config at {where} - every git repo on this machine "
                          "is guarded, and only the harness's own folders count as scratch."),
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                f"The {skill} hook found no config at {where}, so it guards every git work "
                "tree on this machine and counts only the harness's own folders as scratch. "
                "Before the first change to a repo, ask the user which folders hold the repos "
                "the gate should guard (`repo_roots`) and which count as scratch "
                f"(`scratch_roots`). Writing {where} needs the user's words for that write, "
                "and its permission prompt."),
        },
    }


def main():
    payload = json.load(sys.stdin)
    config = start()
    if payload.get("hook_event_name") == "SessionStart":
        result = session_start_output(config)
    else:
        result = hook_output(payload, config)
    if result is not None:
        json.dump(result, sys.stdout)


def decide_command(command, gate_open):
    config = start()
    if config is not None and not config.switched_on(HOOK):
        return "off"
    return decide({"tool_name": "Bash", "tool_input": {"command": command},
                   "cwd": os.getcwd()}, config, gate_open)


# ----- selftest -----------------------------------------------------------------------------

# A workplace extension the selftest loads, standing in for one a config names: a CLI whose
# verbs are generic, one of whose subcommands adds a kube context; a publishing script; and
# a script whose one output file the gate can read.
FIXTURE_EXTENSION = '''
from command_parser import DANGER, READ, WRITE, positionals, split_globals

GENERIC_VERB_CLIS = {"deployctl"}
REMOTE_ONLY_CLIS = {"deployctl"}
PUBLISHING_SCRIPTS = {"publish_images.py"}
VALUE_FLAGS = {"--project-name", "--project-id", "--kubeconfig-path", "--auth-type", "-f",
               "--format"}


def adds_context(args):
    pos = positionals(split_globals(args, VALUE_FLAGS)[0])
    if pos[:3] != ["kubernetes", "clusters", "get-credentials"]:
        return None
    return "adds a kubeconfig context"


OUTSIDE_ASKS = {"deployctl": adds_context}


def report_out(args):
    if positionals(args)[:1] not in (["fetch"], ["shot"]):
        return None
    out = next((a.split("=", 1)[1] for a in args if a.startswith("--out=")), None)
    if out is None and "--out" in args[:-1]:
        out = args[args.index("--out") + 1]
    return out


def classify_report(args):
    sub = (positionals(args) or [""])[0]
    if sub == "diff":
        return READ
    if sub == "fetch":
        return READ if report_out(args) is None else WRITE
    if sub == "publish":
        return DANGER
    return WRITE


SCRIPT_HANDLERS = {"report.py": classify_report}
SCRIPT_OUTPUTS = {"report.py": report_out}
'''


def selftest():
    import tempfile

    # The fixtures sit outside the harness's temporary folder, which is scratch whatever the
    # config says, and inside a folder only the selftest's own config counts as scratch.
    cache = os.path.expanduser("~/.cache")
    os.makedirs(cache, exist_ok=True)
    saved = os.environ.get("CLAUDE_CONFIG_DIR")
    try:
        with tempfile.TemporaryDirectory(dir=cache) as fixtures:
            return run_selftest(fixtures)
    finally:
        if saved is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = saved


def run_selftest(fixtures):
    global GATE_SCRATCH_ROOTS, REPO_ROOTS
    home = os.path.expanduser("~")
    failures = total = 0

    def check(label, got, expected):
        nonlocal failures, total
        ok = got == expected
        failures += not ok
        total += 1
        print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))

    def write(rel, text):
        path = os.path.join(fixtures, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def kind(decision):
        return decision[0] if decision else None

    ext = write("ext.py", FIXTURE_EXTENSION)
    configs = {
        "valid": write("valid.json", json.dumps({
            "repo_roots": ["~/repos", "~/.claude"], "scratch_roots": ["~/.cache"],
            "workplace_extension": ext})),
        "missing": os.path.join(fixtures, "missing.json"),
        "unparsed": write("unparsed.json", "{"),
        "wrong type": write("wrong.json", json.dumps({"repo_roots": "~/repos"})),
        "broken extension": write("broken.json", json.dumps(
            {"workplace_extension": write("broken_ext.py", "HANDLERS = {")})),
        "off": write("off.json", json.dumps({"hooks": {HOOK: False}})),
    }
    config = start(configs["valid"])
    check("the valid config loads", CONFIG_ERROR, None)
    # A directory under a repo root, standing in for a repo the gate guards.
    rx = os.path.join(REPO_ROOTS[0], "x")
    # A directory under a repo root that is neither a repo nor a scratch root, where a
    # command with no directory of its own is judged.
    no_repo = os.path.join(REPO_ROOTS[0], "no-repo")
    scratch = GATE_SCRATCH_ROOTS[0]
    cases = [
        # (gate_open, tool_name, tool_input, expected decision)
        # What changes only a cluster, a remote, a registry or processes passes the gate in
        # every state: the hooks that guard that state judge it.
        (False, "Bash", "kubectl get pods --context X -n Y", None),
        (False, "Bash", "kubectl get pods --context=X --namespace=Y", None),
        (False, "Bash", "kubectl get pods -nY --context X", None),
        (False, "Bash", "kubectl --context X -n Y get pods", None),
        (True, "Bash", "kubectl --context X -n Y delete pod p", None),
        (False, "Bash", "kubectl --context X -n Y delete pod p", None),
        # A verb built at run time still reaches only the cluster.
        (True, "Bash", "kubectl $(echo delete) pod p --context X -n Y", None),
        (True, "Bash", 'kubectl "$(echo delete)" pod p --context X -n Y', None),
        (True, "Bash", "V=delete; kubectl $V pod p --context X -n Y", None),
        (True, "Bash", "helm $(echo uninstall) r --kube-context X -n Y", None),
        (True, "Bash", "kubectl get pods -l app=$(echo x) --context X -n Y", None),
        # A substitution closed right before an operator hides nothing after it.
        (True, "Bash", "echo $(ls); kubectl delete pod p --context X -n Y", None),
        (True, "Bash", "echo $(ls)&&helm uninstall r --kube-context X -n Y", None),
        (True, "Bash", "echo `ls`|kubectl delete pod p --context X -n Y", None),
        (True, "Bash", "helm --kube-context X -n Y uninstall r", None),
        (False, "Bash", "helm --kube-context X -n Y uninstall r", None),
        (True, "Bash", "helm del r --kube-context X -n Y", None),
        (True, "Bash", "helm rollback r 1 --kube-context X -n Y", None),
        (False, "Bash", "helm rollback r 1 --kube-context X -n Y", None),
        (True, "Bash", "helm rollback r 1 --kube-context X -n Y --force-conflicts", None),
        (False, "Bash", "helm list --kube-context X -n Y", None),
        (False, "Bash", "kubectl get nodes --context X -L example.com/owner", None),
        (False, "Bash", "kubectl get --raw /api/v1/nodes/n/proxy/stats/summary --context X", None),
        (False, "Bash", "kubectl get pods -A --context X", None),
        (True, "Bash", "kubectl config get-contexts", None),
        (True, "Bash", "kubectl config current-context", None),
        (True, "Bash", "kubectl kustomize ./overlay", None),
        # krew installs kubectl plugins under its own root and never reaches a cluster.
        (True, "Bash", "kubectl krew install ctx", None),
        (False, "Bash", "kubectl krew list", None),
        (False, "Bash", "kubectl krew install ctx", None),
        (False, "Bash", "kubectl krew upgrade", None),
        (False, "Bash", f"KREW_ROOT={rx}/k kubectl krew install ctx", DENY),
        (True, "Bash", "kubectl completion zsh", None),
        (True, "Bash", "kubectl version --client", None),
        (True, "Bash", "helm template r ./chart -f values.yaml", None),
        (True, "Bash", "helm lint ./chart", None),
        (True, "Bash", "helm show values ./chart", None),
        (True, "Bash", "helm search repo x", None),
        (True, "Bash", "helm pull oci://x/y --version 1", None),
        (True, "Bash", "helm package ./chart", None),
        (True, "Bash", "helm push x.tgz oci://registry/charts", None),
        (True, "Bash", "helm registry login registry", None),
        (True, "Bash", "helm create chart", None),
        (True, "Bash", "helm env", None),
        (True, "Bash", "helm verify x.tgz", None),
        (True, "Bash", "helm repo list", None),
        (False, "Bash", "helm repo list", None),
        (False, "Bash", f"helm repo index {rx}/charts", DENY),
        # helm's aliases of a subcommand are the subcommand.
        (False, "Bash", "helm dep list ./chart", None),
        (False, "Bash", "helm dependencies list ./chart", None),
        (False, "Bash", f"helm dep build {scratch}c", None),
        (False, "Bash", "helm dep build ./chart", DENY),
        # helm repo add, update and remove write only helm's repositories file and caches.
        (False, "Bash", "helm repo add x https://charts.example.com", None),
        (False, "Bash", "helm repo up", None),
        (False, "Bash", "helm repo rm x", None),
        (False, "Bash", f"helm repo add x u --repository-config {scratch}r.yaml", None),
        (False, "Bash", f"helm repo add x u --repository-config={rx}/r.yaml", DENY),
        (False, "Bash", f"helm repo update --repository-cache {rx}/c", DENY),
        (False, "Bash", f"helm repo update --content-cache={scratch}c", None),
        (False, "Bash", f"helm repo update --content-cache {scratch}c", DENY),
        (False, "Bash", f"helm repo update --content-cache={rx}/c", DENY),
        (False, "Bash", f"HELM_REPOSITORY_CONFIG={rx}/r.yaml helm repo add x u", DENY),
        # A plugin's hooks are code the hook cannot read; plugin package writes where it runs.
        (False, "Bash", "helm plugin install https://github.com/x/y", None),
        (False, "Bash", "helm plugin rm x", None),
        (False, "Bash", f"helm plugin package {rx}/p", DENY),
        (True, "Bash", "helm dependency update ./chart", None),
        (True, "Bash", "helm plugin list", None),
        (True, "Bash", "helm version", None),
        (False, "Bash", "kubectl get pods -o name --context X -n Y | xargs kubectl delete", DENY),
        (False, "Bash", "kubectl exec p --context X -n Y -- curl localhost:8000/health", None),
        (False, "Bash", "kubectl exec p --context X -n Y -- rm -rf /data", None),
        (False, "Bash", "kubectl exec -it p --context X -n Y -- sh", None),
        (False, "Bash", "kubectl cp p:/x /tmp/y --context X -n Y", DENY),
        (True, "Bash", "kubectl cp p:/x /tmp/y --context X -n Y", None),
        (True, "Bash", "kubectl cp ./f p:/x --context X -n Y", None),
        (True, "Bash", "kubectl cp -c ctr ./f ns/p:/x --context X -n Y", None),
        (True, "Bash", "kubectl cp ns/p:/x ./f -c ctr --context X -n Y", None),
        (True, "Bash", "kubectl exec p --context X -n Y -- rm -rf /data", None),
        (True, "Bash", "kubectl exec -it p --context X -n Y -- sh", None),
        (True, "Bash", "kubectl exec p --context X -n Y -- curl localhost:8000/health", None),
        (True, "Bash", "kubectl attach p -it --context X -n Y", None),
        (False, "Bash", "kubectl attach p -it --context X -n Y", None),
        (False, "Bash", f"git log -1 --output={home}/.claude/lfg-state/abc", DENY),
        (False, "Bash", "git log -1", None),
        (False, "Bash", "git merge-tree --write-tree a b", None),
        (False, "Bash", "git merge a", DENY),
        (False, "Bash", "git apply --check x.diff", None),
        (False, "Bash", "git apply x.diff", DENY),
        (False, "Bash", "git apply --check --apply x.diff", DENY),
        (False, "Bash", "git stash", DENY),
        (False, "Bash", "git restore .", DENY),
        (False, "Bash", "git checkout -- .", DENY),
        (False, "Bash", "git worktree add ../y b", DENY),
        (True, "Bash", "git worktree add ../y b", None),
        (True, "Bash", "git -C /x worktree add -b n ../y", None),
        (True, "Bash", "git worktree list", None),
        (True, "Bash", "git worktree remove ../y", None),
        (False, "Bash", "git -C /x worktree add ../y", None),
        (False, "Bash", "make test", None),
        (False, "Bash", "make test 2>&1", None),
        (False, "Bash", "deployctl kubernetes clusters get-credentials --help 2>/dev/null | head", None),
        (False, "Bash", "ls; 2>&1 ls", None),
        (False, "Bash", "(ls)2>&1", None),
        (False, "Bash", "head -n 5 2>&1 > out.txt", DENY),
        (False, "Bash", "make build", DENY),
        (False, "Bash", "git fetch", None),
        (False, "Bash", "git fetch --force", DENY),
        (False, "Bash", "git fetch origin main:main", DENY),
        (False, "Bash", "git fetch origin main", None),
        (False, "Bash", "git lfs ls-files", None),
        (False, "Bash", "git lfs env", None),
        (False, "Bash", "git lfs pointer --file=x.tgz", None),
        (False, "Bash", "git lfs logs last", None),
        (False, "Bash", "git lfs logs clear", DENY),
        (False, "Bash", "git lfs track '*.tgz'", DENY),
        (False, "Bash", "git-lfs ls-files", None),
        (False, "Bash", "git-lfs install", DENY),
        (False, "Bash", "uv sync", DENY),
        (False, "Bash", f"touch {scratch}x", None),
        (True, "Bash", f"touch {scratch}x", None),
        (False, "Bash", f"rm {scratch}x", None),
        (False, "Bash", f"echo hi > {scratch}x", None),
        (True, "Bash", "echo hi > /tmp/claude/x 2>/dev/null", None),
        (True, "Bash", f"git show HEAD | tee {scratch}x", None),
        (True, "Bash", f"mkdir -p {scratch}d", None),
        (True, "Bash", f"cp {home}/x {scratch}x", None),
        (True, "Bash", f"cp {scratch}x {home}/.cache/x", None),
        (False, "Bash", f"D={home}/.cache/d && mkdir -p $D && git archive HEAD | tar -x -C $D",
         None),
        (False, "Bash", f"D={home}/.cache/d\nmkdir -p ${{D}}/m", None),
        (True, "Bash", f"diff -q {scratch}x {home}/.cache/x", None),
        (False, "Bash", f"touch {home}/.cache/x", None),
        (False, "Bash", "mkdir -p ~/.cache/claude-handoff/d", None),
        (False, "Bash", "git -C /x archive HEAD | tar -x -C ~/.cache/claude-handoff/d", None),
        (False, "Bash", "echo hi > ~/.cache/x", None),
        (False, "Bash", "mkdir -p '~/.cache/d'", DENY),
        (False, "Bash", 'mkdir -p "~"/.cache/d', DENY),
        (False, "Bash", "mkdir -p \\~/.cache/d", DENY),
        (False, "Bash", "mkdir -p ''~/.cache/d", DENY),
        (False, "Bash", "echo '~' && mkdir -p ~/.cache/d", DENY),
        (False, "Bash", "echo '~'\nmkdir -p ~/.cache/d", DENY),
        (False, "Bash", "export HOME=/x; mkdir -p ~/.cache/d", DENY),
        (False, "Bash", "HOME=/x\nmkdir -p ~/.cache/d", DENY),
        (False, "Bash", "read HOME; mkdir -p ~/.cache/d", DENY),
        (False, "Bash", "echo ${HOME:=/x}; mkdir -p ~/.cache/d", DENY),
        # Reading $HOME moves no `~`.
        (False, "Bash", "echo $HOME ${HOME}; mkdir -p ~/.cache/d", None),
        (False, "Bash", "echo $HOME; mkdir -p ~/repos/d", DENY),
        (False, "Bash", "mkdir -p ~/repos/d", DENY),
        (False, "Bash", "mkdir -p ~other/.cache/d", DENY),
        (False, "Bash", "tar -x -C ~/repo", DENY),
        (False, "Bash", f"touch {home}/.claude/plans/x.md", None),
        (False, "Bash", f"touch {home}/.claude/projects/p/memory/x.md", None),
        (False, "Bash", "git -C /x archive origin/b", None),
        (False, "Bash", f"git archive HEAD -o {home}/x.tar", DENY),
        (False, "Bash", f"git archive HEAD -o{home}/x.tar", DENY),
        (False, "Bash", f"git archive HEAD --output={home}/x.tar", DENY),
        (False, "Bash", f"git -C /x archive origin/b | tar -x -C {scratch}d", None),
        (False, "Bash", f"git -C /x archive -o {scratch}d/x.tar HEAD", None),
        (False, "Bash", f"git -C /x archive HEAD -o{scratch}d/x.tar", None),
        (False, "Bash", f"git -C /x archive HEAD --output={scratch}d/x.tar", None),
        (False, "Bash", f"git archive -o --work-tree=x {scratch}y.tar HEAD", DENY),
        (False, "Bash", f"git --git-dir={rx}/.git archive -o {scratch}y.tar HEAD", None),
        (False, "Bash", f"git merge-file {scratch}s.md {scratch}b.md {scratch}n.md", None),
        (False, "Bash", f"git merge-file -L a -L b -L c {scratch}s.md {home}/b.md {home}/n.md",
         None),
        (False, "Bash", f"git merge-file -p {home}/s.md {home}/b.md {home}/n.md", None),
        (False, "Bash", f"git merge-file --stdout {home}/s.md {home}/b.md {home}/n.md", None),
        (False, "Bash", f"git merge-file {home}/s.md {scratch}b.md {scratch}n.md", DENY),
        (False, "Bash", "git merge-file s.md b.md n.md", DENY),
        (False, "Bash", f"git merge-file -L {scratch}s.md {home}/s.md {home}/b.md {home}/n.md",
         DENY),
        (False, "Bash", f"git merge-file --object-id -p {scratch}s {scratch}b {scratch}n", DENY),
        (False, "Bash", f"git merge-file -L -p -L b -L c {rx}/s.md {rx}/b.md {rx}/n.md", DENY),
        (False, "Bash", f"git merge-file -p --no-stdout {rx}/s.md {rx}/b.md {rx}/n.md", DENY),
        (False, "Bash", f"git merge-file -p --no-std {rx}/s.md {rx}/b.md {rx}/n.md", DENY),
        (False, "Bash", f"git -C {rx} merge-file -- -p {scratch}b.md {scratch}n.md", DENY),
        (False, "Bash", f"git merge-file -qL {scratch}s.md {rx}/s.md {rx}/b.md {rx}/n.md", DENY),
        (False, "Bash", f"git merge-file -p -L --work-tree=x --no-stdout {rx}/s.md {rx}/b.md "
                        f"{rx}/n.md", DENY),
        (False, "Bash", f"git merge-file --marker-size 9 --diff-algorithm histogram "
                        f"{scratch}s.md {rx}/b.md {rx}/n.md", None),
        (False, "Bash", f"git -C {rx} archive -o x.tar HEAD", DENY),
        (False, "Bash", f"git -C {rx} symbolic-ref --short refs/remotes/origin/HEAD", None),
        (False, "Bash", f"git -C {rx} symbolic-ref -q HEAD", None),
        (False, "Bash", f"git -C {rx} symbolic-ref HEAD refs/heads/x", DENY),
        (False, "Bash", f"git -C {rx} symbolic-ref -d refs/remotes/origin/HEAD", DENY),
        (False, "Bash", f"git -C {rx} symbolic-ref -m why HEAD refs/heads/x", DENY),
        (False, "Bash", f"git -C {rx} symbolic-ref -qd refs/remotes/origin/HEAD", DENY),
        (False, "Bash", f"git -C {rx} symbolic-ref --del refs/remotes/origin/HEAD", DENY),
        (False, "Bash", f"git -C {rx} archive -o {scratch}x.tar -o {home}/x.tar HEAD", DENY),
        (False, "Bash", f"tar -xzf a.tgz --directory={scratch}d", None),
        (False, "Bash", f"tar -x --strip-components=1 -C {scratch}d -f a.tar", None),
        (False, "Bash", f"tar -x -C {home}/repo", DENY),
        (False, "Bash", "tar -x", DENY),
        (False, "Bash", f"unzip -qo {home}/a.zip -d {scratch}d", None),
        (False, "Bash", f"unzip a.zip 'docs/*' -d {scratch}d", None),
        (False, "Bash", "unzip -qo a.zip", DENY),
        (False, "Bash", f"unzip -qo a.zip -d {home}/repo", DENY),
        (False, "Bash", f"unzip -qo a.zip -d {scratch}../x", DENY),
        (False, "Bash", f"unzip -qo a.zip -d {scratch}*", DENY),
        (False, "Bash", f"unzip -: a.zip -d {scratch}d", DENY),
        (False, "Bash", f"unzip -T a.zip -d {scratch}d", DENY),
        (False, "Bash", f"unzip a.zip -d {scratch}d -d {home}/repo", DENY),
        (False, "Bash", f"UNZIP=-: unzip a.zip -d {scratch}d", DENY),
        (False, "Bash", "unzip a.zip -d", DENY),
        (False, "Bash", f"tar -xP -C {scratch}d", DENY),
        (False, "Bash", f"tar -x --absolute-names -C {scratch}d", DENY),
        (False, "Bash", f"tar -c -C {scratch}d -f {home}/x.tar .", DENY),
        (False, "Bash", f"tar -x --to-command=sh -C {scratch}d", DENY),
        (False, "Bash", f"tar -xC {home}/repo -C {scratch}d", DENY),
        (False, "Bash", f"tar -x -C {scratch}d -C rel", None),
        (False, "Bash", f"tar -x -C {scratch} -C ../x", DENY),
        (False, "Bash", "tar -xzOf a.tgz common/x.tpl | diff - x.tpl", None),
        (False, "Bash", "tar xzOf a.tgz common/x.tpl", None),
        (False, "Bash", "tar -x --to-stdout --file=a.tgz m", None),
        (False, "Bash", "tar -xzf a.tgz m", DENY),
        (False, "Bash", "tar -xO --to-command=sh -f a.tgz", DENY),
        (False, "Bash", "tar -xOP -f a.tgz", DENY),
        (False, "Bash", f"tar -xO -C {home}/repo -f a.tgz", DENY),
        (False, "Bash", "tar -cOf a.tar .", DENY),
        (False, "Bash", f"touch {home}/repos/probe", DENY),
        (False, "Bash", "touch /tmp/probe.md", DENY),
        (False, "Bash", "tmux list-clients -F '#{client_name} #{client_width}x#{client_height}'", None),
        (False, "Bash", "tmux showw -g aggressive-resize", None),
        (False, "Bash", "tmux lsp -a", None),
        (False, "Bash", "tmux kill-server", DENY),
        (False, "Bash", "tmux capture-pane -p -t x", None),
        (False, "Bash", "tmux capturep -pJS - -t x", None),
        (False, "Bash", "tmux capture-pane -t x", DENY),
        (False, "Bash", "tmux capture-pane -tp", DENY),
        (False, "Bash", "tmux capture-pane -S -p", DENY),
        (False, "Bash", "tmux capture-pane -e -p -S -50", None),
        (False, "Bash", "time ssh -v -o BatchMode=yes -o ConnectTimeout=15 -T git@gitlab.com", None),
        (False, "Bash", "ssh -T -p 22 -l git gitlab.com", None),
        (False, "Bash", "ssh -G gitlab.com", None),
        (False, "Bash", "ssh git@gitlab.com personal_access_token t api 30", DENY),
        (False, "Bash", "ssh -T host", DENY),
        (False, "Bash", "ssh -O exit git@gitlab.com", DENY),
        (False, "Bash", f"touch {scratch}../x", DENY),
        (True, "Bash", f"rm -rf {scratch}x {home}/.cache/x", None),
        (True, "Bash", f"rm -rf {scratch}x", None),
        (True, "Bash", "make test; rm /x/a", None),
        (True, "Bash", "cd /x && rm a", None),
        (True, "Bash", "rm /x/a; rm /x/b", None),
        (True, "Bash", "rm -f /x/a || true", None),
        (False, "Bash", "helm upgrade r ./c --kube-context X -n Y --force-conflicts", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --force-conflicts", None),
        (False, "Bash", "helm upgrade r ./c --kube-context X -n Y --reuse-values", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --reuse-values", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --reset-then-reuse-values --dry-run", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --reuse-values --dry-run", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --dry-run", None),
        (True, "Bash", "DEPLOYCTL_PROFILE=p deployctl kubernetes clusters get-credentials --project-name j -y c", None),
        (True, "Bash", "deployctl kubernetes clusters get-credentials c --project-name j", None),
        (False, "Bash", "deployctl kubernetes clusters get-credentials --project-name j c", None),
        (True, "Bash", "deployctl kubernetes clusters list --project-name j", None),
        # A write verb of a cloud client the extension names reaches only the cloud, from a
        # directory under a repo root too.
        (False, "Bash", "DEPLOYCTL_PROFILE=p deployctl compute vms reset abc --project-id d", None),
        (False, "Bash", "deployctl compute vms create vm --project-id d", None),
        (False, "Bash", "deployctl compute vms delete abc --project-id d", None),
        # What it saves into a repo is still held.
        (False, "Bash", f"deployctl compute vms list --project-id d > {rx}/out.txt", DENY),
        (False, "Bash", f"deployctl compute vms reset abc | tee {rx}/out.txt", DENY),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y", None),
        (True, "Bash", "helm upgrade r ./c --kube-context X -n Y --dry-run", None),
        (False, "Bash", "helm install r ./c --kube-context X -n Y", None),
        (True, "Bash", "helmfile --kube-context X apply", None),
        (False, "Bash", "helmfile --kube-context X sync", None),
        (True, "Bash", "helmfile -e dev --kube-context X destroy", None),
        (True, "Bash", "helmfile --kube-context X diff", None),
        (False, "Bash", "helmfile template", None),
        # A whole suite is asked about in chat, never by the hook, so a goal can run one.
        (True, "Bash", "pytest", None),
        (False, "Bash", "pytest tests/", None),
        (True, "Bash", "uv run pytest -q", None),
        (True, "Bash", "python3 -m pytest tests", None),
        (True, "Bash", "go test ./...", None),
        (True, "Bash", "cargo test", None),
        (True, "Bash", "cargo test -p mycrate", None),
        (True, "Bash", "make test", None),
        (False, "Bash", "npm test", None),
        (False, "Bash", "npm run lint", None),
        (True, "Bash", "pytest tests/test_x.py", None),
        (True, "Bash", "pytest -k name", None),
        (True, "Bash", "pytest x.py::test_y", None),
        (True, "Bash", "uv run pytest tests/test_x.py -q", None),
        (True, "Bash", "go test ./pkg/foo -run TestX", None),
        (True, "Bash", "go test ./pkg/foo", None),
        (True, "Bash", "cargo test name", None),
        (True, "Bash", "./scripts/run-tests.sh", None),
        # -mod=mod lets a build command rewrite go.mod and go.sum where it runs.
        (False, "Bash", "go test -mod=mod ./pkg/foo", DENY),
        (False, "Bash", "GOFLAGS=-mod=mod go test ./pkg/foo", DENY),
        (False, "Bash", "GOFLAGS=-mod=mod go vet ./pkg/foo", DENY),
        # So does a GOFLAGS an earlier statement sets, and only for what comes after it.
        (False, "Bash", "export GOFLAGS=-mod=mod; go test ./...", DENY),
        (False, "Bash", "export A=1 GOFLAGS='-v -mod=mod' && go vet ./...", DENY),
        (False, "Bash", "GOFLAGS=-mod=mod; export GOFLAGS; go test ./...", DENY),
        (False, "Bash", "declare -x GOFLAGS=-mod=mod\ngo test ./...", DENY),
        (False, "Bash", "go env -w GOFLAGS=-mod=mod && go test ./...", DENY),
        (False, "Bash", "export GOFLAGS=-mod=mod; sh -c 'go test ./...'", DENY),
        (False, "Bash", "go test ./... && export GOFLAGS=-mod=mod", None),
        (False, "Bash", "for i in 1 2; do go test ./...; export GOFLAGS=-mod=mod; done", DENY),
        (False, "Bash", "while true\ndo\ngo vet ./...\nexport GOFLAGS='-v -mod=mod'\ndone", DENY),
        (False, "Bash", "for i in 1 2; do go test ./...; done", None),
        (False, "Bash", "export GOFLAGS=-v; go test ./...", None),
        (False, "Bash", "export GOFLAGS=-mod=mod; ls", None),
        (False, "Bash", "GOFLAGS=-mod=mod make test; pytest tests", None),
        (False, "Bash", f"cd {scratch}d && export GOFLAGS=-mod=mod; go test ./...", None),
        (False, "Bash", "go list -mod=mod ./...", DENY),
        (False, "Bash", f"cd {scratch}d && GOFLAGS=-mod=mod go vet ./...", None),
        # A test run passes the gate like other opaque code, unless its own flags write
        # beside the tests: an update flag, or Go's -mod=mod.
        (False, "Bash", "go test ./pkg/foo", None),
        (False, "Bash", "uv run pytest tests/test_x.py", None),
        (False, "Bash", f"cd {scratch}d && go test -mod=mod ./pkg/foo", None),
        (False, "Bash", "go test ./pkg/foo -update", DENY),
        # -C names the module's directory; the subcommand after it decides the rating.
        (False, "Bash", f"go -C {rx} test ./pkg/foo", None),
        (False, "Bash", f"go -C={rx} test ./pkg/foo", None),
        (False, "Bash", f"go --C {rx} vet ./...", None),
        (False, "Bash", f"go -C {rx} build ./...", None),
        (False, "Bash", f"go -C {rx} build -o bin/x ./cmd/x", DENY),
        (False, "Bash", f"go -C {rx} mod tidy", DENY),
        (False, "Bash", f"go -C {rx} test -update ./pkg/foo", DENY),
        (False, "Bash", f"caffeinate -i go -C {rx} test ./pkg/foo > {home}/.cache/claude-handoff/s/t.log 2>&1", None),
        (True, "Bash", "go test ./pkg/foo -update", None),
        (False, "Bash", "pytest tests/test_x.py --snapshot-update", DENY),
        (False, "Bash", "python3 -m pytest tests/test_x.py --snapshot-update", DENY),
        (False, "Bash", "uv run pytest tests/test_x.py --snapshot-update", DENY),
        (False, "Bash", "cargo test name -- --update", DENY),
        (False, "Bash", f"cd {scratch}d && go test ./pkg/foo -update", None),
        (False, "Bash", f"cd {scratch}d && pytest tests/test_x.py --snapshot-update", None),
        # A script's flags are its own.
        (False, "Bash", "python3 /x/run.py --update", None),
        (True, "Bash", "xh PUT https://example.com/x a:=1", None),
        (True, "Bash", "xh https://example.com/x a=1", None),
        (True, "Bash", "curl -X DELETE https://example.com/x", None),
        (True, "Bash", "curl -d x https://example.com/x", None),
        (True, "Bash", "curl -sS -H 'Accept: x' --json '{}' https://example.com/x", None),
        (True, "Bash", 'xh PUT "$URL" a:=1', None),
        (False, "Bash", "xh PUT https://example.com/x a:=1", None),
        (True, "Bash", "wget --post-data=a=1 https://example.com/x", None),
        (True, "Bash", "xh PUT :8081/x a:=1", None),
        (True, "Bash", "xh PUT http://localhost:8081/x a:=1", None),
        (True, "Bash", "xh PUT http://127.0.0.1:8081/x a:=1", None),
        (True, "Bash", "curl -X PUT localhost:8081/x -d a", None),
        (True, "Bash", "curl -H 'Origin: http://localhost' -X POST https://example.com/x", None),
        (True, "Bash", "wget --header='Referer: http://localhost' --post-data=a https://e.com/x",
         None),
        (True, "Bash", "curl -X PUT 'http://[::1]:8081/x' -d a", None),
        (True, "Bash", "xh --offline PUT https://example.com/x a:=1", None),
        (True, "Bash", "curl -G -d q=1 https://example.com/x", None),
        (False, "Bash", "xh GET https://example.com/x", None),
        (False, "Bash", "curl https://example.com/x", None),
        (True, "Bash", "git push origin main", None),
        (False, "Bash", "git push origin main", None),
        (True, "Bash", "git lfs push origin main", None),
        (False, "Bash", "git lfs push origin main", None),
        (True, "Bash", "git lfs push --all origin", None),
        (True, "Bash", "git-lfs push origin main", None),
        (False, "Bash", "git lfs lock x.bin", DENY),
        (True, "Bash", "git lfs unlock x.bin", None),
        (True, "Bash", "git push --dry-run", None),
        (True, "Bash", "git -C /x push origin main", None),
        (True, "Bash", "git -c user.name=x --no-pager push", None),
        (True, "Bash", "git --git-dir=/x/.git push", None),
        (True, "Bash", "git push origin v1.2.3", None),
        (True, "Bash", "git commit -m 'push it' && git push -f", None),
        (True, "Bash", "git commit -m 'git push later'", None),
        (True, "Bash", "git rebase main", None),
        (True, "Bash", "git rebase -i HEAD~3", None),
        (True, "Bash", "GIT_SEQUENCE_EDITOR=true git rebase -S -i abc1234~1", None),
        (True, "Bash", "git -C /x rebase main", None),
        (True, "Bash", "git rebase --continue", None),
        (True, "Bash", "git rebase --abort", None),
        (True, "Bash", "git pull --rebase", None),
        (True, "Bash", "git pull -r origin main", None),
        (True, "Bash", "git pull", None),
        (True, "Bash", "git reset --soft HEAD~1", None),
        (True, "Bash", "git reset HEAD~2", None),
        (True, "Bash", "git reset abc1234def", None),
        (True, "Bash", "git reset -- file.py", None),
        (True, "Bash", "git reset file.py", None),
        (True, "Bash", "git reset", None),
        (True, "Bash", "git commit --amend --no-edit", None),
        (True, "Bash", "git filter-repo --path x", None),
        (True, "Bash", "glab mr create --fill", None),
        (False, "Bash", "glab mr create --fill", None),
        (True, "Bash", "glab -R g/p mr merge 3", None),
        (True, "Bash", "glab mr approve 3", None),
        (True, "Bash", "glab mr close 3", None),
        (True, "Bash", "glab mr reopen 3", None),
        (True, "Bash", "glab mr rebase 3", None),
        (True, "Bash", "glab mr accept 3", None),
        (True, "Bash", "glab mr new --fill", None),
        (True, "Bash", "glab mr for 12", None),
        (True, "Bash", "gh pr new --fill", None),
        (True, "Bash", "gh pr create --fill", None),
        (True, "Bash", "gh pr merge 3 --squash", None),
        (True, "Bash", "gh pr close 3", None),
        (True, "Bash", "gh pr review 3 --approve", None),
        (True, "Bash", "gh pr review 3 -a", None),
        (True, "Bash", "gh pr review 3 --comment -b x", None),
        (True, "Bash", "gh pr review 3 -r -b x", None),
        (True, "Bash", "gh pr comment 3 -b x", None),
        (False, "Bash", "gh pr comment 3 -b x", None),
        (True, "Bash", "glab mr update 3 --description-file d.md", None),
        (True, "Bash", "glab mr note 3 -m x", None),
        (False, "Bash", "glab mr note 3 -m x", None),
        (True, "Bash", "glab mr note 3 --resolve abc", None),
        (True, "Bash", "glab mr note create 3 -m x", None),
        (True, "Bash", "glab mr note resolve abc 3", None),
        (True, "Bash", "glab mr note reopen abc 3", None),
        (True, "Bash", "glab -R g/p mr note update 9 3 -m x", None),
        (True, "Bash", "glab mr note delete 9 3", None),
        (True, "Bash", "glab mr note draft publish 3", None),
        (True, "Bash", "glab mr note draft create 3 -m x", None),
        (False, "Bash", "glab mr note list 3", None),
        (False, "Bash", "glab mr note draft list 3", None),
        (True, "Bash", "glab mr view 3", None),
        (True, "Bash", "glab mr checkout 3", None),
        (True, "Bash", "glab api -X POST projects/p/merge_requests -f source_branch=b", None),
        (True, "Bash", "glab api -X PUT projects/p/merge_requests/3/merge", None),
        (True, "Bash", "glab api -X POST projects/p/merge_requests/3/approve", None),
        (True, "Bash", "glab api -X PUT projects/p/merge_requests/3 -f state_event=close", None),
        (True, "Bash", "glab api -X PUT projects/p/merge_requests/3 -f title=x", None),
        (True, "Bash", "glab api projects/p/merge_requests/3/notes -f body=x", None),
        (True, "Bash", "glab api projects/p/merge_requests/3/discussions/abc/notes -f body=x", None),
        (True, "Bash", "glab api -X PUT projects/p/merge_requests/3/discussions/abc -f resolved=true", None),
        (True, "Bash", "glab api -X POST projects/p/merge_requests/3/draft_notes/bulk_publish", None),
        (True, "Bash", "glab api projects/p/merge_requests/3/draft_notes -f note=x", None),
        (False, "Bash", "glab api 'projects/p/merge_requests/3/discussions?per_page=100'", None),
        (True, "Bash", "gh api repos/o/r/pulls/1/comments/5/replies -f body=x", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/comments/5 -f body=x", None),
        (True, "Bash", "gh api repos/o/r/issues/1/comments -f body=x", None),
        (False, "Bash", "gh api repos/o/r/pulls/1/comments", None),
        (True, "Bash", "gh api graphql -f query='mutation{resolveReviewThread(input:{}){x}}'", None),
        (True, "Bash", "glab api graphql -f query='mutation{discussionToggleResolve(input:{}){x}}'", None),
        (True, "Bash", "glab api graphql -f query='mutation{createNote(input:{}){x}}'", None),
        (True, "Bash", "glab api -X POST projects/p/repository/commits --input c.json", None),
        (True, "Bash", "glab api -X DELETE projects/p/repository/branches/b", None),
        (True, "Bash", "glab api projects/p/merge_requests/3", None),
        (True, "Bash", "glab api projects/p/repository/branches", None),
        (True, "Bash", "glab api graphql -f query='mutation{mergeRequestAccept(input:{}){x}}'", None),
        (True, "Bash", "glab api graphql -f query='{project(fullPath:\"g/p\"){mergeRequests{x}}}'", None),
        (True, "Bash", "glab api --method POST projects/p/uploads --form file=@f.png", None),
        (False, "Bash", "glab api --method POST projects/p/uploads --form file=@f.png", None),
        (True, "Bash", "glab api projects/p/uploads --form file=@f.png", None),
        (True, "Bash", "gh api repos/o/r/labels -f name=x", None),
        (False, "Bash", "gh api repos/o/r/labels -f name=x", None),
        (False, "Bash", "glab mr update 3 --description-file d.md", None),
        (False, "Bash", "glab -R g/p mr update 3 -d x", None),
        (False, "Bash", "glab api -X PUT projects/p/merge_requests/3 -f title=x", None),
        (False, "Bash", "glab api projects/p/merge_requests/3/draft_notes -f note=x", None),
        (False, "Bash", "glab issue create -t x", None),
        (False, "Bash", "glab ci retry 5", None),
        (False, "Bash", "gh pr edit 3 --body-file d.md", None),
        (False, "Bash", "glab mr update 3 -d x > d.md", DENY),
        (False, "Bash", "glab mr checkout 3", DENY),
        (False, "Bash", "gh pr checkout 3", DENY),
        (False, "Bash", "gh run download 5", DENY),
        (False, "Bash", "glab ci artifact main build", DENY),
        (False, "Bash", "gh issue develop 3 --checkout", DENY),
        (False, "Bash", "gh repo clone o/r", DENY),
        (True, "Bash", "glab api -X DELETE projects/p/labels/x", None),
        (True, "Bash", "glab api -X DELETE projects/p/merge_requests/3", None),
        (True, "Bash", "glab api graphql -f query='mutation{labelCreate(input:{}){x}}'", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/3 -f title=x", None),
        (True, "Bash", "glab api -X PUT projects/p/merge_requests/3/draft_notes/9 -f note=x", None),
        (True, "Bash", "glab api -X GET projects/p/labels -f search=x", None),
        (True, "Bash", "gh api -X PUT repos/o/r/pulls/1/merge", None),
        (True, "Bash", "gh api repos/o/r/pulls -f title=x -f head=b -f base=main", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/1 -f state=closed", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/1 -f body=x", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/1 --field=state=closed", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/pulls/1 --input b.json", None),
        (True, "Bash", "gh api repos/o/r/pulls/1/reviews --input r.json", None),
        (True, "Bash", "gh api repos/o/r/pulls/1/reviews -f event=APPROVE", None),
        (True, "Bash", "gh api repos/o/r/pulls/1/reviews -f event=COMMENT -f body=x", None),
        (True, "Bash", "gh api -X PATCH repos/o/r/git/refs/heads/b -f sha=abc", None),
        (True, "Bash", "gh api repos/o/r/pulls?state=open", None),
        (True, "Bash", "git tag v1.2.3", None),
        (True, "Bash", "glab release create v1.2.3", None),
        (True, "Bash", "glab -R g/p release create dev-x", None),
        (False, "Bash", "glab release create v1.2.3", None),
        (True, "Bash", "glab api -X POST projects/1/repository/tags -f tag_name=v1 -f ref=main", None),
        (True, "Bash", "glab api projects/1/releases -f tag_name=v1", None),
        (True, "Bash", "glab api projects/1/repository/tags", None),
        (True, "Bash", "glab release list", None),
        (True, "Bash", "docker push registry.example/x:t", None),
        (True, "Bash", "docker image push registry.example/x:t", None),
        (True, "Bash", "docker buildx build --push -t registry.example/x:t .", None),
        (True, "Bash", "docker buildx build --output type=registry -t registry.example/x:t .", None),
        (True, "Bash", "docker build -t registry.example/x:t --push .", None),
        (True, "Bash", "podman push registry.example/x:t", None),
        (True, "Bash", "buildah push registry.example/x:t", None),
        (False, "Bash", "docker push registry.example/x:t", None),
        (True, "Bash", "docker compose push", None),
        (True, "Bash", "docker buildx imagetools create -t registry.example/x:t registry.example/x:a", None),
        (True, "Bash", "docker buildx imagetools create --dry-run -t registry.example/x:t registry.example/x:a", None),
        (True, "Bash", "docker buildx imagetools inspect registry.example/x:t", None),
        (True, "Bash", "skopeo copy --dest-creds u:p docker://a/x:t docker://b/x:t", None),
        (True, "Bash", "skopeo sync --src docker --dest docker a/x b", None),
        (True, "Bash", "skopeo sync --src docker --dest=dir a/x /x/out", None),
        (True, "Bash", "skopeo copy docker://a/x:t dir:/x/out", None),
        (True, "Bash", "skopeo inspect docker://a/x:t", None),
        (True, "Bash", "docker build -t x .", None),
        (True, "Bash", "docker buildx build -t x --load .", None),
        (True, "Bash", "python3 /x/scripts/publish_images.py --branch b --context c --namespace n", None),
        (True, "Bash", "uv run /x/scripts/publish_images.py --branch b", None),
        (True, "Bash", "uv run python3 /x/scripts/publish_images.py --branch b", None),
        (True, "Bash", "/x/scripts/publish_images.py --branch b --context c --namespace n", None),
        (False, "Bash", "kubectl exec p -- sh -c 'rm -rf /data' --help", None),
        (False, "Bash", "python3 /x/deploy.py --help", None),
        (False, "Bash", "python3 /x/report.py fetch garbled-output --org 2", None),
        (False, "Bash", f"python3 /x/report.py fetch g --org 2 --out {scratch}g.json", None),
        (False, "Bash", "python3 /x/report.py fetch g --org 2 --out /x/g.json", DENY),
        (False, "Bash",
         f"python3 /x/report.py fetch g --org 2 --out {home}/.cache/claude-handoff/d/g.json", None),
        (False, "Bash", f"cd {scratch}d && python3 /x/report.py fetch g --org 2 --out g.json", None),
        # go module and build commands write the module files and the binary where they run.
        (False, "Bash", f"cd {scratch}d && go mod tidy", None),
        (False, "Bash", f"cd {scratch}d && export GOFLAGS=-mod=mod && go mod download", None),
        (False, "Bash", f"cd {scratch}d; go get example.com/m@v1.0.0", None),
        (False, "Bash", f"cd {scratch}d && go build -o out .", None),
        (False, "Bash", f"cd {scratch}d && go build -o={scratch}d/bin/out .", None),
        (False, "Bash", f"cd {scratch}d && go mod edit -require=example.com/m@v1.0.0", None),
        (False, "Bash", f"cd {scratch}d && go build -o /x/out .", DENY),
        (False, "Bash", f"cd {scratch}d && go build -o", DENY),
        (False, "Bash", f"cd {scratch}d && go get C o", None),
        (False, "Bash", f"cd {scratch}d && go mod tidy -modfile=/x/go.mod", DENY),
        (False, "Bash", f"cd {scratch}d && go mod edit -require=example.com/m@v1.0.0 /x/go.mod",
         DENY),
        (False, "Bash", f"cd {scratch}d && go -C /x mod tidy", DENY),
        (False, "Bash", f"cd {scratch}d && go mod tidy -C=/x", DENY),
        (False, "Bash", f"cd {scratch}d && go generate ./...", DENY),
        (False, "Bash", f"cd {scratch}d && go work sync", DENY),
        (False, "Bash", f"cd {scratch}d && go install example.com/m@v1.0.0", DENY),
        (False, "Bash", f"cd $(echo {scratch}d) && go mod tidy", DENY),
        (False, "Bash", "cd /x && go mod tidy", DENY),
        # helm dependency build and update write only under the chart and helm's caches.
        (False, "Bash", f"helm dependency build {scratch}c/model/pd-model", None),
        (False, "Bash", f"helm dependency update --skip-refresh {scratch}c/chart", None),
        (False, "Bash", f"cd {scratch}c && helm dependency build model/pd-model", None),
        (False, "Bash", f"cd {scratch}c && helm dependency up --keyring=/x/k", None),
        (False, "Bash", f"helm dependency build {rx}/chart", DENY),
        (False, "Bash", "helm dependency build", DENY),
        (False, "Bash", "helm dependency build ./chart", DENY),
        (False, "Bash", "helm dependency build $D/chart", DENY),
        (False, "Bash", f"helm dependency build --keyring {scratch}k", DENY),
        (False, "Bash", f"helm dependency build {scratch}c {rx}/chart", DENY),
        (False, "Bash", f"helm dependency build --repository-cache {rx}/c {scratch}c", DENY),
        (False, "Bash", f"helm dependency build --content-cache={rx}/c {scratch}c", DENY),
        (False, "Bash", f"helm dependency build --repository-cache={scratch}r {scratch}c", None),
        (False, "Bash", f"HELM_REPOSITORY_CACHE={rx}/c helm dependency build {scratch}c", DENY),
        (False, "Bash", f"export HELM_CONTENT_CACHE={rx}/c && helm dependency build {scratch}c",
         DENY),
        # go mod download adds the go.sum entries it verifies, read-only flags or not.
        (False, "Bash", "go mod download", DENY),
        (False, "Bash", "GOFLAGS=-mod=readonly go mod download example.com/m", DENY),
        # go env -w writes Go's user config file, outside every repo.
        (False, "Bash", "go env -w GOFLAGS=-mod=mod", None),
        # A defaults write to a named domain lands in the user's Library; a domain given as
        # a plist path may land in a repo.
        (False, "Bash", "defaults write com.googlecode.iterm2 K -float 4102444800", None),
        (False, "Bash", "defaults -currentHost delete com.apple.dock K", None),
        (False, "Bash", "defaults -host h write com.apple.dock K -bool true", None),
        (False, "Bash", "defaults write -g K -bool false", None),
        (False, "Bash", f"defaults write {rx}/a.plist K -bool true", DENY),
        (False, "Bash", "defaults write a.plist K -bool true", DENY),
        (False, "Bash", "defaults write ~/x K -bool true", DENY),
        (False, "Bash", "defaults write $D K -bool true", DENY),
        (False, "Bash", "defaults write", DENY),
        # defaults export writes the plist file it names.
        (False, "Bash", f"defaults export com.apple.dock {rx}/a.plist", DENY),
        (False, "Bash", "defaults export com.apple.dock -", None),
        # A build of several packages discards its output, so it changes no repo.
        (False, "Bash", "go build ./...", None),
        (False, "Bash", "go build ./cmd/a", DENY),
        (False, "Bash", "go build -o /dev/null ./cmd/a", None),
        # A signal reaches a process, never a file.
        (False, "Bash", "kill 12345", None),
        (False, "Bash", "kill 12345 && echo x > /x/f", DENY),
        (False, "Bash", "ssh-add -l", None),
        (False, "Bash", "ssh-add -L", None),
        (False, "Bash", "ssh-add ~/.ssh/id_ed25519", None),
        (False, "Bash", "ssh-add -D && echo x > /x/f", DENY),
        # A file outside every repo root is no repo change, whatever its name.
        (True, "Write", {"file_path": "/x/.env.local"}, None),
        (False, "Edit", {"file_path": "/x/.env"}, None),
        (True, "Edit", {"file_path": "/x/env.py"}, None),
        (True, "Edit", {"file_path": "/x/.envrc"}, None),
        (True, "Bash", "echo X=1 > /x/.env.local", None),
        (True, "Bash", "echo X=1 >> /x/.env", None),
        (True, "Bash", "printf x | tee -a /x/.env.dev", None),
        (True, "Bash", "cp /y/a /x/.env", None),
        (True, "Bash", "cp /x/.env.local /y/backup", None),
        (True, "Bash", "mv /x/.env.local /y/b", None),
        (True, "Bash", "mv /y/b /x/.env.local", None),
        (True, "Bash", "sed -i '' s/a/b/ /x/.env.local", None),
        (True, "Bash", "perl -pi -e s/a/b/ /x/.env", None),
        (True, "Bash", "ruby -pi -e 'x' /x/.env", None),
        (True, "Bash", "sed -n 1p /x/.env.local", None),
        (True, "Bash", "cat /x/.env.local", None),
        (True, "Bash", "rm -f /x/.env.local", None),
        (True, "Bash", "truncate -s 0 /x/.env", None),
        (True, "Bash", "ln -s /x/e .env", None),
        (True, "Bash", "install -m 600 /x/e /x/app/.env", None),
        (True, "Bash", "dd if=/x/e of=/x/app/.env", None),
        (True, "Bash", "rsync /x/e /x/app/.env.local", None),
        (True, "Bash", "cp /x/.env ./", None),
        # A relative folder counts from where the writer runs, which follows every cd the
        # line's own shell runs, never one a child wrapper runs, is unknown after one that
        # may not stick, and moves with an env -C.
        (True, "Bash", "cd /x/app && cp /x/.env .", None),
        (True, "Bash", "cd / && cp /x/.env usr", None),
        (True, "Bash", "cd /x/app && ln -s /x/shared/.env", None),
        (True, "Bash", "(cd /x) && cp /x/.env usr", None),
        (True, "Bash", "env -C / cp /x/.env usr", None),
        (True, "Bash", "cd / && nohup cd /x; cp /x/.env usr", None),
        (True, "Bash", "cp /x/.env.local backup", None),
        # An option's value is no source.
        (True, "Bash", "rsync -a --exclude .env /x/src/ /x/dst/", None),
        (True, "Bash", "install -m 644 /x/.env.example /x/app/settings", None),
        (True, "Bash", "install -Dm 644 /x/.env.example /x/app/settings", None),
        (True, "Bash", "rsync -a -e ssh /x/.env /x/dst/", None),
        (False, "Bash", "pkill -f temporal", None),
        (True, "Bash", "pkill -f temporal", None),
        (True, "Bash", "killall temporal", None),
        (True, "Bash", "sleep 1 && pkill temporal", None),
        (False, "Bash", "fuser -k 8080/tcp", None),
        (True, "Bash", "fuser -km /mnt/x", None),
        (False, "Bash", "fuser -v 8080/tcp", None),
        (True, "Bash", "pgrep -fl temporal", None),
        (False, "Bash", f"cd {rx} && python3 /x/report.py fetch g --org 2 --out g.json", DENY),
        (False, "Bash", f"cd {scratch}d && python3 /x/report.py fetch g --org 2 --out $u.json",
         DENY),
        (False, "Bash", "python3 /x/report.py diff g /x/g.json --org 2", None),
        (False, "Bash", "python3 /x/report.py login", None),
        (False, "Bash", "python3 /x/report.py publish g /x/g.json --org 2 --message m", None),
        (False, "Bash", f"python3 /x/report.py shot g --org 2 --out {scratch}g.png", None),
        (False, "Bash", "python3 /x/report.py shot g --org 2 --out /x/g.png", DENY),
        (False, "Bash", f"cd {rx} && python3 /x/report.py shot g --org 2 --out g.png", DENY),
        (False, "Bash", "bash -c 'rm -rf /x' --help", DENY),
        (False, "Bash", "kubectl get pods --help", None),
        (False, "Bash", "helm upgrade --help", None),
        (False, "Bash", "python3 --help", None),
        # A logical line runs on through a quoted or an escaped newline.
        (False, "Bash", 'python3 -c "\nimport json\nprint(1)\n"', None),
        # perl and ruby code runs as python's does; only an in-place edit names its target.
        (False, "Bash", f"cd {rx} && perl -e 'print 1'", None),
        (False, "Bash", f"cd {rx} && ruby -e 'puts 1'", None),
        (False, "Bash", f"cd {rx} && osascript -l JavaScript icon.js status", None),
        (False, "Bash", f"cd {rx} && osascript -e 'return 1'", None),
        (False, "Bash", f"cd {rx} && osascript icon.js > f", DENY),
        (False, "Bash", f"cd {rx} && osascript icon.js && touch f", DENY),
        (False, "Bash", f"cd {rx} && perl -e 'alarm 12; exec @ARGV' pomerium-cli version", None),
        (False, "Bash", f"cd {rx} && perl -pi -e s/a/b/ f", DENY),
        (False, "Bash", f"cd {rx} && perl -i.bak -pe s/a/b/ f", DENY),
        (False, "Bash", f"cd {rx} && ruby -pi -e 'x' f", DENY),
        (False, "Bash", "kubectl get pods \\\n  --context X -n Y", None),
        (False, "Bash", f'echo "a\nb"\ngit -C {rx} add f', DENY),
        (False, "Bash", f"git -C {rx} \\\n  stash", DENY),
        (False, "Bash", "( cd /x\n  git stash )", DENY),
        (False, "Bash", f"echo a # don't\ngit -C {rx} stash", DENY),
        (False, "Bash", "git -c core.fsmonitor=/x.sh status", DENY),
        (False, "Bash", f"git -C {rx} -c diff.external=/x.sh diff", DENY),
        (False, "Bash", "git --config-env=core.pager=X log", DENY),
        (False, "Bash", "git grep -c foo", None),
        (False, "Bash", "git log -c -1", None),
        (False, "Bash", "sed -n 'w /x/out' f", DENY),
        (False, "Bash", "sed 's/a/b/w /x/out' f", DENY),
        (False, "Bash", "sed -n '1,5p' f", None),
        (False, "Bash", "sed 's/new world/x/' f", None),
        (False, "Bash", "git branch -a --contains abc", None),
        (False, "Bash", "git branch --list 'x/*'", None),
        (False, "Bash", "git branch new-branch", DENY),
        (False, "Bash", "git reflog -n 40 --date=iso", None),
        (False, "Bash", "git -C /x reflog -n 60 HEAD", None),
        (False, "Bash", "git reflog show main", None),
        (False, "Bash", "git reflog exists main", None),
        (False, "Bash", "git reflog expire --all", DENY),
        (False, "Bash", "git reflog delete HEAD@{1}", DENY),
        (False, "Bash", "git reflog drop main", DENY),
        (False, "Bash", "git reflog write main abc def msg", DENY),
        (False, "Bash", "git config user.email", None),
        (False, "Bash", "git config --global user.email", None),
        (False, "Bash", "git config user.email x", DENY),
        (False, "Bash", "git config --unset user.email", DENY),
        (False, "Bash", "git config get user.email", None),
        (False, "Bash", "git config list", None),
        (False, "Bash", "git config set user.email x", DENY),
        (False, "Bash", "git config edit", DENY),
        (False, "Bash", "git config -f .gitconfig user.email", None),
        (False, "Bash", "git config --file .gitconfig user.email x", DENY),
        (False, "Bash", "kubectl get crd --context X", None),
        (False, "Bash", "kubectl get namespaces --context X", None),
        (False, "Bash", "kubectl get clusterpolicies --context X", None),
        (False, "Bash", "kubectl get clusterpolicy pin --context X -o yaml", None),
        (False, "Bash", "kubectl describe cpol pin --context X", None),
        (False, "Bash", "python3 -m json.tool", None),
        (False, "Bash", "python3 -m unittest", None),
        (False, "Bash", "gh api graphql -f query='{viewer{login}}'", None),
        (False, "Bash", "gh api graphql -f query='mutation{x}'", None),
        (True, "Bash", "kubectl config use-context x", None),
        (False, "Bash", "kubectl config use-context x", None),
        (True, "Bash", "kubectx x", None),
        (False, "Bash", "kubectx x", None),
        (True, "Bash", "kubens x", None),
        (True, "Bash", "kubectl label node n example.com/owner=x --context X", None),
        (True, "Bash", "kubectl taint nodes n k=v:NoSchedule --context X", None),
        (True, "Bash", "kubectl cordon n --context X", None),
        (False, "Bash", "kubectl rollout status deploy/x --context X -n Y", None),
        (True, "Bash", "kubectl rollout restart deploy/x --context X -n Y", None),
        (True, "Bash", "kubectl apply -f x.yaml --context X -n Y", None),
        (False, "Bash", "kubectl apply -f x.yaml --context X -n Y", None),
        (False, "Bash", "kubectl apply -f x.yaml --dry-run=server --context X -n Y", None),
        (True, "Bash", "kubectl drain n --context X --ignore-daemonsets", None),
        (False, "Bash", "kubectl drain n --context X --ignore-daemonsets", None),
        (False, "Bash", "frobnicate --flag", ASK),
        (False, "Bash", "frobnicate | grep x", ASK),
        (False, "Bash", "frobnicate && touch /etc/x", DENY),
        # Deny or ask is judged on what the gate holds: a known write it lets through, such as
        # brew, leaves an unknown program beside it an ask.
        (False, "Bash", "brew upgrade x; frobnicate", ASK),
        (False, "Bash", "HOMEBREW_NO_AUTO_UPDATE=1 brew upgrade -y x 2>&1 >/dev/null\n"
                        "bash -c 'gvm use go0.0.0' 2>&1", ASK),
        # Sourcing a script runs its text in the shell, a known write wherever it sits.
        (False, "Bash", "brew upgrade x; bash -c '. \"$HOME/.gvm/scripts/gvm\" && gvm use g'",
         DENY),
        (False, "Bash", "frobnicate > out.txt", DENY),
        (False, "Bash", "frobnicate; git stash", DENY),
        (False, "Bash", "stern x --context X -n Y", None),
        (False, "Bash", "kubectl --help", None),
        (False, "Bash", "python3 -m pytest tests/", None),
        (False, "Bash", "zsh -ic 'echo $HISTFILE; setopt | grep -i hist'", None),
        (False, "Bash", 'which claude; stat -f "%Sm %N" "$(readlink -f "$(which claude)")" 2>&1', None),
        (False, "Bash", "claude auth status", None),
        (False, "Bash", "claude -p auth status", DENY),
        (False, "Bash", "claude plugin list --json --available", None),
        (False, "Bash", "claude plugin marketplace list", None),
        (False, "Bash", "claude -p plugin list", DENY),
        (False, "Bash", "claude mcp list", None),
        (False, "Bash", "claude mcp get x", None),
        (False, "Bash", "claude -p mcp list", DENY),
        # claude plugin writes only ~/.claude/plugins, unless scoped to the working directory.
        (False, "Bash", "claude plugin install foo", None),
        (False, "Bash", "claude plugin marketplace update", None),
        (False, "Bash", "claude plugin install foo --scope project", DENY),
        (False, "Bash", "claude plugin install foo -s local", DENY),
        (False, "Bash", '"$HOME/.local/bin/claude" plugin update a@b 2>/dev/null', None),
        # claude mcp writes ~/.claude.json, unless its scope is, or may be, the project's.
        (False, "Bash", "claude mcp add --transport http --scope user x https://example.com/mcp",
         None),
        (False, "Bash", "claude mcp add x -- npx y --scope project", None),
        (False, "Bash", "claude mcp add-json x '{}' -s local", None),
        (False, "Bash", "claude mcp remove x --scope=user", None),
        (False, "Bash", "claude mcp remove x", DENY),
        (False, "Bash", "claude mcp add --scope project x https://example.com/mcp", DENY),
        (False, "Bash", "claude mcp add -sproject x -- npx y --scope user", DENY),
        (False, "Bash", "claude mcp add -s user --scope project x https://example.com/mcp", DENY),
        (False, "Bash", 'claude mcp add --scope "$S" x https://example.com/mcp', DENY),
        (False, "Bash", f"CLAUDE_CONFIG_DIR={rx} claude mcp add x https://example.com/mcp", DENY),
        (False, "Bash", "claude mcp add x https://example.com/mcp > out.txt", DENY),
        # brew writes only its own prefix, except bundle, which writes a Brewfile here.
        (False, "Bash", "HOMEBREW_NO_AUTO_UPDATE=1 /opt/homebrew/bin/brew upgrade -y x 2>&1 "
                        ">/dev/null", None),
        (False, "Bash", "brew bundle dump", DENY),
        # Only repos under the roots are the gate's: a write elsewhere passes, unless it
        # names a path into a root.
        (False, "Bash", "cd /opt/x && make install", None),
        (False, "Bash", f"cd /opt/x && make install PREFIX={rx}", DENY),
        (False, "Bash", "cd /opt/x && bash -lc 'touch /etc/y'", DENY),
        # A shell's -c body runs where the shell starts, and is held to the same rules.
        (False, "Bash", f"cd /opt/x && caffeinate -i sh -c 'npm ci && npm run package' "
                        f"> {scratch}b.log 2>&1", None),
        (False, "Bash", "cd /opt/x && sh -c 'cd sub && npm ci'", None),
        (False, "Bash", "cd /opt/x && sh -c \"bash -c 'npm ci'\"", None),
        (False, "Bash", f"cd {rx} && sh -c 'npm ci'", DENY),
        (False, "Bash", f"cd /opt/x && sh -c 'cd {rx} && npm ci'", DENY),
        (False, "Bash", f"cd /opt/x && sh -c 'npm ci && git -C {rx} commit -m x'", DENY),
        (False, "Bash", f"cd /opt/x && sh -c 'npm ci > {rx}/log'", DENY),
        (False, "Bash", f"cd /opt/x && sh -c \"bash -c 'cd {rx} && npm ci'\"", DENY),
        (False, "Bash", f"cd /opt/x && env -C {rx} sh -c 'npm ci'", DENY),
        (False, "Bash", f"cd /opt/x && sh -c 'cd \"$0\" && npm ci' {rx}", DENY),
        (False, "Bash", "cd \"$D\" && sh -c 'npm ci'", DENY),
        (False, "Bash", "sh -c 'npm ci'", DENY),
        (False, "Bash", "cd /opt/x && sh -c 'pytest tests/test_x.py --snapshot-update'", DENY),
        (False, "Bash", "cd /opt/x && A=1 sh -c 'pytest tests/test_x.py --snapshot-update'", DENY),
        # Outside the roots git passes only when all that could point it at a repo is known.
        (False, "Bash", f"cd /opt/x && export GIT_DIR={rx}/.git; git commit -m y", DENY),
        (False, "Bash", f"cd /opt/x && GIT_WORK_TREE={rx} git checkout -- .", DENY),
        (False, "Bash", f"cd /opt/x && GIT_COMMON_DIR={rx}/.git git commit -m y", DENY),
        (False, "Bash", "cd /opt/x && read GIT_DIR < f; export GIT_DIR; sh -c 'git commit -m y'",
         DENY),
        (False, "Bash", f"cd /opt/x && git --git-dir={rx}/.git commit -m y", DENY),
        (False, "Bash", f"cd {scratch} && git --work-tree {rx} checkout -- .", DENY),
        (False, "Bash", f"cd /opt/x && git --bare --git-dir={rx}/.git commit -m y", DENY),
        (False, "Bash", f"cd /opt/x && git --no-optional-locks -C {rx} commit -am y", DENY),
        (False, "Bash", f"cd /opt/x && git --unknown -C {rx} commit -am y", DENY),
        (False, "Bash", f"cd /opt/x && git -c core.worktree={rx} checkout -- .", DENY),
        (False, "Bash", "cd /opt/x && git -c alias.x='!f' x", DENY),
        (False, "Bash", f"cd /opt/x && git init --separate-git-dir={rx}/.git", DENY),
        (False, "Bash", f"cd /opt/x && git init --se={rx}/.git && git commit -am y", DENY),
        (False, "Bash", f"cd /opt/x && git init --se {rx}/.git", DENY),
        (False, "Bash", f"cd /opt/x && git clone --separate-git-dir={rx}/.git https://h/a.git y",
         DENY),
        (False, "Bash", f"cd /opt/x && git clone --separate-git-dir {rx}/g https://h/a.git y",
         DENY),
        (False, "Bash", f"cd /opt/x && git clone --sep {rx}/g https://h/a.git y", DENY),
        (False, "Bash", f"cd /opt/x && GIT_TRACE={rx}/t.log git commit -m y", DENY),
        (False, "Bash", f"cd /opt/x && V=GIT_; export \"${{V}}DIR={rx}/.git\"; git commit -m y",
         DENY),
        (False, "Bash", f"GIT_TRACE={rx}/t.log git status", DENY),
        (False, "Bash", f"GIT_TRACE={scratch}t.log git status", None),
        (False, "Bash", "GIT_TRACE=1 git status", None),
        (False, "Bash", f"GIT_TRACE={rx}/t.log sh -c 'git status'", DENY),
        (False, "Bash", f"export GIT_TRACE2_EVENT={rx}/t.log; git status", DENY),
        (False, "Bash", "cd /opt/x && export \"$V\"; git commit -m y", DENY),
        (False, "Bash", "cd /opt/x && export A=$B; git commit -m y", None),
        (False, "Bash", f"cd /opt/x && git worktree add {rx}/w", DENY),
        (False, "Bash", f"cd /opt/x && git format-patch -o{rx}/p HEAD~1", DENY),
        (False, "Bash", "cd /opt/x && git init \"$D\"", DENY),
        (False, "Bash", f"cd /opt/x && git apply --unsafe-paths --directory={rx} p.diff", DENY),
        (False, "Bash", "cd /opt/x && git apply p.diff && git reflog delete HEAD@{1}", None),
        (False, "Bash", "cd /opt/x && git commit -am 'fix: a b' && git tag v1", None),
        (False, "Bash", "cd /opt/x && GIT_AUTHOR_NAME=a git -c user.name=b commit -m \"$M\"", None),
        (False, "Bash", "cd /opt/x && git --git-dir=/opt/y/.git commit -m y", None),
        (False, "Bash", "cd /opt/x && git init y && git worktree add ../z", None),
        (False, "Bash", "cd /opt/x && git -c core.editor=vim", None),
        (False, "Bash", "git --no-optional-locks status", None),
        (False, "Bash", f"git --git-dir={rx}/.git log", None),
        # A program built at run time may change any repo.
        (False, "Bash", f"cd /opt/x && set -- git -C {rx} commit -m x; \"$@\"", ASK),
        (False, "Bash", "cd /opt/x && $TOOL install", ASK),
        (False, "Bash", "cd /opt/x && \"$DIR/bin/pip\" install x", None),
        # A body may run the words after it, which its own text never shows.
        (False, "Bash", f"cd /opt/x && sh -c '\"$@\"' _ git -C {rx} commit -m x", ASK),
        (False, "Bash", f"cd /opt/x && sh -c 'exec \"$@\"' _ rm -rf {rx}/README.md", ASK),
        (False, "Bash", f"cd /opt/x && sh -c '$0' 'git -C {rx} commit -m x'", ASK),
        # What the outer command sets reaches the body.
        (False, "Bash", f"cd /opt/x && KREW_ROOT={rx}/k sh -c 'kubectl krew install ctx'", DENY),
        (False, "Bash", f"cd {scratch} && HOME={rx} sh -c 'mkdir -p ~/d'", DENY),
        (False, "Bash", "HOME=/x sh -c 'mkdir -p ~/.cache/d'", DENY),
        (False, "Bash", f"KREW_ROOT={rx}/k sh -c 'kubectl krew install ctx'", DENY),
        (False, "Bash", "FOO=1 sh -c 'pytest tests'", None),
        # A GOFLAGS set in the body or on the shell is judged as one on the go command.
        (False, "Bash", "sh -c 'GOFLAGS=-mod=mod go test ./...'", DENY),
        (False, "Bash", "GOFLAGS=-mod=mod sh -c 'go test ./...'", DENY),
        (False, "Bash", "GOFLAGS=-mod=mod sh -c 'go vet ./...'", DENY),
        (False, "Bash", "env GOFLAGS='-v -mod=mod' sh -c \"bash -c 'go test ./...'\"", DENY),
        (False, "Bash", "GOFLAGS=-v sh -c 'go test ./...'", None),
        (False, "Bash", "GOFLAGS=-mod=mod sh -c 'echo go'", None),
        (False, "Bash", f"cd {scratch}d && GOFLAGS=-mod=mod sh -c 'go test ./...'", None),
        (False, "Bash", f"cd {scratch}d && GOFLAGS=-mod=mod sh -c 'cd {rx} && go test ./...'",
         DENY),
        (False, "Bash", f"cd {scratch}d && GOFLAGS='-mod=mod -modfile={rx}/go.mod' "
                        "sh -c 'go test ./...'", DENY),
        # A clone in a body never gets past the clone check unasked.
        (False, "Bash", "cd /opt/x && sh -c 'git clone https://h/a/b.git'", DENY),
        (False, "Bash", "cd /opt/x && git stash", None),
        (False, "Bash", "cd /opt/x && go generate ./...", DENY),
        (False, "Bash", f"cd {home} && pip install x", None),
        (False, "Edit", {"file_path": f"{home}/.oh-my-zsh/custom/x.zsh"}, None),
        # A clone outside the roots asks in every gate state; inside one it is the gate's.
        (False, "Bash", "git clone https://example.com/r.git /opt/r", ASK),
        (True, "Bash", "git clone https://example.com/r.git /opt/r", ASK),
        (True, "Bash", "cd /opt && gh repo clone o/r", ASK),
        (True, "Bash", "cd /opt && glab repo clone -g grp", ASK),
        (True, "Bash", "git clone https://example.com/r.git $D", ASK),
        (False, "Bash", f"git clone https://example.com/r.git {rx}", DENY),
        (True, "Bash", f"git clone https://example.com/r.git {rx}", None),
        (True, "Bash", f"cd {rx} && gh repo clone o/r -- --depth 1", None),
        (True, "Bash", f"git clone https://example.com/r.git {scratch}r", None),
        (False, "Bash", "claude -p 'Review' --tools \"\" --disallowedTools 'mcp__*'", None),
        (False, "Bash", "claude -p 'Review' --tools \"\"", DENY),
        (False, "Bash", "claude -p 'Review'", DENY),
        (False, "Bash", "claude", DENY),
        (False, "Bash", "xh :8081/api/clusters", None),
        (False, "Bash", "xh GET localhost:8081/api/clusters Authorization:x | jq .", None),
        (False, "Bash", "xh POST localhost:8081/api/clusters name=x", DENY),
        (False, "Bash", "xh localhost:8081/api/clusters name=x", DENY),
        (False, "Bash", "xh localhost:8081/api/clusters q==x", None),
        (False, "Bash", "xh -d localhost:8081/file", DENY),
        (True, "Bash", "xh DELETE localhost:8081/api/clusters/1", None),
        (False, "Bash", "xh post localhost:8081/api/clusters", DENY),
        (False, "Bash", "xh put localhost:8081/api/clusters/1 --raw '{}'", DENY),
        (False, "Bash", "xh --form localhost:8081/upload f@/etc/hosts", DENY),
        (False, "Bash", "xh 'localhost:8081/api/clusters?name=x'", None),
        (False, "Bash", "xh -a u:p http://user@host/x", None),
        (False, "Bash", "xh -a u:p http://host/x k=v", None),
        (False, "Bash", "xh --verify no 'host/x?y=1'", None),
        # An HTTP client saves only the files its flags name: a word the shell builds
        # elsewhere in it, such as a credential, points at no file.
        (False, "Bash", f'xh -a "u:$(cat /c/t)" GET https://h/x -o {scratch}d/p.json', None),
        (False, "Bash", f'curl -u "u:$(cat /c/t)" https://h/x -o {scratch}d/p.json', None),
        (False, "Bash", f'xh -a "u:$(cat /c/t)" GET https://h/x -o {rx}/p.json', DENY),
        (False, "Bash", 'xh -a "u:$(cat /c/t)" GET https://h/x -o "$OUT"', DENY),
        (False, "Bash", f'xh -a "u:$(cat /c/t)" GET https://h/x -o {scratch}d/p.json '
                        f'--session {rx}/s.json', DENY),
        (False, "Bash", f'cd {rx} && xh -a "u:$(cat /c/t)" -d https://h/x', DENY),
        (False, "Bash", f'cd {rx} && curl -u "u:$(cat /c/t)" -O https://h/x', DENY),
        # A write to loopback changes a local service, wherever its reply is saved.
        (False, "Bash", f"xh POST localhost:8081/x name=x -o {scratch}d/p.json", DENY),
        (False, "Bash", "kubectl get pods --context X -n 123 > /private/tmp/claude/p", None),
        (False, "Bash", "bash -lc 'touch /etc/x'", DENY),
        (False, "Bash", f"bash {scratch}check.sh", None),
        (False, "Bash", f"python3 {scratch}check.py", None),
        (True, "Bash", f"python3 {scratch}check.py", None),
        (False, "Bash", f"python3 {os.path.realpath(__file__)} --selftest", None),
        (False, "Write", {"file_path": f"{scratch}a.md"}, None),
        (True, "Write", {"file_path": f"{scratch}a.md"}, None),
        (True, "Edit", {"file_path": "/tmp/claude/a.md"}, None),
        (True, "Write", {"file_path": f"{home}/.cache/claude-handoff/d/a.md"}, None),
        (False, "Write", {"file_path": "/tmp/a.md"}, None),
        (True, "Write", {"file_path": "/private/tmp/a.md"}, None),
        (True, "Bash", "echo x > /tmp/a.diff", None),
        (True, "Bash", "rm -f /tmp/a.diff", None),
        (False, "Write", {"file_path": f"{home}/.claude/lfg-state/x"}, DENY),
        (False, "Write", {"file_path": f"{home}/.claude/scratch-paths/x"}, DENY),
        (False, "Write", {"file_path": f"{home}/.claude/plugins/installed_plugins.json"}, DENY),
        (False, "Edit", {"file_path": f"{home}/repos/x.py"}, None),
        (True, "Edit", {"file_path": f"{home}/repos/x.py"}, None),
        (False, "NotebookEdit", {"notebook_path": f"{scratch}n.ipynb"}, None),
        (False, "NotebookEdit", {"notebook_path": f"{home}/repos/n.ipynb"}, None),
        (False, "Write", {}, None),
        (True, "Bash", "cp /x/a /x/b /x/dir", None),
    ]
    for gate_open, tool_name, tool_input, expected in cases:
        if tool_name == "Bash":
            tool_input = {"command": tool_input}
        # A command with no directory of its own is judged against the working directory,
        # so the table is judged from one under a repo root that is neither a repo nor a
        # scratch root.
        got = decide_call(tool_name, tool_input, gate_open, os.path.join(REPO_ROOTS[0], "no-repo"))
        shown_input = (tool_input["command"].replace("\n", "\\n") if tool_name == "Bash"
                       else f"{tool_name} {tool_input}")
        check(f"[{'open' if gate_open else 'closed'}] {shown_input}", kind(got), expected)
    reason_cases = [
        # (command, expected reason) with the gate closed
        # The path a first statement assigns is read in place of its variable, so the gate
        # judges the path - a repo path gets the refusal - and every other shape holds.
        (f"D={rx}; mkdir -p $D/old", BASH_REFUSAL),
        (f"D={rx}; cd $D && printf a > mod/go.mod", BASH_REFUSAL),
        (f'D="{home}/.cache/d"; mkdir -p $D', SHELL_PATH_REASON),
        (f"D={home}/.cache/d mkdir -p $D", SHELL_PATH_REASON),
        (f"D={home}/.cache/d | mkdir -p $D", SHELL_PATH_REASON),
        (f"D={home}/.cache/d; D={rx}; mkdir -p $D", SHELL_PATH_REASON),
        (f"D={home}/.cache/d; read D; mkdir -p $D", SHELL_PATH_REASON),
        (f"D={home}/.cache/d; mkdir -p $D '$D'", SHELL_PATH_REASON),
        (f"D={home}/.cache/d; mkdir -p $DIR", SHELL_PATH_REASON),
        (f"D={home}/.cache/d; mkdir -p $D$(echo /x)", SHELL_PATH_REASON),
        (f"cd {rx} && git archive HEAD | tar -x -C $D/old", SHELL_PATH_REASON),
        (f"cp $SRC {rx}/f", BASH_REFUSAL),
        ('git commit -m "$MSG"', BASH_REFUSAL),
        (f"git -C $D commit -m m && touch {rx}/f", BASH_REFUSAL),
        ("echo hi > $TMPDIR/x", SHELL_PATH_REASON),
        ("echo hi > out.txt", BASH_REFUSAL),
        (f"echo hi > $D/x; echo hi > {rx}/f", BASH_REFUSAL),
        ("mkdir -p $D/m && cd $D && printf a > m/f", SHELL_PATH_REASON),
        (f"cd $D && printf a > {rx}/f", BASH_REFUSAL),
        (f"cd {rx} || cd /x; printf a > f", BASH_REFUSAL),
        # A fetch into a ref of its own is told to read FETCH_HEAD; one that moves a branch
        # or a tag, or comes with another repo write, keeps the refusal.
        ("git fetch origin refs/merge-requests/1/head:refs/cr/mr-1", NAMED_REF_FETCH_REASON),
        ("git fetch origin main:main", BASH_REFUSAL),
        ("git fetch origin x:refs/tags/t", BASH_REFUSAL),
        ("git fetch origin x:refs/cr/a main:main", BASH_REFUSAL),
        (f"git fetch origin x:refs/cr/a && touch {rx}/f", BASH_REFUSAL),
    ]
    reason_cases += [("cd /opt/x && $TOOL install", (ASK, BUILT_PROGRAM_REASON))]
    for command, expected in reason_cases:
        got = decide_call("Bash", {"command": command}, False,
                          os.path.join(REPO_ROOTS[0], "no-repo"))
        check(f"reason {command}", got,
              expected if isinstance(expected, tuple) else (DENY, expected))
    check("a clone outside the roots names them",
          clone_outside_roots_reason(), "clones a repo outside ~/repos, ~/.claude, where the "
          "gate would not guard it")

    # The hook's output, by the session's state under the Claude Code config folder.
    os.environ["CLAUDE_CONFIG_DIR"] = os.path.join(fixtures, "claude")
    write("claude/lfg-state/open", "open\n")
    write("claude/lfg-state/turn", "one-turn\n")
    write("claude/lfg-state/spent", "\n")
    for session, expected in (("open", None), ("turn", None), ("spent", ASK),
                              ("missing", ASK), (None, ASK)):
        result = hook_output({"tool_name": "Bash", "session_id": session, "cwd": no_repo,
                              "tool_input": {"command": "frobnicate --flag"}}, config)
        check(f"session {session!r}: an unclassified program",
              (result or {}).get("hookSpecificOutput", {}).get("permissionDecision"), expected)
    # In auto mode the rating hook leaves the call as written, so the gate's own ask names
    # the rating in its reason; outside auto mode the description carries it.
    for mode, opens_with_rating in (("auto", True), ("default", False)):
        result = hook_output({"tool_name": "Bash", "session_id": "s", "permission_mode": mode,
                              "cwd": no_repo,
                              "tool_input": {"command": "frobnicate --flag"}}, config)
        reason = result["hookSpecificOutput"].get("permissionDecisionReason", "")
        check(f"ask reason in {mode} mode", reason.startswith("🟣 UNCLASSIFIED · "),
              opens_with_rating)
    payload_cases = [
        ({"tool_name": "Bash", "session_id": "s"}, DENY),
        ({"tool_name": "Bash", "session_id": "s", "tool_input": {}}, DENY),
        ({"tool_name": "Write", "session_id": "s", "tool_input": None}, DENY),
        ({"tool_name": "Read", "session_id": "s", "tool_input": {"file_path": "/x"}}, None),
        ({"tool_name": "mcp__x__frob", "session_id": "s", "tool_input": {}}, None),
    ]
    for payload, expected in payload_cases:
        result = hook_output(payload, config)
        got = (result or {}).get("hookSpecificOutput", {})
        check(f"payload {payload}", got.get("permissionDecision"), expected)
        if expected == DENY:
            check("a failure names the hook", got["permissionDecisionReason"].startswith(HOOK),
                  True)
    # Only the rating hook changes a call's input; the gate allows, asks or denies.
    for mode, command in (("default", "ls"), (None, "ls"), ("auto", "frobnicate"),
                          ("auto", f"touch {rx}/f")):
        payload = {"tool_name": "Bash", "session_id": "s", "permission_mode": mode, "cwd": no_repo,
                   "tool_input": {"command": command, "description": "lists files"}}
        got = "updatedInput" in (hook_output(payload, config) or {}).get("hookSpecificOutput", {})
        check(f"input unchanged {mode} {command!r}", got, False)
    os.environ.pop("CLAUDE_CONFIG_DIR")

    # The gate holds repo changes only: throwaway repos stand in for real ones, and the
    # scratch roots narrow to one directory so the repos sit outside them.
    root = os.path.join(fixtures, "repos")

    def repo(name, branch):
        path = os.path.join(root, name)
        for args in (["init", "-q", "-b", branch], ["-c", "user.email=t@t", "-c", "user.name=t",
                     "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(["git", "-C", path, *args] if args[0] != "init"
                           else ["git", *args, path], check=True, capture_output=True)
        return path

    on_main = repo("on-main", "main")
    with open(os.path.join(on_main, ".gitignore"), "w") as f:
        f.write("ignored/\n*.log\n.claude/settings.local.json\n")
    with open(os.path.join(on_main, "tracked.log"), "w") as f:
        f.write("x\n")
    subprocess.run(["git", "-C", on_main, "add", "-f", "tracked.log"], check=True)
    not_repo = os.path.join(root, "plain")
    os.makedirs(not_repo)
    saved_roots = (GATE_SCRATCH_ROOTS, REPO_ROOTS)
    scratch_dir = os.path.join(root, "scratch")
    os.makedirs(scratch_dir)
    # A repo file under a second name, in scratch and in a folder outside the repo roots.
    elsewhere = os.path.join(fixtures, "elsewhere")
    os.makedirs(elsewhere)
    with open(os.path.join(scratch_dir, "one"), "w") as f:
        f.write("x\n")
    for folder in (scratch_dir, elsewhere):
        os.link(os.path.join(on_main, "tracked.log"), os.path.join(folder, "two"))
    with open(os.path.join(scratch_dir, "p.diff"), "w") as f:
        f.write("--- f.md\n+++ f.md\n@@ -1 +1 @@\n-a\n+b\n")
    with open(os.path.join(scratch_dir, "multi.diff"), "w") as f:
        f.write("--- f.md\n+++ f.md\n@@ -1 +1 @@\n-a\n+b\n"
                "--- README.md\n+++ README.md\n@@ -1 +1 @@\n-a\n+b\n")
    with open(os.path.join(scratch_dir, "mixed.diff"), "w") as f:
        f.write("--- f.md\n+++ f.md\n@@ -1 +1 @@\n-a\n+b\n*** README.md\n--- README.md\n"
                "***************\n*** 1 ****\n! a\n--- 1 ----\n! b\n")
    with open(os.path.join(scratch_dir, "indent.diff"), "w") as f:
        f.write("--- f.md\n+++ f.md\n@@ -1 +1 @@\n-a\n+b\n"
                " --- README.md\n +++ README.md\n @@ -1 +1 @@\n -a\n +b\n")
    linked = os.path.join(fixtures, "linked")
    os.makedirs(linked)
    with open(os.path.join(linked, ".git"), "w") as f:
        f.write(f"gitdir: {on_main}/.git/worktrees/linked\n")
    GATE_SCRATCH_ROOTS = (os.path.realpath(scratch_dir) + "/",)
    REPO_ROOTS = (os.path.realpath(root) + "/",)
    gate_cases = [
        # (tool, input, expected decision with the gate closed), run from on_main
        ("Bash", {"command": "python3 -c 'print(1)'"}, None),
        ("Bash", {"command": "uv run --with pyyaml python3 -c 'print(1)'"}, None),
        ("Bash", {"command": "docker run --rm img amtool template render"}, None),
        ("Bash", {"command": f"echo x > {scratch_dir}/out"}, None),
        ("Bash", {"command": f"echo x > {on_main}/out"}, DENY),
        ("Bash", {"command": f"sed -i '' s/a/b/ {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"sed -i '' 's/a b/c d/g' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' -e 's/a/b/' -e 's|c|d|g' {scratch_dir}/f.md"},
         None),
        ("Bash", {"command": f"cd {scratch_dir} && sed -i '' 's/a b/c/' f.md"}, None),
        ("Bash", {"command": f"sed -i.bak 's/a/b/' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -Ei '' 's/a+/b/' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' -e '3s/a/b/' -e '5,$s|c|d|g' {scratch_dir}/f.md"},
         None),
        ("Bash", {"command": f"sed -i '' 's#x#y#; s#a b#c d#g' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' 's/a/b/;' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' 's/a/b/; w {on_main}/out' {scratch_dir}/f.md"},
         DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/; s/c/d/w {on_main}/out' {scratch_dir}/f.md"},
         DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/; 3d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' '62,151d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' '$d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' '62,151d' {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' -e '/^import a$/d' -e 's|^B = .*|C|' {scratch_dir}/f.md"},
         None),
        ("Bash", {"command": f"sed -i '' '/a\\/b/,/c/d; /d/,$s/a/b/' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' '/x/d' {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/d; /y/w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/e touch {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/s/a/b/w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/[/]w {on_main}/d' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '/x/{{d;w {on_main}/out\n}}' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '3dw {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '3d; w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/; s/c/d/e' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/; s/c/d/' {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"ln -s ../../x/a.md {scratch_dir}/a.md"}, None),
        ("Bash", {"command": f"ln -sf {on_main}/README.md {scratch_dir}/r.md"}, None),
        ("Bash", {"command": f"ln -s {scratch_dir}/a.md {on_main}/a.md"}, DENY),
        ("Bash", {"command": f"ln -s {scratch_dir}/a.md"}, DENY),
        ("Bash", {"command": f"ln -s ../x/a.md ../x/b.md {scratch_dir}/d"}, None),
        ("Bash", {"command": f"rsync -a {on_main}/README.md {scratch_dir}/copy/"}, None),
        ("Bash", {"command": f"rsync -aL --files-from={scratch_dir}/list {on_main}/ {scratch_dir}/base/"},
         None),
        ("Bash", {"command": f"rsync -a --exclude .git --exclude out {on_main}/ {scratch_dir}/base/"},
         None),
        ("Bash", {"command": f"rsync -a -- {on_main}/README.md {scratch_dir}/copy/"}, None),
        ("Bash", {"command": f"rsync -a {scratch_dir}/f.md {on_main}/f.md"}, DENY),
        ("Bash", {"command": f"rsync -a {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"rsync -a {on_main}/README.md $OUT"}, DENY),
        ("Bash", {"command": f"rsync -a {on_main}/README.md {scratch_dir}/copy/ --timeout 5"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && rsync -a f.md {on_main}/f.md --timeout 5"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && rsync -a f.md localhost:{on_main}/f.md"}, DENY),
        ("Bash", {"command": f"rsync -a --remove-source-files {on_main}/README.md {scratch_dir}/copy/"},
         DENY),
        ("Bash", {"command": f"rsync -a --log-file={on_main}/log {on_main}/README.md {scratch_dir}/copy/"},
         DENY),
        ("Bash", {"command": f"rsync -a --backup-dir {on_main}/b {on_main}/README.md {scratch_dir}/copy/"},
         DENY),
        ("Bash", {"command": f"rsync -a -T {on_main}/tmp {on_main}/README.md {scratch_dir}/copy/"}, DENY),
        ("Bash", {"command": f"rsync -a -e 'sh -c x' {on_main}/README.md {scratch_dir}/copy/"}, DENY),
        ("Bash", {"command": f"rsync -aK {on_main}/README.md {scratch_dir}/copy/"}, DENY),
        ("Bash", {"command": f"rsync -a --link-dest={on_main}/ {on_main}/ {scratch_dir}/copy/"}, DENY),
        ("Bash", {"command": f"ln {on_main}/tracked.log {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"ln -Ssuffix {on_main}/tracked.log {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"ln {on_main}/tracked.log {scratch_dir}/c && echo x >> {scratch_dir}/c"},
         DENY),
        ("Bash", {"command": f"ln -sf {on_main}/tracked.log {scratch_dir}/c"}, None),
        ("Bash", {"command": f"ln {scratch_dir}/one {scratch_dir}/c"}, None),
        ("Bash", {"command": f"cp -l {on_main}/tracked.log {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"cp -al {on_main} {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"cp --link {on_main}/tracked.log {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"cp --li {on_main}/tracked.log {scratch_dir}/c"}, DENY),
        ("Bash", {"command": f"cp -L {on_main}/tracked.log {scratch_dir}/c"}, None),
        ("Bash", {"command": f"echo x >> {scratch_dir}/two"}, DENY),
        ("Bash", {"command": f"echo x >> {scratch_dir}/one"}, None),
        ("Bash", {"command": f"cp {scratch_dir}/one {scratch_dir}/two"}, DENY),
        ("Bash", {"command": f"chmod 600 {scratch_dir}/two"}, DENY),
        ("Bash", {"command": f"chmod 600 {elsewhere}/two"}, DENY),
        ("Bash", {"command": f"rm {scratch_dir}/two"}, None),
        ("Bash", {"command": f"rm {elsewhere}/two"}, None),
        ("Bash", {"command": f"cd {elsewhere} && truncate -s 0 {elsewhere}/two"}, DENY),
        ("Bash", {"command": f"cd {elsewhere} && truncate -s 0 {elsewhere}/new"}, None),
        ("Bash", {"command": f"xh GET https://h/x -o {elsewhere}/two"}, DENY),
        ("Bash", {"command": f"xh GET https://h/x -o {elsewhere}/new"}, None),
        ("Edit", {"file_path": f"{scratch_dir}/two"}, DENY),
        ("Edit", {"file_path": f"{elsewhere}/two"}, DENY),
        ("Edit", {"file_path": f"{scratch_dir}/one"}, None),
        ("Bash", {"command": f"rsync -a {on_main}/README.md {scratch_dir}/*"}, DENY),
        ("Bash", {"command": f"rsync -a {on_main}/README.md {scratch_dir}/z?"}, DENY),
        ("Bash", {"command": f"rsync -a {on_main}/README.md {scratch_dir}/[z]z"}, DENY),
        ("Bash", {"command": f"RSYNC_PARTIAL_DIR={on_main}/p rsync -aP {on_main}/README.md {scratch_dir}/copy/"},
         DENY),
        ("Bash", {"command": f"sed -i '' 3s/a/b/ {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '3s/a/b/w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '3d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' '/x/s/a/b/' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i 's/a/b/' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -Ei 's/a+/b/' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i -e 's/a/b/' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/' {scratch_dir}/f.md {on_main}/README.md"},
         DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/w {on_main}/out' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' 's/a/b/e' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '' '1d' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"sed -i '' -f {scratch_dir}/s.sed {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed -i '/x/' 's/a/b/' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"sed --in-place=../x 's/a/b/' {scratch_dir}/f.md"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && sed -i '' 's/a/b/' ../f.md"}, DENY),
        ("Bash", {"command": "git commit -m x"}, DENY),
        ("Bash", {"command": f"git -C {on_main} stash"}, DENY),
        ("Bash", {"command": f"git -C {scratch_dir} init -q"}, None),
        # A worktree's .git is a file that names the repo its commits land in.
        ("Bash", {"command": f"git -C {linked} commit -m x"}, DENY),
        ("Bash", {"command": f"cd {linked} && git --no-pager log"}, None),
        ("Bash", {"command": f"git clone https://example.com/r.git {scratch_dir}/r"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && git clone https://example.com/r.git"},
         None),
        ("Bash", {"command": f"git clone https://example.com/r.git {root}/r"}, DENY),
        # A relative path counts from the directory the command reached.
        ("Bash", {"command": f"cd {scratch_dir}/d && git archive HEAD | tar -x -C ."}, None),
        ("Bash", {"command": f"cd {scratch_dir} && mkdir -p d && touch d/x && cp d/x d/y"},
         None),
        ("Bash", {"command": f"cd {scratch_dir} && echo x > out"}, None),
        ("Bash", {"command": f"cd {scratch_dir}; echo x > out"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && cat > out <<'EOF'\nx\nEOF"}, None),
        ("Bash", {"command": "echo x > out"}, DENY),
        ("Bash", {"command": f"echo x > out && cd {scratch_dir}"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && echo x > {on_main}/out"}, DENY),
        ("Bash", {"command": f"cd $(echo {scratch_dir}) && echo x > out"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} | echo x > out"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} > out"}, DENY),
        ("Bash", {"command": "touch x"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a.txt b.txt"}, DENY),
        ("Bash", {"command": f"cp a.txt {scratch_dir}/d/"}, None),
        ("Bash", {"command": f"cp -t {scratch_dir}/d {scratch_dir}/a"}, None),
        ("Bash", {"command": f"cp -t {scratch_dir}/d {on_main}/a"}, DENY),
        ("Bash", {"command": f"cp -t{on_main} {scratch_dir}/a"}, DENY),
        ("Bash", {"command": f"cp --target={on_main} {scratch_dir}/a"}, DENY),
        ("Bash", {"command": f"cp -r {on_main}/d {scratch_dir}/d"}, None),
        ("Bash", {"command": f"cp {scratch_dir}/a {on_main}/x"}, DENY),
        ("Bash", {"command": f"cp -t {on_main} {scratch_dir}/a"}, DENY),
        ("Bash", {"command": f"cp -rt {on_main} {scratch_dir}/a"}, DENY),
        ("Bash", {"command": f"cp --target-directory={on_main} {scratch_dir}/a"}, DENY),
        ("Bash", {"command": f"cp -- {scratch_dir}/a -x"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a {on_main}/x -S {scratch_dir}/z"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a {on_main}/x --suffix {scratch_dir}/z"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a {scratch_dir}/x -S {on_main}/z"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a {scratch_dir}/x -S {scratch_dir}/z"}, None),
        ("Bash", {"command": f"cp -S .bak {on_main}/a {scratch_dir}/x"}, None),
        ("Bash", {"command": "cp /dev/null /dev/null"}, None),
        ("Bash", {"command": f"cp {on_main}/a /dev/null"}, None),
        ("Bash", {"command": f"for i in 1 2; do cp {on_main}/a /dev/null; done"}, None),
        ("Bash", {"command": f"cp /dev/null {on_main}/a"}, DENY),
        ("Bash", {"command": f"cp -t {on_main} /dev/null"}, DENY),
        ("Bash", {"command": f"cp -t{on_main} /dev/null"}, DENY),
        ("Bash", {"command": f"cp {scratch_dir}/a {on_main}/x -S /dev/null"}, DENY),
        ("Bash", {"command": "cp $ARGS /dev/null"}, DENY),
        ("Bash", {"command": "cp * /dev/null"}, DENY),
        ("Bash", {"command": f"cp -l {on_main}/a /dev/null"}, DENY),
        ("Bash", {"command": f"cp {on_main}/a /dev/null && cp {on_main}/a {on_main}/b"}, DENY),
        ("Bash", {"command": f"cp {on_main}/a /dev/null > {on_main}/b"}, DENY),
        ("Bash", {"command": f"mv {on_main}/a /dev/null"}, DENY),
        ("Bash", {"command": f"mv {on_main}/README.md {scratch_dir}/r"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && touch ../x"}, DENY),
        # An rm outside every repo passes, unless its path may reach into one.
        ("Bash", {"command": f"rm {not_repo}/x.txt"}, None),
        # A mode or owner change names no content: the mode is not a path, and like
        # an rm it passes in scratch or outside every repo.
        ("Bash", {"command": f"chmod +x {scratch_dir}/x.sh"}, None),
        ("Bash", {"command": f"chmod 755 {scratch_dir}/x.sh"}, None),
        ("Bash", {"command": f"chmod -R u+x {scratch_dir}/d"}, None),
        ("Bash", {"command": f"chmod --reference={scratch_dir}/a {scratch_dir}/b"}, None),
        ("Bash", {"command": f"chown u:g {scratch_dir}/x.sh"}, None),
        ("Bash", {"command": f"chmod +x {not_repo}/x.txt"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && chmod +x x.sh"}, None),
        ("Bash", {"command": f"chmod +x {on_main}/x.sh"}, DENY),
        ("Bash", {"command": "chmod +x x.sh"}, DENY),
        ("Bash", {"command": f"chmod +x {scratch_dir}/a {on_main}/b"}, DENY),
        ("Bash", {"command": f"chmod -R +x {root}"}, DENY),
        ("Bash", {"command": f"chmod +x {scratch_dir}/$X"}, DENY),
        ("Bash", {"command": "chmod +x"}, DENY),
        ("Bash", {"command": f"cd {not_repo} && rm -f x.txt"}, None),
        ("Bash", {"command": f"rm -f {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"rm -rf {root}"}, DENY),
        ("Bash", {"command": f"rm {not_repo}/*.txt"}, DENY),
        ("Bash", {"command": f"rm {not_repo}/$X"}, DENY),
        ("Bash", {"command": f"touch {not_repo}/x.txt"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && touch $X"}, DENY),
        # A run-time word under a scratch root can carry `..` back out of it.
        ("Bash", {"command": f"touch {scratch_dir}/$X"}, DENY),
        ("Bash", {"command": f"rm {scratch_dir}/$X"}, DENY),
        ("Bash", {"command": f"cp a.txt {scratch_dir}/$X"}, DENY),
        ("Bash", {"command": f"echo x > {scratch_dir}/$X"}, DENY),
        ("Bash", {"command": f"git -C {on_main} archive -o {scratch_dir}/$X.tar HEAD"},
         DENY),
        ("Bash", {"command": f"tar -x -C {scratch_dir}/$D"}, DENY),
        ("Bash", {"command": f"unzip a.zip -d {scratch_dir}/$D"}, DENY),
        ("Bash", {"command": f"unzip a.zip -d {on_main}"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && unzip a.zip -d d"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && touch {{{on_main}/x,a}}"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && mv {on_main}/README.md ."}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && tar -x -C d -C ../.."}, DENY),
        ("Bash", {"command": f"(cd {scratch_dir}) && touch x"}, DENY),
        # A `cd` that may run in a process of its own leaves the directory unknown.
        ("Bash", {"command": f"cd {scratch_dir} && git init -q"}, None),
        ("Bash", {"command": f"(cd {scratch_dir}) && git commit -m x"}, DENY),
        ("Bash", {"command": f"echo $(cd {scratch_dir}) && git commit -m x"}, DENY),
        ("Bash", {"command": f"echo `cd {scratch_dir}` && git commit -m x"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} | cat && git commit -m x"}, DENY),
        ("Bash", {"command": f"cat x | cd {scratch_dir} && git commit -m x"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} & git commit -m x"}, DENY),
        ("Bash", {"command": f"{{ cd {scratch_dir}; }} | cat; git commit -m x"}, DENY),
        ("Bash", {"command": f"if cd {scratch_dir}; then true; fi | cat; git commit -m x"},
         DENY),
        ("Bash", {"command": f"bash -c 'cd {scratch_dir}' && git commit -m x"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && ls | wc -l && git init -q"}, None),
        ("Bash", {"command": f"pushd {scratch_dir} && git init -q"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && pushd {on_main} && git commit -m x"},
         DENY),
        ("Bash", {"command": f"pushd {scratch_dir} && popd && git commit -m x"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && pushd +1 && git commit -m x"}, DENY),
        ("Bash", {"command": f"rm -rf {on_main}/README.md \\`"}, DENY),
        ("Bash", {"command": f"git clone --depth 1 -b v1 https://example.com/r.git "
                             f"{scratch_dir}/r2"}, None),
        ("Bash", {"command": f"/bin/cp a {on_main}/x"}, DENY),
        ("Bash", {"command": f"/usr/bin/sed -i '' s/a/b/ {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"uv run sed -i '' s/a/b/ {on_main}/README.md"}, DENY),
        ("Bash", {"command": f"uv run --with x cp a {on_main}/x"}, DENY),
        ("Bash", {"command": f"uv run -q uv run touch {on_main}/x"}, DENY),
        ("Bash", {"command": f"uv run cd {scratch_dir} && touch x"}, DENY),
        ("Bash", {"command": f"env cd {scratch_dir}; touch x"}, DENY),
        ("Bash", {"command": f"patch {scratch_dir}/f.md {scratch_dir}/p.diff"}, None),
        ("Bash", {"command": f"patch {scratch_dir}/f.md {scratch_dir}/multi.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && patch f.md multi.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && xargs patch f.md mixed.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && echo {on_main}/README.md "
                             "| xargs sed -i '' s/a/b/"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && echo f.md | xargs cat"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && patch f.md mixed.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && patch f.md indent.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && patch f.md p.diff"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && patch --out={on_main}/README.md f.md p.diff"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && patch -b -B {on_main}/x- f.md p.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && patch -g 1 {on_main}/README.md p.diff"}, DENY),
        ("Bash", {"command": f"patch -p1 -o {scratch_dir}/out.md -i {scratch_dir}/p.diff "
                             f"{on_main}/README.md"}, None),
        ("Bash", {"command": f"patch {on_main}/README.md {scratch_dir}/p.diff"}, DENY),
        ("Bash", {"command": f"patch -p1 < {scratch_dir}/p.diff"}, DENY),
        ("Bash", {"command": f"patch -d {scratch_dir} -p1 -i {scratch_dir}/p.diff"}, DENY),
        ("Bash", {"command": f"patch -r {on_main}/x.rej {scratch_dir}/f.md "
                             f"{scratch_dir}/p.diff"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env -C {on_main} sed -i '' s/a/b/ README.md"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env -C {on_main} -S 'sed -i s/a/b/ README.md'"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && caffeinate -i env -C {on_main} "
                             "-S 'sed -i s/a/b/ README.md'"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && GOFLAGS=-v env -C {on_main} go mod tidy"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env --chdir={on_main} touch README.md"},
         DENY),
        ("Bash", {"command": f"env -C {scratch_dir} sed -i '' 's/a b/c/' f.md"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && env -iC {on_main} sed -i '' s/a/b/ README.md"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env -iC{on_main} sed -i '' s/a/b/ README.md"},
         DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env -S '-C{on_main} touch README.md'"}, DENY),
        ("Bash", {"command": f"cd {scratch_dir} && env -i -S '-C {on_main} touch README.md'"},
         DENY),
        ("Bash", {"command": f"env -iC{scratch_dir} sed -i '' 's/a b/c/' f.md"}, None),
        ("Bash", {"command": f"cd {scratch_dir} && uv run --directory {on_main} "
                             "sed -i '' s/a/b/ README.md"}, DENY),
        ("Bash", {"command": f"cd {on_main} && uv --directory {scratch_dir} run "
                             "sed -i '' 's/a b/c/' f.md"}, None),
        ("Bash", {"command": f"uv --color never run sed -i '' s/a/b/ {on_main}/README.md"},
         DENY),
        ("Bash", {"command": f"uv run sed -i '' 's/a b/c/' {scratch_dir}/f.md"}, None),
        ("Bash", {"command": f"uv run python3 {not_repo}/tool.py"}, None),
        ("Bash", {"command": f"{not_repo}/tool.sh"}, None),
        ("Edit", {"file_path": f"{on_main}/README.md"}, DENY),
        ("Write", {"file_path": f"{on_main}/sub/new.py"}, DENY),
        ("Write", {"file_path": f"{on_main}/ignored/new.txt"}, None),
        ("Edit", {"file_path": f"{on_main}/build.log"}, None),
        ("Edit", {"file_path": f"{on_main}/tracked.log"}, DENY),
        ("Edit", {"file_path": f"{on_main}/.gitignore"}, DENY),
        ("Write", {"file_path": f"{on_main}/.claude/settings.local.json"}, DENY),
        ("Edit", {"file_path": f"{on_main}/.git/config"}, DENY),
        ("Bash", {"command": f"rm -f {on_main}/build.log"}, None),
        ("Bash", {"command": f"rm -f {on_main}/tracked.log"}, DENY),
        ("Bash", {"command": f"echo x > {on_main}/build.log"}, DENY),
        ("Write", {"file_path": f"{scratch_dir}/note.md"}, None),
        ("Write", {"file_path": f"{not_repo}/note.md"}, None),
        ("EnterWorktree", {}, DENY),
        # A history rewrite changes the repo it runs in, whoever else asks about it.
        ("Bash", {"command": "git rebase main"}, DENY),
        ("Bash", {"command": "git rebase -i HEAD~3"}, DENY),
        ("Bash", {"command": f"git -C {on_main} reset --hard HEAD~1"}, DENY),
        ("Bash", {"command": "git pull --rebase"}, DENY),
        ("Bash", {"command": "git filter-repo --path x"}, DENY),
        # A push changes only the remote, which the gate leaves to the hook that guards it.
        ("Bash", {"command": "git push origin main"}, None),
        # A remote write that also saves a file where it runs is held like any download.
        ("Bash", {"command": "curl -X POST https://example.com/x -d a"}, None),
        ("Bash", {"command": "curl -X POST https://example.com/x -d a -sSo resp.json"}, DENY),
        ("Bash", {"command": "curl -X POST https://example.com/x -d a -sD h.txt"}, DENY),
        ("Bash", {"command": "xh POST https://example.com/x a=1 -do out"}, DENY),
    ]
    try:
        for tool, tool_input, expected in gate_cases:
            check(f"gate {tool} {tool_input}", kind(decide_call(tool, tool_input, False, on_main)),
                  expected)
        check("gate EnterWorktree, gate open",
              kind(decide_call("EnterWorktree", {}, True, on_main)), None)
        check("gate a rebase, gate open",
              kind(decide_call("Bash", {"command": "git rebase main"}, True, on_main)), None)
    finally:
        GATE_SCRATCH_ROOTS, REPO_ROOTS = saved_roots

    # Each config state. A missing file guards every git work tree, wherever it sits, and
    # counts only the harness's own folders as scratch.
    in_repo = {"file_path": os.path.join(on_main, "README.md")}
    outside = os.path.join(not_repo, "x.txt")
    for label, expected_repo, expected_cache in (("valid", None, None),
                                                 ("missing", DENY, DENY)):
        config = start(configs[label])
        check(f"{label} config: a repo outside the roots",
              kind(decide({"tool_name": "Edit", "tool_input": in_repo}, config, False)),
              expected_repo)
        check(f"{label} config: a write under ~/.cache", kind(decide(
            {"tool_name": "Bash", "tool_input": {"command": "touch ~/.cache/x"}, "cwd": "/"},
            config, False)), expected_cache)
        check(f"{label} config: the harness's own scratch", kind(decide(
            {"tool_name": "Bash", "tool_input": {"command": "touch /tmp/claude/x"}, "cwd": "/"},
            config, False)), None)
        check(f"{label} config: a write outside every repo, gate open", kind(decide(
            {"tool_name": "Bash", "tool_input": {"command": f"touch {outside}"}}, config, True)),
            None)
    config = start(configs["missing"])
    message = (session_start_output(config, configs["missing"]) or {}).get("systemMessage", "")
    check("missing config: a warning at session start",
          message.startswith(f"⚠️ {skill_name(__file__)}: no config at "), True)
    check("valid config: no warning at session start",
          session_start_output(start(configs["valid"]), configs["valid"]), None)
    for label, why in (("unparsed", "does not parse"), ("wrong type", "not a list of strings"),
                       ("broken extension", "SyntaxError")):
        config = start(configs[label])
        for tool, tool_input in (("Bash", {"command": "ls"}), ("Write", {"file_path": outside}),
                                 ("EnterWorktree", {})):
            got = hook_output({"tool_name": tool, "tool_input": tool_input}, config) or {}
            output = got.get("hookSpecificOutput", {})
            reason = output.get("permissionDecisionReason", "")
            check(f"{label} config: {tool} denied, naming why",
                  (output.get("permissionDecision"), why in reason,
                   configs[label] in reason), (DENY, True, True))
        check(f"{label} config: Read left alone",
              hook_output({"tool_name": "Read", "tool_input": {"file_path": "/x"}}, config), None)
        check(f"{label} config: no warning at session start",
              session_start_output(config, configs[label]), None)
    config = start(configs["off"])
    check("switched off: a repo write passes", decide(
        {"tool_name": "Edit", "tool_input": in_repo}, config, False), None)
    start(configs["valid"])
    print(f"\n{total - failures}/{total} passed")
    return failures == 0



if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if not decide_cli(sys.argv[1:], decide_command):
        main()
