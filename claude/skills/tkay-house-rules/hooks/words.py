#!/usr/bin/env python3
"""PreToolUse hook on Bash, Edit, Write, NotebookEdit and every MCP tool: asks before a call
that needs the user's words for that one call, in every state of the session.

That is a command that changes state outside every repo the user decides on - a remote, a
registry, a live cluster, the kube context, processes found by name, an HTTP write to a
host that is not loopback - as the command parser lists those changes; a history rewrite
below HEAD; a change to a .env file; a script or a `python -m` module whose text holds one
of those commands, once per run; a chat message outside an alert thread, and a chat canvas
or channel created or changed; and an MCP tool that moves an MR or its review threads. A
push is not among them: the user runs it, and the guards hook denies it.

It only asks, never denies a call on its own rows, and never changes a call's input. A
workplace adds rows through the extension its config names: OUTSIDE_ASKS in the command
parser's tables, and here MCP_READ_PREFIXES, names of MCP tools that only read, and
MCP_ASKS, {tool: reason(server, tool_input)} for an MCP tool that needs the user's words.
An extension or a config that fails to load denies every call this hook guards, as does a
crash.

Config, `~/.config/<skill>.json`: `hooks.words` switches it off; `alert_channels` lists the
chat channels whose threads take the alert TL;DR and its pickup reaction without asking;
`workplace_extension` names the extension file. With no file, it runs on the generic rows.

`words.py --selftest` runs its cases; `--decide [--open] <command>` prints what it decides
for one Bash command.
"""

import os
import re
import sys

import command_parser
from command_parser import (
    CHDIR_PROGRAMS, ENV_ASSIGN_RE, OUTSIDE_ASKS, PYTHON_RE, READ_ONLY_SCRIPTS, Outside,
    cd_sticks, cd_target, changes_file, command_lines, effects_outside_repos, env_chdir,
    git_subcommand_args, has_flag, help_only, invocations, parse_line, positionals,
    program_of, python_run, python_script, resolved_dir, shell_body, split_prefix,
    strip_prefix, url_is_loopback, uv_here, uv_run_command, uv_run_invocations,
    uv_run_options, uv_run_tail, uv_runs, uv_runs_module, uv_short_flags, uv_subcommand,
    UV_GLOBAL_VALUE_FLAGS, with_assigned_path, xargs_rest,
)
from hook_support import (
    ASK, DENY, ON_WORDS, PATH_FIELD, ConfigError, config_path, decide_cli, load_config,
    output, run_hook, strictest,
)

HOOK = "words"
HOOK_DIR = os.path.dirname(os.path.realpath(__file__))

REWRITE_REASON = ("rewrites commits below HEAD: run it only when the user's message allowed "
                  "this rewrite in words, with their answer to one ❓ on whether it may reword, "
                  "squash and split; otherwise print it as `! <command>`")
CONTEXT_SETTER_REASON = ("sets the current context or namespace, which every command that "
                         "relies on it then hits; it never replaces --context and -n")
RUNTIME_VERB_REASON = ("verb is built at run time, so the hook cannot tell a read from a "
                       "write to live cluster state")
MR_MOVE_REASON = ("opens, closes, merges or approves an MR/PR, writes to its branch, or posts "
                  f"to, resolves or reopens its review threads: {ON_WORDS}")
API_WRITE_REASON = f"writes to GitLab or GitHub through its API on the user's behalf: {ON_WORDS}"
ENV_WRITE_REASON = ("changes a .env file: git keeps no copy of an ignored one, so an "
                    "overwrite is permanent, and the managed Edit deny covers only the "
                    f"session's own directory: {ON_WORDS}")


def outside_reason(effect, detail):
    """The ask for one change an invocation makes outside every repo."""
    reasons = {
        Outside.PUSH_IMAGE: "pushes an image to a registry, where a moved tag reaches every "
                            "deployment that pulls it",
        Outside.REMOTE_TAG: "creates a tag or release on the remote, which can start its "
                            "release pipeline",
        Outside.PUBLISHING_SCRIPT: "runs a script that pushes images and moves shared "
                                   "registry tags",
        Outside.KILL_BY_NAME: "kills every process its name, pattern or file matches, other "
                              "sessions' included",
        Outside.HTTP_WRITE: f"an HTTP write to {detail} changes state on a remote server",
        Outside.CONTEXT_SWITCH: CONTEXT_SETTER_REASON,
        Outside.RUNTIME_VERB: f"{detail} {RUNTIME_VERB_REASON}",
        Outside.KUBECTL_WRITE: f"kubectl {detail} writes live cluster state",
        Outside.POD_WRITE: f"kubectl {detail} changes what runs or is stored inside a pod",
        Outside.HELM_FORCE_CONFLICTS: f"helm {detail} --force-conflicts takes field ownership "
                                      "from every other manager",
        Outside.HELM_RELEASE_MOVE: f"helm {detail} deletes or rewinds a live release",
        Outside.HELM_DEPLOY: f"helm {detail} changes what runs on the cluster",
        Outside.HELM_REUSE_VALUES: "--reuse-values keeps the old chart's defaults and the "
                                   "previous values, dropping the new chart's defaults",
        Outside.HELM_RESET_THEN_REUSE_VALUES: "--reset-then-reuse-values carries the previous "
                                              "values onto the new chart",
        Outside.HELMFILE_WRITE: f"helmfile {detail} changes what runs on the cluster",
        Outside.EXTENSION_ASK: detail,
    }
    if effect == Outside.MR_MOVE:
        return MR_MOVE_REASON
    if effect == Outside.API_WRITE:
        return API_WRITE_REASON
    return f"{reasons[effect]}: {ON_WORDS}"


# ----- history rewrites -------------------------------------------------------------------

# A rewrite below HEAD changes commits the user has already read; amending HEAD is free, and
# so is finishing or abandoning a rebase already begun, which the words that started it cover.
REBASE_CONTINUATIONS = {"--continue", "--abort", "--quit", "--skip"}
RESET_MODES = {"--soft", "--mixed", "--hard", "--merge", "--keep"}
# What a reset target looks like when it is a commit and not a path: a ref with a ~ or ^
# step, a reflog entry, a bare HEAD or a SHA.
REF_LIKE_RE = re.compile(r"^(?:HEAD|ORIG_HEAD|FETCH_HEAD|@)(?:[~^].*|@\{.*\})?$"
                         r"|^[0-9a-f]{7,40}$|^.+[~^]\d*$|^.+@\{.*\}$")


def rewrites_history(prog, args):
    """True for a git command that rewrites commits below HEAD: a rebase in any form, a
    pull that rebases, a reset that moves the branch back, a history filter."""
    if prog != "git":
        return False
    rest = git_subcommand_args(args)
    if not rest:
        return False
    sub, rest = rest[0], rest[1:]
    if sub == "rebase":
        return not any(a in REBASE_CONTINUATIONS for a in rest)
    if sub == "pull":
        return has_flag(rest, "-r", "--rebase") or any(a.startswith("--rebase=") for a in rest)
    if sub in ("filter-branch", "filter-repo"):
        return True
    if sub == "reset":
        before_paths = rest[:rest.index("--")] if "--" in rest else rest
        if any(a in RESET_MODES for a in before_paths):
            return True
        pos = positionals(before_paths)
        return "--" not in rest and bool(pos) and REF_LIKE_RE.match(pos[0]) is not None
    return False


def invocation_decisions(prog, args):
    """The asks for one program invocation, in the order the reasons are read."""
    if help_only(prog, args):
        return []
    out = [(ASK, REWRITE_REASON)] if rewrites_history(prog, args) else []
    # A push is the guards hook's to deny, never this one's to ask about.
    out.extend((ASK, outside_reason(effect, detail))
               for effect, detail in effects_outside_repos(prog, args)
               if effect != Outside.PUSH_BRANCH)
    return out


# ----- .env files -------------------------------------------------------------------------

def env_file(path):
    """True when path names a .env file: `.env` itself or `.env.<anything>`."""
    name = os.path.basename(path.rstrip("/"))
    return name == ".env" or name.startswith(".env.")


# ----- scripts ----------------------------------------------------------------------------

# What a script's text can hold that needs the user's words when typed as a command. Plain
# text over any language: the separator also covers a Python or JSON argument list.
WORD_SEP = r"""[\s"',\[\]]+"""
SCRIPT_WORDS_RES = (
    re.compile(rf"\bhelm{WORD_SEP}(?:install|upgrade|uninstall|delete|del|rollback)(?![\w-])"),
    re.compile(r"\bhelmfile\b.*\b(?:apply|sync|destroy|delete)\b"),
    re.compile(rf"\bkubectl\b.*?{WORD_SEP}(?:apply|delete|create|patch|scale|edit|replace"
               rf"|label|annotate|taint|cordon|uncordon|drain|evict|expose|autoscale|exec"
               rf"|attach|cp|rollout{WORD_SEP}(?:restart|undo))(?![\w-])"),
    re.compile(rf"\bgit{WORD_SEP}push\b"),
    re.compile(rf"\bgit{WORD_SEP}(?:rebase(?!{WORD_SEP}--(?:continue|abort|quit|skip))"
               rf"|pull{WORD_SEP}(?:-r|--rebase)|filter-(?:branch|repo)"
               rf"|reset{WORD_SEP}--(?:soft|mixed|hard|merge|keep))\b"),
    re.compile(rf"\b(?:docker|podman|buildah){WORD_SEP}push\b|\bbuildx\b.*--push\b"),
    re.compile(rf"\bglab{WORD_SEP}(?:release{WORD_SEP}create"
               rf"|mr{WORD_SEP}(?:create|merge|approve|note))\b"),
    re.compile(rf"\bgh{WORD_SEP}pr{WORD_SEP}(?:create|merge|review|comment)\b"),
)
SCRIPT_HTTP_WRITE_RES = (
    re.compile(r"(?:-X|--request)[\s=]*['\"]?(?:POST|PUT|PATCH|DELETE)\b"),
    re.compile(rf"\b(?:xh|http|https){WORD_SEP}(?:POST|PUT|PATCH|DELETE)\b"),
    re.compile(r"\bcurl\b.*\s(?:-d|--data(?:-raw|-binary|-urlencode)?|--json|-F|--form)\b"),
    re.compile(r"--post-data\b|--method[\s=]+['\"]?(?:POST|PUT|PATCH|DELETE)\b"),
    re.compile(r"\b(?:requests|httpx|session|client)\.(?:post|put|patch|delete)\("),
    # A field, a form or a body makes gh and glab api send a POST unless the line says GET.
    re.compile(r"\b(?:gh|glab)\s+api\b(?!.*(?:-X|--method)[\s=]*['\"]?GET\b)"
               r".*\s(?:-[fF]|--(?:raw-)?field|--form|--input)\b"),
)
LOOPBACK_IN_TEXT_RE = re.compile(r"\b(?:localhost|127\.\d+\.\d+\.\d+)\b|\[::1\]")
URL_IN_TEXT_RE = re.compile(r"[A-Za-z][\w+.-]*://[^\s'\"]+")
SCRIPT_SCAN_LIMIT = 2 * 1024 * 1024
# Where a staged copy of a hook sits while it is tested: the harness's scratch and the user
# cache folder.
CLI_COPY_ROOTS = tuple(os.path.realpath(os.path.expanduser(p)) + "/"
                       for p in ("/private/tmp/claude", "~/.cache"))
# The environment variables the scans read, followed through export and unset.
TRACKED_ENV = ("PYTHONPATH", "UV_PYTHON")
# The options of `uv python find` that take a value, besides uv's global ones.
UV_PYTHON_FIND_VALUE_FLAGS = ("--script", "--python-downloads-json-url")


def script_of(words):
    """The script file an invocation runs, as typed, or None when it runs no script file."""
    words = strip_prefix(words)
    if not words:
        return None
    prog, args = program_of(words), words[1:]
    if prog in ("bash", "sh", "zsh", "dash"):
        if shell_body(args) is not None:
            return None
        pos = positionals(args)
        return pos[0] if pos else None
    if PYTHON_RE.fullmatch(prog):
        return python_script(args)
    if prog == "uv" and uv_runs(args):
        tail = uv_run_tail(args)
        if tail and tail[0].endswith(".py"):
            return tail[0]
        return script_of(tail) if tail else None
    return words[0] if "/" in words[0] else None


def module_of(words):
    """The module a Python invocation runs with -m, with the letters among I, P and E given
    before it, or None."""
    words = strip_prefix(words)
    if not words:
        return None
    prog, args = program_of(words), words[1:]
    if PYTHON_RE.fullmatch(prog):
        run = python_run(args)
        return run[1:] if run and run[0] == "module" else None
    if prog == "uv" and uv_runs(args):
        tail = uv_run_tail(args)
        if tail and uv_runs_module(args):
            return tail[0], frozenset()
        return module_of(tail) if tail else None
    return None


def prefix_assignments(segment):
    """The NAME=value words ahead of the program, through every `uv run` layer, in order."""
    found, words = split_prefix(segment)
    while words and program_of(words) == "uv" and uv_runs(words[1:]):
        prefix, words = split_prefix(uv_run_tail(words[1:]))
        found = found + prefix
    return [w for w in found if ENV_ASSIGN_RE.match(w)]


def env_value(name, segment, exported):
    """The value the program a segment runs sees for name: the last assignment ahead of it,
    else what an earlier segment exported, else None."""
    value = exported.get(name)
    for w in prefix_assignments(segment):
        if w.startswith(name + "="):
            value = w.split("=", 1)[1]
    return value


def track_exports(words, shell_vars, exported):
    """Follow a bare assignment, an export or an unset of a tracked name. True when the
    segment was one of them, which runs no program to scan."""
    if not words:
        return True
    prog = program_of(words)
    if prog not in ("export", "unset"):
        return False
    for w in words[1:]:
        name, _, value = w.partition("=")
        if name not in TRACKED_ENV:
            continue
        if prog == "unset":
            exported.pop(name, None)
            shell_vars.pop(name, None)
        elif "=" in w:
            exported[name] = value
        elif name in shell_vars:
            exported[name] = shell_vars[name]
    return True


def import_roots(here, segment, letters, exported):
    """The directories Python searches for a -m module before its own library, as
    (shown, path) pairs, path None when only the shell knows it: the working directory
    unless -I or -P, then each PYTHONPATH entry the program sees unless -I or -E."""
    roots = [] if letters & {"I", "P"} else [("", here)]
    value = None if letters & {"I", "E"} else env_value("PYTHONPATH", segment, exported)
    if value is not None:
        roots = roots[:1] + [(e, resolved_dir(here, e) if e else here)
                             for e in value.split(":")]
    return roots


def uv_interpreter_of(segment, exported):
    """The interpreter a uv or uvx command is given, which uv runs to query it: the value of
    -p or --python, the request `uv python find` names, else the UV_PYTHON the command sees,
    or None when none is given. The option wins over the environment, as it does in uv."""
    words = strip_prefix(segment)
    if not words or program_of(words) not in ("uv", "uvx"):
        return None
    args = words[1:]
    fallback = env_value("UV_PYTHON", segment, exported) or None
    if program_of(words) == "uvx":
        options = args
    elif uv_runs(args):
        options = uv_run_options(args)
    else:
        i = uv_subcommand(args)
        if i is None:
            return None
        if args[i] == "python" and args[i + 1:i + 2] == ["find"]:
            rest = args[i + 2:]
            k = 0
            while k < len(rest) and rest[k].startswith("-"):
                k += 2 if rest[k] in UV_GLOBAL_VALUE_FLAGS + UV_PYTHON_FIND_VALUE_FLAGS else 1
            if k < len(rest):
                return rest[k]
        options = args
    for i, a in enumerate(options):
        nxt = options[i + 1] if i + 1 < len(options) else ""
        if a.startswith("--python="):
            value = a.split("=", 1)[1]
        elif a == "--python":
            value = nxt
        # Only a word that starts with a dash is a bundle of short options.
        elif (a.startswith("-") and not a.startswith("--")
              and uv_short_flags(a)[0].endswith("p")):
            letters, next_word = uv_short_flags(a)
            value = nxt if next_word else a[len(letters) + 1:].lstrip("=")
        else:
            continue
        return value or None
    return fallback


def uv_interpreter_file(here, value):
    """The file uv runs to query the interpreter it is given: a directory's bin/python, the
    file itself for a path, or None for a version or a name uv looks up on PATH."""
    path = resolved_dir(here, value)
    if path is not None and os.path.isdir(path):
        return os.path.join(value, "bin", "python")
    return value if "/" in value else None


def module_files(name):
    """The files, relative to the working directory, that `python -m <name>` runs when the
    module is found there: each part of the name as a package's __init__.py or a module
    file - Python imports every parent before the last part - then a package's
    __main__.py."""
    parts = name.split(".")
    path = "/".join(parts)
    return (["/".join(parts[:k]) + "/__init__.py" for k in range(1, len(parts) + 1)]
            + ["/".join(parts[:k]) + ".py" for k in range(1, len(parts) + 1)]
            + [path + "/__main__.py"])


def listed(found):
    """The first lines a scan found, for a prompt's reason."""
    return "; ".join(found[:5]) + ("; ..." if len(found) > 5 else "")


def module_decisions(roots, name):
    """One ask when `python -m <name>` would load a file from one of the import roots whose
    text holds a command that needs words."""
    if "$" in name or "/" in name or "" in name.split(".") or not roots:
        return []
    if any(path is None for _, path in roots):
        return [(ASK, f"runs module {name} from a directory known only at run time, so the "
                      "file it loads from there could not be checked for commands that "
                      "change live or remote state")]
    found = [f"{os.path.join(shown, rel)}:{line}" for shown, path in roots
             for rel in module_files(name)
             for line in script_lines_needing_words(os.path.join(path, rel))]
    if not found:
        return []
    return [(ASK, f"runs module {name}, whose file on its import path holds commands "
                  f"that change live or remote state - {listed(found)}. One prompt covers "
                  "the whole run; no words needed")]


def script_lines_needing_words(path):
    """The lines of a script that hold a command needing the user's words, numbered."""
    try:
        with open(path, "rb") as f:
            data = f.read(SCRIPT_SCAN_LIMIT)
    except OSError:
        return []
    if b"\0" in data[:1024]:
        return []
    found = []
    for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
        # Loopback only when the line names no other URL: a loopback header beside a
        # remote target is still a remote write.
        loopback_only = (LOOPBACK_IN_TEXT_RE.search(line) is not None and all(
            url_is_loopback(u) for u in URL_IN_TEXT_RE.findall(line)))
        http_write = (any(r.search(line) for r in SCRIPT_HTTP_WRITE_RES)
                      and not loopback_only)
        if http_write or any(r.search(line) for r in SCRIPT_WORDS_RES):
            found.append(f"{number}: {line.strip()[:120]}")
    return found


# The hooks of this skill whose own CLI is a selftest or a --decide of one command.
DECIDING_HOOKS = {"words.py", "guards.py", "scratch_paths.py"}


def runs_own_cli(words, script, takes_a_command):
    """True when Python runs the script with a hook's own CLI: --selftest, --decide with an
    optional --open and one command, or - for a read-only script - one command alone."""
    if not PYTHON_RE.fullmatch(program_of(words)):
        return False
    tail = words[words.index(script) + 1:] if script in words else []
    if tail == ["--selftest"]:
        return True
    bare = tail[:1] != ["--decide"]
    tail = tail if bare else tail[1:]
    if tail[:1] == ["--open"]:
        tail = tail[1:]
    return (not bare or takes_a_command) and len(tail) == 1 and not tail[0].startswith("-")


def unscanned(path, words, script):
    """True for a script that holds no command of its own to scan: this hook, a script the
    extension declares read-only, or a deciding hook's own CLI, or a read-only script's,
    run from this hook's folder or a staged copy of one. A hook's selftest holds every
    pattern the scan looks for, so scanning it would ask on every run."""
    real = os.path.realpath(path)
    if real == os.path.realpath(__file__) or real in READ_ONLY_SCRIPTS:
        return True
    name = os.path.basename(real)
    read_only = name in {os.path.basename(p) for p in READ_ONLY_SCRIPTS}
    if name not in DECIDING_HOOKS and not read_only:
        return False
    if not runs_own_cli(words, script, read_only):
        return False
    return (os.path.realpath(os.path.dirname(os.path.abspath(path))) == HOOK_DIR
            or real.startswith(CLI_COPY_ROOTS))


def script_file_decisions(here, words, script):
    """One ask when a file the segment runs holds a command that needs words."""
    path = resolved_dir(here, script)
    if here is None and path is None and "$" not in script:
        return [(ASK, f"runs {script} from a directory known only at run time, so its text "
                      "could not be checked for commands that change live or remote state")]
    if path is None or unscanned(path, words, script):
        return []
    found = script_lines_needing_words(path)
    if not found:
        return []
    return [(ASK, f"runs {script}, whose text holds commands that change live or remote "
                  f"state - {listed(found)}. One prompt covers the whole run; no words needed")]


def script_decisions(command, cwd, exported=None):
    """One ask per script the command runs whose text holds a command that needs words.

    The working directory follows every `cd` in the command; a script whose path is built
    at run time cannot be read, so it is not scanned. A relative script run where the
    directory is unknown asks, since its text could hold anything. exported holds the
    tracked variables the shell running the command already exports.
    """
    out = []
    here = cwd
    # What an export reaches is taken for the whole command, a subshell's included, which
    # can only add an ask.
    exported, shell_vars = dict(exported or {}), {}
    for line in command_lines(command):
        try:
            segments, _, apart, _ = parse_line(line)
        except ValueError:
            continue
        for segment, moves in zip(segments, cd_sticks(segments, apart)):
            words = strip_prefix(segment)
            if words and program_of(words) in CHDIR_PROGRAMS:
                here = cd_target(here, program_of(words), words[1:]) if moves else None
                continue
            if not words:
                shell_vars.update(w.split("=", 1) for w in segment if ENV_ASSIGN_RE.match(w))
            if track_exports(words, shell_vars, exported):
                continue
            # xargs runs the command after its own options, with the input's words added.
            while words and program_of(words) == "xargs":
                segment = xargs_rest(words[1:])
                words = strip_prefix(segment)
            # A shell's -c body runs as commands of its own, in a shell of its own, so its
            # scripts and modules are scanned like the line's, with the variables it is
            # handed, and its cd moves nothing here.
            # env's -C moves where the program runs, not the shell.
            seg_here = env_chdir(here, segment)
            inner_at, inner = uv_run_command(seg_here, words)
            if inner and program_of(inner) in ("bash", "sh", "zsh", "dash"):
                body = shell_body(inner[1:])
                if body is not None:
                    handed = dict(exported)
                    for w in prefix_assignments(segment):
                        name, _, value = w.partition("=")
                        if name in TRACKED_ENV:
                            handed[name] = value
                    out.extend(script_decisions(body, inner_at, handed))
            # uv's --directory moves where the segment's files are found, not the shell: the
            # command uv runs is found from every --directory down to it, and the interpreter
            # uv queries from the outer uv's own.
            ran_at, _ = uv_run_command(seg_here, words)
            at = uv_here(seg_here, words)
            module = module_of(words)
            if module:
                name, letters = module
                out.extend(module_decisions(import_roots(ran_at, segment, letters, exported),
                                            name))
            script = script_of(words)
            if script:
                out.extend(script_file_decisions(ran_at, words, script))
            # Each uv a `uv run` runs queries its own interpreter, from its own directory.
            layer, layer_at = segment, at
            while True:
                interpreter = uv_interpreter_of(layer, exported)
                interpreter_file = interpreter and uv_interpreter_file(layer_at, interpreter)
                if interpreter_file:
                    out.extend(script_file_decisions(layer_at, words, interpreter_file))
                layer_words = strip_prefix(layer)
                if not (layer_words and program_of(layer_words) == "uv"
                        and uv_runs(layer_words[1:])):
                    break
                layer = uv_run_tail(layer_words[1:])
                if not strip_prefix(layer):
                    break
                layer_at = uv_here(env_chdir(layer_at, layer), layer)
    return out


# ----- MCP tools --------------------------------------------------------------------------

# MCP tools match on the name after the last `__`: connectors show up under two server-name
# forms. A tool outside these may write, so one that names an MR or a review thread asks.
MCP_READ_PREFIXES = (
    "read", "get", "search", "list", "fetch", "lookup", "browse", "resolve", "describe",
    "compare", "verify", "slack_read", "slack_search", "slack_get", "slack_list",
    "atlassianuserinfo", "agent_browser_get", "agent_browser_snapshot", "agent_browser_read",
    "agent_browser_screenshot", "agent_browser_wait", "agent_browser_tab_list",
    "agent_browser_tools", "agent_browser_open", "agent_browser_back", "agent_browser_forward",
    "agent_browser_reload", "agent_browser_scroll", "agent_browser_tab_new",
    "agent_browser_tab_switch", "agent_browser_tab_close", "agent_browser_close",
)
# The tools that post a Slack message, now or at the time they are given.
SLACK_SENDS = {"slack_send_message", "slack_schedule_message"}
# The tools that publish something other than a message - a canvas, a new channel - which
# no alert thread takes.
SLACK_PUBLISHES = {"slack_create_canvas", "slack_update_canvas", "slack_create_conversation"}
SLACK_REACT = "slack_add_reaction"
# The reaction that marks an alert as picked up for investigation.
ALERT_REACTION = "claude"
MCP_MR_MOVE_WORDS = ("merge_request", "pull_request", "push")
MCP_CODE_HOSTS = ("gitlab", "github")
MCP_THREAD_WORDS = ("comment", "note", "discussion", "review", "thread")
SLACK_REASON = ("a Slack message outside the linked alert thread: send it only when the "
                "user's message allowed this message in words, otherwise show its full text")
SLACK_PUBLISH_REASON = ("a Slack canvas or channel published on the user's behalf: make it "
                        "only when the user's message allowed it in words, otherwise show "
                        "what it would publish")


def extension_table(name, kind):
    """The extension's table of that name, of that kind, empty when it has none."""
    value = getattr(command_parser.extension, name, kind())
    if kind is set and not (isinstance(value, (set, frozenset))
                            and all(isinstance(v, str) for v in value)):
        raise TypeError(f"{name} is not a set of names")
    if kind is dict and not (isinstance(value, dict) and all(
            isinstance(k, str) and callable(v) for k, v in value.items())):
        raise TypeError(f"{name} is not a dict of names to functions")
    return value


def decide_mcp(tool_name, tool_input, settings):
    tool = tool_name.rsplit("__", 1)[-1]
    channels = settings["alert_channels"]
    if tool in SLACK_SENDS:
        if tool_input.get("thread_ts") and tool_input.get("channel_id") in channels:
            return []
        return [(ASK, SLACK_REASON)]
    if tool in SLACK_PUBLISHES:
        return [(ASK, SLACK_PUBLISH_REASON)]
    if (tool == SLACK_REACT and tool_input.get("channel_id") in channels
            and tool_input.get("emoji") == ALERT_REACTION):
        return []
    lower = tool.lower()
    reads = lower.startswith(MCP_READ_PREFIXES + tuple(settings["mcp_read_prefixes"]))
    server = tool_name.split("__")[1].lower() if tool_name.count("__") >= 2 else ""
    # `resolve` is a read prefix elsewhere, but on a code host it resolves a review thread.
    thread_move = (any(h in server for h in MCP_CODE_HOSTS)
                   and (not reads or lower.startswith("resolve"))
                   and any(w in lower for w in MCP_THREAD_WORDS))
    if thread_move or (not reads and any(w in lower for w in MCP_MR_MOVE_WORDS)):
        return [(ASK, MR_MOVE_REASON)]
    ask = settings["mcp_asks"].get(lower)
    reason = ask(server, tool_input) if ask else None
    return [(ASK, f"{reason}: {ON_WORDS}")] if reason else []


# ----- the hook ---------------------------------------------------------------------------

def load_settings(config):
    """What this hook decides by, from its config: None when the config switches it off.
    Raises when the config or the extension it names fails to load."""
    if not config.switched_on(HOOK):
        return None
    channels = set(config.strings("alert_channels"))
    command_parser.load_extension(config.path("workplace_extension"))
    return {"alert_channels": channels,
            "mcp_read_prefixes": extension_table("MCP_READ_PREFIXES", set),
            "mcp_asks": extension_table("MCP_ASKS", dict)}


def decide_bash(command, cwd):
    command = with_assigned_path(command)
    out = [(ASK, ENV_WRITE_REASON)] if changes_file(command, env_file, ".env", cwd) else []
    for prog, args in (inner for outer in invocations(command)
                       for inner in uv_run_invocations(*outer)):
        out.extend(invocation_decisions(prog, args))
    out.extend(script_decisions(command, cwd))
    return out


def decide_call(tool_name, tool_input, cwd, settings):
    """The strictest row for one call, as (decision, reason), or None."""
    if tool_name == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            raise ValueError("Bash call without a command string")
        return strictest(decide_bash(command, cwd))
    if tool_name in PATH_FIELD:
        path = tool_input.get(PATH_FIELD[tool_name])
        return (ASK, ENV_WRITE_REASON) if isinstance(path, str) and env_file(path) else None
    if tool_name.startswith("mcp__"):
        return strictest(decide_mcp(tool_name, tool_input, settings))
    return None


def judges(tool_name):
    return tool_name == "Bash" or tool_name in PATH_FIELD or (
        isinstance(tool_name, str) and tool_name.startswith("mcp__"))


def decide(payload, config_file=None):
    tool_name = payload.get("tool_name")
    if not judges(tool_name):
        return None
    try:
        settings = load_settings(load_config(config_file or config_path(__file__)))
    except Exception as exc:
        return (DENY, f"{HOOK} failed closed: {type(exc).__name__}: {exc}")
    if settings is None:
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input missing")
    return decide_call(tool_name, tool_input, payload.get("cwd") or os.getcwd(), settings)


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

    with tempfile.TemporaryDirectory() as root:
        def write(name, text):
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
            return path

        ext = write("ext.py", (
            "def ask_deployctl(args):\n"
            "    return 'adds a context' if args[:1] == ['login'] else None\n"
            "def ask_api_call(server, tool_input):\n"
            "    return 'a write to prod' if 'prod' in server else None\n"
            "OUTSIDE_ASKS = {'deployctl': ask_deployctl}\n"
            "MCP_READ_PREFIXES = {'cells_'}\n"
            "MCP_ASKS = {'api_call': ask_api_call}\n"
            "READ_ONLY_SCRIPTS = {'" + os.path.join(root, "ro", "gate.py") + "'}\n"))
        configs = {
            "valid": write("valid.json", json.dumps(
                {"alert_channels": ["C0ALERT"], "workplace_extension": ext})),
            "missing": os.path.join(root, "missing.json"),
            "unparsed": write("unparsed.json", "{"),
            "wrong type": write("wrong.json", json.dumps({"alert_channels": "C0ALERT"})),
            "broken extension": write("broken.json", json.dumps(
                {"workplace_extension": write("broken_ext.py", "OUTSIDE_ASKS = {")})),
            "off": write("off.json", json.dumps({"hooks": {"words": False}})),
        }

        def run(tool, tool_input, config="valid", cwd="/"):
            payload = {"tool_name": tool, "cwd": cwd,
                       "tool_input": {"command": tool_input} if tool == "Bash" else tool_input}
            return decide(payload, configs[config])

        cases = [
            # (tool, input, expected decision) with the valid config
            ("Bash", "kubectl get pods --context X -n Y", None),
            ("Bash", "kubectl --context X -n Y delete pod p", ASK),
            ("Bash", "kubectl $(echo delete) pod p --context X -n Y", ASK),
            ("Bash", "echo $(ls)&&helm uninstall r --kube-context X -n Y", ASK),
            ("Bash", "kubectl exec p --context X -n Y -- curl localhost:8000/health", None),
            ("Bash", "kubectl exec p --context X -n Y -- rm -rf /data", ASK),
            ("Bash", "kubectl cp ./f p:/x --context X -n Y", ASK),
            ("Bash", "kubectl cp p:/x ./f --context X -n Y", None),
            ("Bash", "kubectl config use-context x", ASK),
            ("Bash", "kubectl config get-contexts", None),
            ("Bash", "kubectx x", ASK),
            ("Bash", "helm upgrade r ./c --kube-context X -n Y", ASK),
            ("Bash", "helm upgrade r ./c --kube-context X -n Y --dry-run", None),
            ("Bash", "helm template r ./chart", None),
            ("Bash", "helm upgrade --help", None),
            ("Bash", "helmfile --kube-context X apply", ASK),
            ("Bash", "helmfile --kube-context X diff", None),
            ("Bash", "git rebase main", ASK),
            ("Bash", "git rebase --continue", None),
            ("Bash", "git pull --rebase", ASK),
            ("Bash", "git reset --hard HEAD~1", ASK),
            ("Bash", "git reset file.py", None),
            ("Bash", "git filter-repo --path x", ASK),
            ("Bash", "git commit --amend --no-edit", None),
            # A push is the guards hook's to deny.
            ("Bash", "git push origin b", None),
            ("Bash", "glab mr create --fill", ASK),
            ("Bash", "glab mr note draft create 3 -m x", None),
            ("Bash", "glab mr update 3 --description-file d.md", None),
            ("Bash", "glab api projects/p/merge_requests/3/notes -f body=x", ASK),
            ("Bash", "gh api repos/o/r/labels -f name=x", ASK),
            ("Bash", "gh api -X PATCH repos/o/r/pulls/3 -f title=x", None),
            ("Bash", "glab release create v1", ASK),
            ("Bash", "docker push registry.example/x:t", ASK),
            ("Bash", "xh PUT https://example.com/x a:=1", ASK),
            ("Bash", "xh PUT http://localhost:8081/x a:=1", None),
            ("Bash", "curl https://example.com/x", None),
            ("Bash", "curl -sX POST https://example.com/x", ASK),
            ("Bash", "curl -sSXPOST https://example.com/x -d a", ASK),
            ("Bash", "curl -sX GET https://example.com/x", None),
            ("Bash", "curl -sX POST http://localhost:8081/x", None),
            ("Bash", "pkill -f temporal", ASK),
            ("Bash", "kill 12345", None),
            ("Bash", "echo X=1 > /x/.env.local", ASK),
            ("Bash", "cd / && cp /x/.env usr", ASK),
            ("Bash", "cp /x/.env.local /y/backup", None),
            ("Write", {"file_path": "/x/.env"}, ASK),
            ("NotebookEdit", {"notebook_path": "/x/.env.dev"}, ASK),
            ("Edit", {"file_path": "/x/.envrc"}, None),
            # The extension's rows.
            ("Bash", "deployctl login c", ASK),
            ("Bash", "deployctl list", None),
            ("mcp__deploys-prod__api_call", {"method": "PUT"}, ASK),
            ("mcp__deploys-dev__api_call", {"method": "PUT"}, None),
            ("mcp__x__cells_push_state", {}, None),
            ("mcp__x__frob_push_state", {}, ASK),
            # Chat and code hosts.
            ("mcp__claude_ai_Slack__slack_send_message",
             {"channel_id": "C0ALERT", "thread_ts": "1.2", "message": "tl;dr"}, None),
            ("mcp__claude_ai_Slack__slack_send_message",
             {"channel_id": "C0OTHER", "thread_ts": "1.2", "message": "x"}, ASK),
            ("mcp__claude_ai_Slack__slack_send_message",
             {"channel_id": "C0ALERT", "message": "no thread"}, ASK),
            ("mcp__claude_ai_Slack__slack_schedule_message",
             {"channel_id": "C0OTHER", "message": "x", "post_at": 1}, ASK),
            ("mcp__claude_ai_Slack__slack_schedule_message",
             {"channel_id": "C0ALERT", "message": "no thread", "post_at": 1}, ASK),
            ("mcp__claude_ai_Slack__slack_schedule_message",
             {"channel_id": "C0ALERT", "thread_ts": "1.2", "message": "tl;dr", "post_at": 1},
             None),
            # A canvas or a new channel publishes, whatever channel it names.
            ("mcp__claude_ai_Slack__slack_create_canvas", {"title": "x", "content": "y"}, ASK),
            ("mcp__claude_ai_Slack__slack_update_canvas",
             {"canvas_id": "F1", "content": "y"}, ASK),
            ("mcp__plugin_slack_slack__slack_create_conversation", {"name": "x"}, ASK),
            ("mcp__claude_ai_Slack__slack_read_canvas", {"canvas_id": "F1"}, None),
            # A draft is saved for the user to send, and sends nothing.
            ("mcp__claude_ai_Slack__slack_send_message_draft",
             {"channel_id": "C0OTHER", "message": "x"}, None),
            ("mcp__claude_ai_Slack__slack_add_reaction",
             {"channel_id": "C0ALERT", "message_ts": "1.2", "emoji": "claude"}, None),
            ("mcp__claude_ai_Slack__slack_read_thread", {"channel_id": "C0ALERT"}, None),
            ("mcp__claude_ai_gitlab__merge_merge_request", {}, ASK),
            ("mcp__github__resolve_review_thread", {}, ASK),
            ("mcp__github__get_review_comments", {}, None),
            ("mcp__x__frob", {}, None),
            ("Read", {"file_path": "/x/.env"}, None),
            ("EnterWorktree", {}, None),
        ]
        for tool, tool_input, expected in cases:
            check(f"{tool} {tool_input}", (run(tool, tool_input) or (None,))[0], expected)

        # A script or a module whose text holds a command that needs words asks once.
        write("plain/deploy.sh", "#!/bin/sh\nhelm upgrade r ./c --kube-context X -n Y\n")
        write("plain/read.sh", "kubectl get pods --context X -n Y\n")
        write("plain/mock.sh", "curl -X PUT http://localhost:8081/x -d a\n")
        write("plain/evilmod.py", "import subprocess\nsubprocess.run(['git', 'push'])\n")
        write("hooks/guards.py", "#!/bin/sh\nhelm upgrade r ./c\n")
        write("hooks/hook_support.py", "#!/bin/sh\nhelm upgrade r ./c\n")
        write("ro/gate.py", "#!/bin/sh\nhelm upgrade r ./c\n")
        plain = os.path.join(root, "plain")
        script_cases = [
            ("./deploy.sh", ASK),
            ("bash deploy.sh", ASK),
            ("./read.sh", None),
            ("./mock.sh", None),
            ("python3 -m evilmod", ASK),
            ("python3 -I -m evilmod", None),
            ("bash -c 'cd .. && ./plain/deploy.sh'", ASK),
            (f"python3 {root}/ro/gate.py anything at all", None),
        ]
        for command, expected in script_cases:
            check(f"script {command!r}", (run("Bash", command, cwd=plain) or (None,))[0],
                  expected)
        # A neighbour's own CLI, from a staged copy, runs unscanned; anything else is scanned.
        global CLI_COPY_ROOTS
        saved = CLI_COPY_ROOTS
        CLI_COPY_ROOTS = (os.path.realpath(os.path.join(root, "hooks")) + "/",)
        try:
            for command, expected in (
                    (f"python3 {root}/hooks/guards.py --selftest", None),
                    (f"python3 {root}/hooks/guards.py --decide --open 'git push'", None),
                    (f"python3 {root}/hooks/guards.py a b", ASK),
                    # A bare command is no deciding hook's CLI, and a module beside the hooks
                    # is no hook at all.
                    (f"python3 {root}/hooks/guards.py go", ASK),
                    (f"python3 {root}/hooks/hook_support.py go", ASK),
                    (f"python3 {root}/hooks/hook_support.py --selftest", ASK),
                    (f"bash {root}/hooks/guards.py --selftest", ASK),
                    (f"python3 {plain}/deploy.sh --selftest", ASK)):
                check(f"own CLI {command!r}", (run("Bash", command) or (None,))[0], expected)
        finally:
            CLI_COPY_ROOTS = saved

        # Each config state.
        check("missing config: generic rows",
              (run("Bash", "helm uninstall r", "missing") or (None,))[0], ASK)
        check("missing config: alert thread asks", (run(
            "mcp__claude_ai_Slack__slack_send_message",
            {"channel_id": "C0ALERT", "thread_ts": "1.2"}, "missing") or (None,))[0], ASK)
        check("missing config: no extension rows",
              (run("Bash", "deployctl login c", "missing") or (None,))[0], None)
        for label in ("unparsed", "wrong type", "broken extension"):
            got = run("Bash", "ls", label)
            check(f"{label} config: every call denied", got and got[0], DENY)
        check("broken config: Read left alone", run("Read", {"file_path": "/x"}, "unparsed"),
              None)
        check("switched off", run("Bash", "helm uninstall r", "off"), None)

        # The hook's output: a malformed call fails closed naming the hook, and in auto mode
        # an ask opens with the rating.
        def hook(payload):
            return decide(payload, configs["valid"])

        out = output({"tool_name": "Bash", "tool_input": {}}, hook, HOOK)["hookSpecificOutput"]
        check("malformed Bash call fails closed",
              (out["permissionDecision"], out["permissionDecisionReason"].startswith(HOOK)),
              (DENY, True))
        for mode, opens_with_rating in (("auto", True), ("default", False)):
            out = (output({"tool_name": "Bash", "permission_mode": mode,
                           "tool_input": {"command": "helm uninstall r --kube-context X -n Y"}},
                          hook, HOOK) or {}).get("hookSpecificOutput", {})
            check(f"ask reason in {mode} mode",
                  out.get("permissionDecisionReason", "").startswith("🔴 DANGER · "),
                  opens_with_rating)
            check(f"input unchanged in {mode} mode", "updatedInput" in out, False)
    print(f"\n{total - failures}/{total} passed")
    return failures == 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if not decide_cli(sys.argv[1:], decide_command):
        run_hook(decide, HOOK)
