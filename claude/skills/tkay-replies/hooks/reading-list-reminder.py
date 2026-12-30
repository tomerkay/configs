#!/usr/bin/env python3
"""UserPromptSubmit hook: reminds of references/reading-list.md when a prompt looks like several items.

A prompt looks like several items when, outside code fences, it holds two or more numbered
item markers with different numbers - `1)`, `2.` - or two or more question marks that end a
sentence. Then the hook adds one line of context: write the reading list as the turn's first
text, before any tool call, and answer each item under its own R<n> after the work. The
model still judges whether the message could be misread,
one item or many; the hook only puts the rule beside the prompt, where a reminder loaded at
session start is thousands of tokens away.

A message another agent sends, a subagent's report included, reaches this hook as a prompt,
between `<agent-message>` tags; what stands between them is not read.

It decides from the prompt alone and prints nothing on any other prompt. A failure exits 1,
which Claude Code reports and ignores - this hook never blocks a prompt on its own error.
`--selftest` runs the cases.
"""

import io
import json
import re
import sys

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
# An item marker opens a line or follows a space, so a version such as 1.2 or a time such as
# 10.30 is no marker.
ITEM_RE = re.compile(r"(?:^|\s)(\d{1,2})[.)](?=\s)")
# A question mark inside a URL's query string is followed by a character, never a space.
QUESTION_RE = re.compile(r"\?+(?=\s|$)")
# Claude Code indents every line of the message, so a closing tag that opens a line is its own.
AGENT_MESSAGE_RE = re.compile(r"^<agent-message\b.*?^</agent-message>", re.MULTILINE | re.DOTALL)

REMINDER = ("This message looks like several items. If what you take from it could differ "
            "from what was meant, the reply's first text, before any tool call, is the reading "
            "list, and each item is then answered under its own R<n> after the work, as the "
            "tkay-replies skill's references/reading-list.md says.")


def prose(text):
    lines, fence = [], None
    for line in text.splitlines():
        match = FENCE_RE.match(line)
        if fence is None and match:
            fence = match.group(1)
        elif fence is not None and match and match.group(1).startswith(fence[0]) \
                and len(match.group(1)) >= len(fence):
            fence = None
        elif fence is None:
            lines.append(line)
    return "\n".join(lines)


def looks_like_several_items(prompt):
    text = prose(AGENT_MESSAGE_RE.sub("", prompt))
    numbers = {int(n) for n in ITEM_RE.findall(text)}
    return len(numbers) >= 2 or len(QUESTION_RE.findall(text)) >= 2


def main():
    payload = json.load(sys.stdin)
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not looks_like_several_items(prompt):
        return
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                             "additionalContext": REMINDER}}))


def selftest():
    cases = [
        ("numbered items", "1) roll it 2) who owns it 3) any stale boards", True),
        ("numbered items on their own lines", "1. roll it\n2. find the owner\n", True),
        ("two questions", "is it merged? who owns toolcall-penalties?", True),
        ("one question", "this happens too much - how come?", False),
        ("answers by Q number", "q1 and q2 yes", False),
        ("one numbered item", "1) roll it", False),
        ("the same number twice", "step 1) and again step 1) here", False),
        ("a version and a time", "bump to 1.2 at 10.30 today", False),
        ("a URL's query string", "read https://x/a?b=1 and https://x/c?d=2 please", False),
        ("items inside a code fence are an example",
         "why does this fail?\n```\n1) a\n2) b\n```\n", False),
        ("items after a closed fence count", "```\nls\n```\n1) a\n2) b\n", True),
        ("a question that ends the prompt", "merged? and the owner?", True),
        ("a subagent's report is no prompt of mine",
         'Another Claude session sent a message:\n<agent-message from="a1">\n  1. one\n'
         "  2. two\n  </agent-message>\n  ```\n  is it? was it?\n</agent-message>\n", False),
        ("items beside a subagent's report count",
         '<agent-message from="a1">\n  1. one\n</agent-message>\nmerged? and the owner?', True),
    ]
    ok = True
    for name, prompt, expect in cases:
        got = looks_like_several_items(prompt)
        if got != expect:
            ok = False
            print(f"FAIL {name}: reminded={got}, expected {expect}")
    for name, payload, expect_output in [
        ("several items get the reminder", {"prompt": "1) a 2) b"}, True),
        ("one item is quiet", {"prompt": "roll it"}, False),
        ("missing prompt is quiet", {}, False),
    ]:
        stdin, stdout = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(json.dumps(payload)), io.StringIO()
        try:
            main()
            out = sys.stdout.getvalue()
        finally:
            sys.stdin, sys.stdout = stdin, stdout
        if bool(out) != expect_output or (
                out and json.loads(out)["hookSpecificOutput"]["additionalContext"] != REMINDER):
            ok = False
            print(f"FAIL {name}: output={out!r}")
    # Exit 2 from a UserPromptSubmit hook blocks the prompt, so a bad payload must exit 1.
    import subprocess
    run = subprocess.run([sys.executable, __file__], input="not json", capture_output=True,
                         text=True, timeout=10)
    if run.returncode != 1 or run.stdout:
        ok = False
        print(f"FAIL a bad payload exits 1 with no output: exit={run.returncode}, "
              f"stdout={run.stdout!r}")
    print("selftest: ok" if ok else "selftest: FAILED")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    try:
        main()
    except Exception as exc:
        print(f"reading-list-reminder: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
