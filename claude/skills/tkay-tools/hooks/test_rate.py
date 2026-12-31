#!/usr/bin/env python3
"""The rating's cases: what command_parser rates a Bash command, with no extension, with
one, and with one that fails to load, what rate.py hands back to Claude Code, and that
only rate.py loads the extension the config names.

    python3 test_rate.py
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import command_parser  # noqa: E402
import rate  # noqa: E402
from command_parser import DANGER, READ, RUNS_CODE, UNCLASSIFIED, WRITE  # noqa: E402

# A path in the harness scratch root, which some cases write to; the rating never reads it.
s = scratch = "/private/tmp/claude/"

# (command, expected rating) with no extension loaded
GENERIC_CASES = [
    # (command, expected rating): heredoc bodies are data, never programs
    (f"git commit -q -F - <<'EOF'\nfix: drop; rm -rf {s}x\nEOF", WRITE),
    ("cat <<EOF\nrm -rf /\nEOF", READ),
    ("cat <<EOF\nhello\nEOF\nrm -rf /", DANGER),
    # curl's method and body read inside a cluster of short flags too.
    ("curl -sX POST https://h/x", WRITE),
    ("curl -sSXPOST https://h/x", WRITE),
    ("curl -sX DELETE https://h/x", DANGER),
    ("curl -sX GET https://h/x", READ),
    ("curl -sd a=1 https://h/x", WRITE),
    # codesign and plutil read when they check or print, and write when they sign or convert.
    ("codesign --verify --deep /Applications/X.app", READ),
    ("codesign -dvvv --entitlements :- /Applications/X.app", READ),
    ("codesign -d --entitlements out.plist X.app", WRITE),
    ("codesign -d --extract-certificates X.app", WRITE),
    ("codesign --force --deep --sign - X.app", WRITE),
    ("codesign -v --remove-signature X.app", WRITE),
    ("plutil -extract CFBundleIdentifier raw X.app/Contents/Info.plist", READ),
    ("plutil -p Info.plist", READ),
    ("plutil Info.plist", READ),
    ("plutil -convert json -o - Info.plist", READ),
    ("plutil -convert json Info.plist", WRITE),
    ("plutil -extract K xml1 Info.plist", WRITE),
    ("plutil -extract K raw -o out Info.plist", WRITE),
    ("plutil -convert json -- -o - Info.plist", WRITE),
    ("plutil -replace K -string v Info.plist", WRITE),
    # git's options that take no value change nothing of what its subcommand does.
    ("git --no-optional-locks status", READ),
    ("git --literal-pathspecs -C /x log", READ),
    ("git --no-optional-locks commit -m x", WRITE),
    # A trace variable that names a file makes a git read write it.
    ("GIT_TRACE=/x/t.log git status", WRITE),
    ("env GIT_TRACE_PACKET=~/t.log git log", WRITE),
    ("export GIT_TRACE=/x/t.log", WRITE),
    ("GIT_TRACE=1 git status", READ),
    # split writes its pieces as files, with no option needed.
    ("split -l 1 README.md out_", WRITE),
    # A manual page cleaned up for a search is a read all the way through.
    ("man codesign | col -b | sed -n '1,330p' | grep -n -i output", READ),
    ("nm -g libx.dylib | col -b > out.txt", WRITE),
    # caffeinate's options are not the program it runs.
    ("caffeinate -i go vet ./x", READ),
    ("caffeinate -dims -t 600 rm -rf /etc", DANGER),
    ("caffeinate -i -w 123", READ),
    # `command -v` names a program and runs nothing; any other `command` runs what it names.
    ("command -v rm", READ),
    ("command -V rm", READ),
    ("command -pv rm", READ),
    ("command -v python3; grep -n x f | head -5", READ),
    ("command rm -rf /etc", DANGER),
    ("command -v ls && rm -rf /etc", DANGER),
    ("command -v $(rm -rf /etc)", DANGER),
    ("command -p rm -rf /etc", UNCLASSIFIED),
    ("timeout 5 command rm -rf /etc", UNCLASSIFIED),
    # Process substitution runs its own command.
    ("cat <(rm -rf /etc)", DANGER),
    ("diff <(sort a) <(sort b)", READ),
    ("tee >(rm -rf /etc)", DANGER),
    # Command substitution runs its own command; text glued after its `)` is still
    # the outer command's argument, never a program of its own.
    ("launchctl print gui/$(id -u)/ai.example.agent", READ),
    ("git -C $(pwd) status", READ),
    ("ls $(dirname $(pwd))/x", READ),
    ("echo $(rm -rf /etc)/x", DANGER),
    ("kubectl get pods -o name $(echo x) && rm -rf /etc", DANGER),
    ("(cd /x && ls) ; launchctl print gui/$(id -u)/x", READ),
    # A substitution closed right before an operator still ends there.
    ("echo $(ls); rm -rf /etc", DANGER),
    ("echo $(ls)&&rm -rf /etc", DANGER),
    ("echo $(ls)|rm -rf /etc", DANGER),
    ("echo `ls`; rm -rf /etc", DANGER),
    ("for f in $(ls); do rm -rf /etc; done", DANGER),
    ("echo $(ls); ls", READ),
    # Leaving the shell or a function changes nothing, so a chain is rated by its work.
    ("exit 1", READ),
    ("return 0", READ),
    ("cp a /x/b || exit 1", WRITE),
    ("glab mr update 3 --description-file d.md", DANGER),
    ('echo "a\nb"', READ),
    ("gh pr edit 3 --body-file d.md", DANGER),
    ("glab mr create --fill", DANGER),
    ("glab mr note 3 -m x", DANGER),
    ("glab mr note list 3", READ),
    ("glab -R g/p mr note draft list 3", READ),
    ("gh pr checkout 3", WRITE),
    ("glab mr view 3", READ),
    ("gh repo clone o/r", WRITE),
    ("glab api -X PUT projects/p/merge_requests/3 -f title=x", DANGER),
    ("glab api projects/p/merge_requests/3/notes -f body=x", DANGER),
    ("glab api graphql -f query='mutation{x}'", DANGER),
    ("glab api projects/p/merge_requests/3", READ),
    ("glab api projects/p/uploads --form file=@f.png", DANGER),
    ("glab api -X GET projects/p/merge_requests -f state=opened", READ),
    ("git apply --check -v -p1 x.diff", READ),
    ("git apply --check --index x.diff", READ),
    ("git apply x.diff", WRITE),
    ("git apply --index x.diff", WRITE),
    ("git apply --check --apply x.diff", WRITE),
    ("git apply --check --ap x.diff", WRITE),
    ("git apply --check --3way x.diff", WRITE),
    ("git apply --check --build-fake-ancestor=x x.diff", WRITE),
    ("git lfs", READ),
    ("git lfs clean x.tgz", READ),
    ("git lfs status", READ),
    ("git lfs migrate import --everything", WRITE),
    ("git lfs push origin main", DANGER),
    ("git lfs lock x.bin", DANGER),
    ("git lfs unlock --force x.bin", DANGER),
    ("git lfs locks", READ),
    ("glab issue create -t x", DANGER),
    ("glab ci retry 5", DANGER),
    ("glab -R g/p mr update 3 -d x", DANGER),
    ("glab config set editor vim", WRITE),
    ("glab alias set v 'mr view'", WRITE),
    ("glab auth login", WRITE),
    ("glab repo clone g/r", WRITE),
    ("glab mr checkout 3", WRITE),
    ("glab -R g/p mr checkout 3", WRITE),
    ("glab --repo=g/p mr checkout 3", WRITE),
    ("glab -Rg/p repo clone g/r", WRITE),
    ("glab api -XGET projects/p/merge_requests -f state=opened", READ),
    ("glab api --method=GET projects/p/merge_requests -f state=opened", READ),
    ("glab api -XPUT projects/p/merge_requests/3 -f title=x", DANGER),
    ("glab release create v1.2.3", DANGER),
    ("docker push registry.example/x:t", DANGER),
    ("docker buildx build --push -t registry.example/x:t .", DANGER),
    ("buildah push registry.example/x:t", DANGER),
    ("docker build -t x .", WRITE),
    ("docker compose push", DANGER),
    ("docker buildx imagetools create -t registry.example/x:t registry.example/x:a", DANGER),
    ("skopeo copy docker://a/x:t docker://b/x:t", DANGER),
    ("skopeo copy docker://a/x:t dir:/x/out", WRITE),
    ("skopeo inspect docker://a/x:t", READ),
    ("skopeo delete docker://a/x:t", DANGER),
    ("gh api -X PATCH repos/o/r/pulls/1 -f body=x", WRITE),
    # go env changes Go's user config only with -w or -u.
    ("go env GOPATH", READ),
    ("go env -w GOFLAGS=-mod=mod", WRITE),
    ("go env -u GOFLAGS", WRITE),
    # defaults export writes a file unless it sends the plist to stdout.
    ("defaults export com.apple.dock -", READ),
    ("defaults export com.apple.dock a.plist", WRITE),
    # go build keeps a binary only for one main package or at -o.
    ("go build ./...", READ),
    ("go build -tags scaling_test ./...", READ),
    ("go build ./cmd/a ./cmd/b", READ),
    ("go build --tags x ./cmd/a", WRITE),
    ("go build ./cmd/a ./cmd/a", WRITE),
    ("go build ./cmd/a", WRITE),
    ("go build", WRITE),
    ("go build -o /x/out ./...", WRITE),
    ("go build -toolexec /x/t ./...", WRITE),
    # Go writes nothing at -o /dev/null, for one package or several.
    ("go build -o /dev/null ./cmd/a", READ),
    ("go build -o=/dev/null ./...", READ),
    ("go -C /x build --o /dev/null ./cmd/a", READ),
    ("go build -o /dev/null -o /x/out ./cmd/a", WRITE),
    ("go build -o /dev/null -toolexec /x/t ./cmd/a", WRITE),
    # -mod=mod, as a flag or in GOFLAGS, lets a build command rewrite go.mod and go.sum.
    ("go vet ./...", READ),
    ("go vet -mod=mod ./...", WRITE),
    ("go build -mod mod ./...", WRITE),
    ("GOFLAGS=-mod=mod go vet ./...", WRITE),
    ("GOFLAGS='-tags=x -mod=mod' go list ./...", WRITE),
    ("GOFLAGS=-mod=readonly go vet ./...", READ),
    # A test run or a script runs code the hook cannot read: above a known write, below
    # an unknown program.
    ("go test ./pkg/foo", RUNS_CODE),
    ("cargo test name", RUNS_CODE),
    ("cargo bench", RUNS_CODE),
    ("pytest tests/test_x.py", RUNS_CODE),
    ("pytest --version", READ),
    ("python3 -m pytest -q", RUNS_CODE),
    ("python3 -m unittest", RUNS_CODE),
    ("uv run pytest -q", RUNS_CODE),
    ("uv run --group dev pytest", RUNS_CODE),
    ("uv --color never run pytest", RUNS_CODE),
    ("uv --cache-dir c tree", READ),
    ("uv run sed -i s/a/b/ f --version", WRITE),
    ("uv sync -V", WRITE),
    ("uv --version", READ),
    ("uv -q -V", READ),
    ("env -i ls", READ),
    ("diff3 -m a base b", READ),
    ("python3.12 x.py", RUNS_CODE),
    ("python3.12 -m json.tool f", READ),
    ("PYTHONUSERBASE=ub python3 -m json.tool f.json", RUNS_CODE),
    ("export PYTHONPATH=", READ),
    ("env -u HOME sed -i s/a/b/ f", WRITE),
    ("env -iu HOME sed -i s/a/b/ f", WRITE),
    ("env -P /x ls", RUNS_CODE),
    ("env -iP/x ls", RUNS_CODE),
    ("env -S '-P /x ls'", RUNS_CODE),
    ("env -S '-i sed -i s/a/b/ f'", WRITE),
    ("env --split-string='sed -i s/a/b/ f'", WRITE),
    ("python3 /x/run.py", RUNS_CODE),
    ("python3 -c 'print(1)'", RUNS_CODE),
    ("perl -e 'print 1'", RUNS_CODE),
    ("ruby -e 'puts 1'", RUNS_CODE),
    ("perl -pi -e s/a/b/ f", WRITE),
    ("cp a b && go test ./x", RUNS_CODE),
    ("make test", RUNS_CODE),
    ("npm test", RUNS_CODE),
    ("pnpm run test", RUNS_CODE),
    ("yarn t", RUNS_CODE),
    ("npm run lint", RUNS_CODE),
    ("yarn run typecheck", RUNS_CODE),
    ("make -n build", READ),
    ("go test ./x && frobnicate", UNCLASSIFIED),
    ("cd /x/src && GOFLAGS=-mod=mod go vet ./... 2>&1 | tail -5; "
     "go test -count=1 -race ./... 2>&1 | tail -20", RUNS_CODE),
    # terraform test creates real infrastructure for its run blocks; plan only reads.
    ("terraform test", DANGER),
    ("tofu test -filter=tests/a.tftest.hcl", DANGER),
    ("terraform plan", READ),
    ("kill 12345", DANGER),
    ("pkill -f temporal", DANGER),
    ("killall temporal", DANGER),
    # fuser only lists the processes holding a file, unless -k makes it signal them.
    ("fuser -cu /x", READ),
    ("fuser -v -n tcp 8080", READ),
    ("fuser -k 8080/tcp", DANGER),
    ("fuser -ki -TERM /x", DANGER),
    ("fuser --kill /x", DANGER),
    # awk writes through a redirect or a pipe in its program; the same character inside
    # a string literal is text.
    ("awk '{print $1, \"|\" $2}' f", READ),
    ("awk '{print \"a > b\"}' f", READ),
    ("awk '{print $1 > \"out.txt\"}' f", WRITE),
    ("awk '{print $1 | \"sort\"}' f", WRITE),
    ("awk '{print \"x\" | \"sort\"}' f", WRITE),
    # A quote in a regex literal or a comment must not hide a real redirect.
    ("awk '/\"/ {print > \"out.txt\"; x = \"a\"}' f", WRITE),
    ("awk '{x = 1 # \"\n print > \"out.txt\"; y = \"a\"}' f", WRITE),
    # A pipe into getline runs a command, and a pipe or a redirect may name its target
    # in a variable.
    ("awk '{\"date\" | getline d; print d}' f", WRITE),
    ("awk '{c = \"sort\"; print | c}' f", WRITE),
    ("awk '{f = \"out.txt\"; print $1 > f}' f", WRITE),
    ("awk '{printf(\"%s\\n\", $1) >> f}' f", WRITE),
    ("awk '{print $1 |& c}' f", WRITE),
    # A print statement goes on past a newline after a comma, and `/` after `n++` divides.
    ("awk '{print $1,\n $2 > f}' f", WRITE),
    ("awk '{x = n++ / 2; print > f; y = 4 / 2}' f", WRITE),
    # A `>` that compares, and a `|` in a regex or in `||`, write nothing.
    ("awk '$1 > $2 {print $1}' f", READ),
    ("awk '{if (n > 2 || m) print (a > b), $1}' f", READ),
    ("awk '/a|b/ {print}' f", READ),
    ("awk '$0 ~ /a|b/ && !/c|d/ {n++} END {print n / 2}' f", READ),
    ("awk '{getline line < \"in.txt\"; print line}' f", READ),
    # Punctuation the shell takes as text - escaped, or quoted - splits nothing and
    # redirects nothing.
    ("find /x \\( -type f -o -type d \\) -print", READ),
    ("find /x -exec ls {} \\; -print", READ),
    ("find /x -exec ls {} ';' -print", READ),
    ("echo \\( rm -rf /etc \\)", READ),
    ("echo '|' rm -rf /etc", READ),
    ('echo "(" hello', READ),
    ('echo ">" /etc/x', READ),
    ("echo a \\> /etc/x", READ),
    # A `#` starts a comment only where it opens a word; inside one it is text, and the
    # commands after it still count.
    ("echo a#b ; rm -rf /etc", DANGER),
    ("echo $(ls a#b) ; rm -rf /etc", DANGER),
    ("echo a # ; rm -rf /etc", READ),
    ("# rm -rf /etc", READ),
    ("git -C /x log #b", READ),
    # The same punctuation unquoted still splits and redirects.
    ('echo "(" ; rm -rf /etc', DANGER),
    ("echo \\( && rm -rf /etc", DANGER),
    ("echo 'a' > /etc/x", WRITE),
    ("echo \\\\; rm -rf /etc", DANGER),
    ("echo 'it'\\''s' ; rm -rf /etc", DANGER),
    ('echo "a\\"b" ; rm -rf /etc', DANGER),
    # A substitution inside double quotes runs its commands like one outside them.
    ('echo "$(rm -rf /etc)"', DANGER),
    ('echo "a $(rm -rf /etc) b"', DANGER),
    ('echo "${x:-$(rm -rf /etc)}"', DANGER),
    ('echo "$(echo "$(rm -rf /etc)")"', DANGER),
    ('echo "$(echo "a b" ; rm -rf /etc)"', DANGER),
    ('echo "$(ls\nrm -rf /etc)"', DANGER),
    ('X="$(git status)" ls', READ),
    ('echo "$(date)" x', READ),
    ('echo "$(ls) ; rm -rf /etc"', READ),
    ("echo '$(rm -rf /etc)'", READ),
    ('echo "\\$(rm -rf /etc)"', READ),
    ('echo "$(ls # a note)\nrm -rf /etc)"', DANGER),
    ('echo "$(echo a#b\nrm -rf /etc)"', DANGER),
    ('echo "$(echo a#b)" ; rm -rf /etc', DANGER),
    # Quotes pair afresh inside it, so a newline between its own quotes ends no line.
    ('git commit -m "$(echo "a\nb")"', WRITE),
    ('echo "$(echo "a\nb")"\nrm -rf /etc', DANGER),
    ('git commit -m "$(cat <<\'EOF\'\nit\'s a) fix\nEOF\n)"\nrm -rf /etc', DANGER),
    ("rm -rf /etc $((", DANGER),
    ('rm -rf /etc "$(("', DANGER),
    ('echo "$(ls" ; rm -rf /etc', UNCLASSIFIED),
    ('echo "$(ls ; rm -rf /etc', UNCLASSIFIED),
    # A heredoc body inside one is data, as it is outside quotes.
    ('git commit -m "$(cat <<\'EOF\'\nfix: drop; rm -rf /etc (it\'s gone)\nEOF\n)"', WRITE),
    ('echo "$(cat <<EOF\nrm -rf /etc\nEOF\nrm -rf /etc)"', DANGER),
    # Arithmetic runs nothing; `$((` that closes as a subshell is a substitution.
    ("echo $((1+2)) \"$(( (1+2)*3 ))\"", READ),
    ("echo $((1+$(rm -rf /etc)))", DANGER),
    ('echo "$((rm -rf /etc); ls)"', DANGER),
    ("echo $((rm -rf /etc) && (ls))", DANGER),
    # A find is rated by every command it runs, not only the first.
    ("find /x -exec ls {} \\; -exec rm -rf {} \\;", DANGER),
    ("find /x -exec ls {} + -exec rm -rf {} +", DANGER),
    ("find /x \\( -name a -exec rm -rf {} \\; \\)", DANGER),
    # A program the classifier has never met is UNCLASSIFIED: above a known write, below a
    # known danger, and never READ.
    ("frobnicate --all", UNCLASSIFIED),
    ("cp a b && frobnicate", UNCLASSIFIED),
    ("frobnicate && git push", DANGER),
    ("ls && frobnicate", UNCLASSIFIED),
    ("FOO=1 frobnicate", UNCLASSIFIED),
    # A line the lexer cannot parse is UNCLASSIFIED too.
    ("echo 'unterminated", UNCLASSIFIED),
]

# A tool of one person's own: rated only once an extension names it.
PERSONAL_TOOLS = [
    ("acmectl clusters list", UNCLASSIFIED),
    ("acme-view x", UNCLASSIFIED),
    ("python3 /x/report.py fetch --out /x/r.json", RUNS_CODE),
    ("python3 /x/publish_image.py --tag t", RUNS_CODE),
    ("/x/publish_image.py --tag t", UNCLASSIFIED),
    ("python3 -u /x/rating-cli.py 'git status'", RUNS_CODE),
]

EXTENSION = """
from command_parser import DANGER, READ, WRITE, positionals

GENERIC_VERB_CLIS = {"acmectl"}
READ_PROGRAMS = {"acme-view"}
HANDLERS = {"acme": lambda args: READ if positionals(args)[:1] == ["show"] else DANGER}
PUBLISHING_SCRIPTS = {"publish_image.py"}
SCRIPT_HANDLERS = {"report.py": lambda args: WRITE if "--out" in args else READ}
SCRIPT_OUTPUTS = {"report.py": lambda args: args[args.index("--out") + 1] if "--out" in args else None}
READ_ONLY_SCRIPTS = {"/x/rating-cli.py"}
"""

# (command, expected rating) with EXTENSION loaded
EXTENSION_CASES = [
    ("acmectl clusters list", READ),
    ("acmectl clusters delete c", DANGER),
    ("acme-view x", READ),
    ("acme show x", READ),
    ("acme drop x", DANGER),
    ("python3 /x/report.py fetch --out /x/r.json", WRITE),
    (f"python3 /x/report.py fetch --out {scratch}r.json", WRITE),
    ("python3 /x/report.py fetch", READ),
    ("python3 /x/publish_image.py --tag t", DANGER),
    ("uv run /x/publish_image.py --tag t", DANGER),
    ("/x/publish_image.py --tag t", DANGER),
    ("python3.12 publish_image.py", DANGER),
    ("python3 -u publish_image.py", DANGER),
    ("python3 -W ignore publish_image.py --push", DANGER),
    # A read-only script stays a read only while nothing else can run code through Python.
    ("python3 -u /x/rating-cli.py 'git status'", READ),
    ("python3 -u -i /x/rating-cli.py 'git status'", RUNS_CODE),
    ("PYTHONINSPECT=1 python3 /x/rating-cli.py 'git status'", RUNS_CODE),
    ("env PYTHONINSPECT=x python3 /x/rating-cli.py 'git status'", RUNS_CODE),
    ("PYTHONINSPECT= python3 /x/rating-cli.py 'git status'", READ),
    ("PYTHONPATH=pyp python3 /x/rating-cli.py 'git status'", RUNS_CODE),
    ("PYTHONPATH=pyp uv run python3 /x/rating-cli.py 'git status'", RUNS_CODE),
    ("export PYTHONPATH=pyp; python3 /x/rating-cli.py 'git status'", RUNS_CODE),
    # The generic tables still rate what they rated.
    ("git push", DANGER),
    ("ls", READ),
]

# Extensions that fail to load, each leaving every rating UNCLASSIFIED.
BROKEN_EXTENSIONS = {
    "a syntax error": "HANDLERS = {",
    "a program the generic tables rate": "HANDLERS = {'git': lambda args: 'x'}",
    "a read program the generic tables rate": "READ_PROGRAMS = {'rm'}",
    "a program in two tables": "READ_PROGRAMS = {'acme'}\nGENERIC_VERB_CLIS = {'acme'}",
    "a set given as a string": "PUBLISHING_SCRIPTS = 'publish_image.py'",
    "a handler that is no function": "SCRIPT_HANDLERS = {'report.py': 'READ'}",
}

failures = 0


def check(label, got, expected):
    global failures
    ok = got == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label} -> {got}" + ("" if ok else f" (want {expected})"))


def rate_cases(label, cases):
    for command, expected in cases:
        check(f"{label} {command!r}", command_parser.classify_command(command), expected)


def write(directory, name, text):
    path = os.path.join(directory, name)
    with open(path, "w") as f:
        f.write(text)
    return path


def configure_with(directory, extension_text=None, config_text=None):
    """Configure the parser from a config in directory naming an extension with this text."""
    if config_text is None:
        extension = write(directory, "ext.py", extension_text)
        config_text = json.dumps({command_parser.CONFIG_KEY: extension})
    command_parser.configure(write(directory, "config.json", config_text))


def hook(payload):
    output = rate.rated(payload)
    return output and output["hookSpecificOutput"]["updatedInput"]["description"]


with tempfile.TemporaryDirectory() as tmp:
    command_parser.configure(os.path.join(tmp, "no-config.json"))
    check("no config: no error", command_parser.extension_error, None)
    rate_cases("generic", GENERIC_CASES)
    # A quoted `>` is a word wherever it stands: a `$` beside it is no reason to let the
    # lexer take the word for a redirect and drop it.
    check("a quoted > beside a $ stays a word",
          command_parser.parse_line('echo ">$x" f')[0], [["echo", ">$x", "f"]])
    rate_cases("generic", PERSONAL_TOOLS)
    configure_with(tmp, config_text="{}")
    check("config without the key: no error", command_parser.extension_error, None)
    rate_cases("config without the key", PERSONAL_TOOLS[:1])

    configure_with(tmp, EXTENSION)
    check("extension: no error", command_parser.extension_error, None)
    rate_cases("extension", EXTENSION_CASES)
    check("extension: script output", command_parser.SCRIPT_OUTPUTS["report.py"](
        ["fetch", "--out", "/x/r.json"]), "/x/r.json")

    for label, text in BROKEN_EXTENSIONS.items():
        configure_with(tmp, text)
        check(f"broken, {label}: error kept", command_parser.extension_error is not None, True)
        rate_cases(f"broken, {label}", [("ls", UNCLASSIFIED), ("git status", UNCLASSIFIED)])
        check(f"broken, {label}: nothing merged", command_parser.SCRIPT_HANDLERS, {})
    for label, config in (("config that is no JSON", "{"),
                          ("key that is no path", json.dumps({command_parser.CONFIG_KEY: 1})),
                          ("missing extension file",
                           json.dumps({command_parser.CONFIG_KEY: os.path.join(tmp, "nope.py")}))):
        configure_with(tmp, config_text=config)
        rate_cases(f"broken, {label}", [("ls", UNCLASSIFIED)])

    # A later configure starts from the generic tables again.
    command_parser.configure(os.path.join(tmp, "no-config.json"))
    rate_cases("generic again", [("ls", READ)] + PERSONAL_TOOLS)

    # What the hook hands back: the description opens with the rating, once.
    bash = {"tool_name": "Bash", "session_id": "s"}
    check("hook rates the description", hook({**bash, "permission_mode": "default", "tool_input":
          {"command": "ls", "description": "lists files"}}), f"{READ} · lists files")
    check("hook replaces an old rating", hook({**bash, "tool_input":
          {"command": "rm -rf /x", "description": f"{READ} · deletes x"}}), f"{DANGER} · deletes x")
    check("hook rates an empty description", hook({**bash, "tool_input": {"command": "ls"}}), READ)
    # Auto mode refuses a call whose input changed after its review.
    check("hook leaves auto mode alone", rate.rated({**bash, "permission_mode": "auto",
          "tool_input": {"command": "ls", "description": "d"}}), None)
    check("hook leaves other tools alone", rate.rated({"tool_name": "Read",
          "tool_input": {"file_path": "/x"}}), None)

    def raises(command):
        raise RuntimeError("parser bug")

    saved, rate.classify_command = rate.classify_command, raises
    try:
        check("a parser error rates unclassified", hook({**bash, "tool_input":
              {"command": "ls", "description": "d"}}), f"{UNCLASSIFIED} · d")
    finally:
        rate.classify_command = saved

    # Only the rating hook reads the config: importing the parser runs nothing it names,
    # so a process that loads an extension of its own never runs the configured one.
    home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, ".config"))
    ran = os.path.join(tmp, "ran")
    extension = write(tmp, "home-ext.py", f"open({ran!r}, 'w').close()\nREAD_PROGRAMS = {{'acme-view'}}\n")
    write(os.path.join(home, ".config"), "tkay-tools.json",
          json.dumps({command_parser.CONFIG_KEY: extension}))
    child = dict(os.environ, HOME=home, PYTHONDONTWRITEBYTECODE="1")
    here = os.path.dirname(os.path.abspath(__file__))
    imported = subprocess.run(
        [sys.executable, "-c", "import command_parser as p; print(sorted(p.READ_PROGRAMS & {'acme-view'}))"],
        cwd=here, env=child, capture_output=True, text=True)
    check("import loads no extension", (imported.stdout.strip(), os.path.exists(ran)), ("[]", False))
    hooked = subprocess.run(
        [sys.executable, os.path.join(here, "rate.py")], env=child, capture_output=True, text=True,
        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "acme-view x", "description": "d"}}))
    check("the hook rates with the configured extension",
          json.loads(hooked.stdout or "{}").get("hookSpecificOutput", {}).get("updatedInput", {}).get("description"),
          f"{READ} · d")

# changes_only_outside_repos: true only when everything an invocation is known to change
# lies outside every repo - an HTTP write that also saves the reply where it runs is not.
command_parser.load_extension(None)
ONLY_OUTSIDE_CASES = [
    # (program, args, expected)
    ("ls", ["-la"], False),
    ("pkill", ["-f", "server"], True),
    ("curl", ["-X", "POST", "https://h/x"], True),
    ("curl", ["-X", "POST", "https://h/x", "-o", "f"], False),
    ("curl", ["-X", "POST", "https://h/x", "-o", "/dev/null"], True),
    ("curl", ["-X", "POST", "https://h/x", "-O"], False),
    ("wget", ["--body-data", "a", "https://h/x"], False),
    ("wget", ["-O", "-", "--body-data", "a", "https://h/x"], True),
    ("wget", ["--output-document=-", "--body-data", "a", "https://h/x"], True),
    ("wget", ["--post-data", "a", "-O", "/dev/null", "https://h/x"], True),
    ("wget", ["--post-data", "a", "--output-document=/dev/null", "https://h/x"], True),
    ("xh", ["https://h/x", "a=1"], True),
    ("xh", ["https://h/x", "a=1", "--download"], False),
    ("xh", ["https://h/x", "a=1", "-o", "out.json"], False),
    # A file written besides the reply - headers, cookies, a trace, a log, a session - is a
    # local write too, unless it goes to a stream.
    ("curl", ["-X", "POST", "https://h/x", "-D", "h.txt"], False),
    ("curl", ["-X", "POST", "https://h/x", "-D", "-"], True),
    ("curl", ["-X", "POST", "https://h/x", "--dump-header=/dev/stderr"], True),
    ("curl", ["-X", "POST", "https://h/x", "-cjar"], False),
    ("curl", ["-X", "POST", "https://h/x", "--cookie-jar", "jar"], False),
    ("curl", ["-X", "POST", "https://h/x", "--trace-ascii", "t.txt"], False),
    ("curl", ["-X", "POST", "https://h/x", "--stderr", "e.txt"], False),
    ("curl", ["-X", "POST", "https://h/x", "--libcurl", "c.c"], False),
    ("curl", ["-X", "POST", "https://h/x", "--etag-save", "e"], False),
    ("curl", ["-X", "POST", "https://h/x", "--hsts", "h"], False),
    ("curl", ["-X", "POST", "https://h/x", "--alt-svc", "a"], False),
    ("wget", ["-O", "-", "-o", "log.txt", "--body-data", "a", "https://h/x"], False),
    ("wget", ["-O", "-", "-a", "log.txt", "--body-data", "a", "https://h/x"], False),
    ("wget", ["-O", "-", "--save-cookies", "c.txt", "--body-data", "a", "https://h/x"], False),
    ("wget", ["-O", "-", "-o", "/dev/null", "--body-data", "a", "https://h/x"], True),
    ("xh", ["https://h/x", "a=1", "--session=./s.json"], False),
    ("xh", ["https://h/x", "a=1", "--session", "s"], False),
    # Short flags read inside a cluster, as the clients read them.
    ("curl", ["-X", "POST", "https://h/x", "-sSo", "out.json"], False),
    ("curl", ["-X", "POST", "https://h/x", "-sO"], False),
    ("curl", ["-X", "POST", "https://h/x", "-sD", "h.txt"], False),
    ("curl", ["-X", "POST", "https://h/x", "-sDh.txt"], False),
    ("curl", ["-X", "POST", "https://h/x", "-sc", "jar"], False),
    ("curl", ["-X", "POST", "https://h/x", "-sSo", "/dev/null"], True),
    ("curl", ["-X", "POST", "https://h/x", "-sSD", "-"], True),
    ("curl", ["-sX", "POST", "https://h/x"], True),
    ("curl", ["-sSXPOST", "https://h/x"], True),
    ("curl", ["-sX", "GET", "https://h/x"], False),
    ("curl", ["-sX", "POST", "http://localhost:8081/x"], False),
    # A flag's value is never read as a cluster of its own.
    ("curl", ["-X", "POST", "https://h/x", "-H", "-sO"], True),
    ("wget", ["-O", "-", "-qo", "log.txt", "--body-data", "a", "https://h/x"], False),
    ("wget", ["-qO-", "--body-data", "a", "https://h/x"], True),
    ("xh", ["https://h/x", "a=1", "-do", "out"], False),
    ("xh", ["https://h/x", "a=1", "-ho", "out"], False),
]
for prog, args, expected in ONLY_OUTSIDE_CASES:
    check(f"only outside repos: {prog} {' '.join(args)}",
          command_parser.changes_only_outside_repos(prog, args), expected)

# (a cp's arguments, every path it may write)
CP_PATH_CASES = [
    ("a b", ["b"]),
    ("-R a b", ["b"]),
    ("-S z a b", ["b"]),
    ("a b -S z", ["z", "b"]),
    ("a b -bS z", ["z", "b"]),
    ("a b --suffix z", ["z", "b"]),
    ("a b --suf z", ["z", "b"]),
    ("a b --suffix=z", ["b"]),
    ("a b --sparse always", ["always", "b"]),
    ("a b --no-preserve mode -S z", ["z", "mode", "b"]),
    ("a -S z b", ["b"]),
    ("-S z -- a b", ["b"]),
    ("a b -S z --", ["z", "b"]),
    ("-t d a b", ["d", "a", "b"]),
    ("", []),
]
for line, expected in CP_PATH_CASES:
    check(f"cp paths: {line}", command_parser.cp_paths(line.split()), expected)

print(f"\n{'all passed' if not failures else f'{failures} failed'}")
sys.exit(1 if failures else 0)
