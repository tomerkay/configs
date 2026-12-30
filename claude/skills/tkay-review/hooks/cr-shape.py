#!/usr/bin/env python3
"""Stop and PostToolUse hook: sends a reply or a review's file back when a CR's assessment or
one of its tables breaks its shape.

In a reply, it owns an assessment block whose call is one a review gives - a commit's, a
bycatch's or a plan's; a review's own file carries none, since its calls sit in its tables -
and checks it for the frame `frame_checks.py` holds: a known call in its emoji-and-word shape,
no Evidence on the call, no retired field or badge, no emoji before Why Yes or Why Not. Every
other block is left unchecked by any hook.

It also checks every table of a CR - Changes, Goals, Contract, Readiness, Incidents, Design,
Implementation, In short, Bycatch, the two of To do, Was it fixed, Summary, and the Seams and
Version mismatch of a CR over several repos - and of a plan
review, which shares them but for its own In short, its Before it is built and the plan's own
row under its Summary: each opens with the header row the standard gives, and each row is
numbered with its table's letters, or is the Profile row under one in the tables that have one.
A CR over several repos splits each section into an `Across repos` part and a `Repo <repo>`
part per repo, under subheadings of its own; a table under one of them is held as its section's
table. In a table with a Findings and a Blocker column, a row's Blocker must follow from its
Findings: a 🔴, 🟠, 🧪, ⏳ or 🙋 holds the merge, and anything else holds nothing - but for
a commit fixed later, whose 🔴 or 🟠 the later commit holds in its place. A
row of `✨ Gucci` never sits beside a call that asks for work on the history, and a CR's
Changes and Summary are held to their table even when written in an older shape: changes as
`•` paragraphs, or a Summary with a Calls column.

A blocked reply is returned once: on the retry `stop_hook_active` is set and the hook stays
quiet, so it can never hold the session in a loop. With `--write` it checks a review's file
as the Write or the Edit tool leaves it - `cr-<n>.md`, `plan-review-<n>.md` or
`doc-review-<n>.md` - since chat shows only part of a review, and there each To do row must also
have its entry under In detail, headed with the row's own words: a Write from the content its call
carries, and an Edit, whose call carries only the changed lines, from the file itself, the one
file it reads. A fix made through the shell goes unchecked, so a send-back says to fix the
file with Edit. The file stays written, so a check that misfires never stops a review from
landing. A
failure exits 1, which Claude Code reports and ignores - this hook never stops a reply from
ending, or a file from being written, on its own error. `--selftest` runs the cases.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

# The shared module sits beside this script; no bytecode cache is left in the skill.
sys.dont_write_bytecode = True
import frame_checks as frame  # noqa: E402

STANDARD = "the review standard's calls, Profiles and tables, references/code-review.md"
SHAPE = ("each assessment as list items: **Call:** with the call alone, then its Profile with "
         "Evidence, Size and Difficulty; each table with the standard's header row; and each "
         "row's Blocker as its Findings give it")

# Each table: its header row, the letters its rows are numbered with, and whether a row may
# be the unnumbered Profile row under the one above it.
TABLES = {
    "Changes": ("| # | What the change does | What it costs | Work | Findings | Call | Blocker |",
                "CH", True),
    "Goals": ("| # | Goal | How we know | Work | Findings | Call | Blocker |", "G", False),
    "Contract": ("| # | The promise | How we know | Work | Findings | Call | Blocker |", "A|IV",
                 False),
    "Readiness": ("| # | The claim | How we know | Work | Findings | Call | Blocker |",
                  "SE|HA|OP", False),
    "Incidents": ("| # | Incident | The spec says | How we know | Work | Findings | Call | Blocker |",
                  "IN", False),
    "Design": ("| # | Rule | How we know | Work | Findings | Call | Blocker |", "DS", False),
    "Implementation": ("| # | Rule | How we know | Work | Findings | Call | Blocker |", "IM",
                       False),
    "In short": ("| # | What the commit does | Findings | Call | Blocker |", "C", True),
    "🎣 Bycatch": ("| # | What the bycatch is | Findings | Call |", "B", True),
    "Before it merges": ("| # | What to do | Findings | Call | Blocker |", "TD", False),
    "Before it is built": ("| # | What to do | Findings | Call | Blocker |", "TD", False),
    "Optional": ("| # | What to do | Findings | Call |", "TD", False),
    "Was it fixed": ("| # | What was to do | Where | Findings | Call |", "TD", False),
    "Summary": ("| # | Section | Findings | Call | Blocker |", "SC", False),
    "Seams": ("| # | Between | The promise | How we know | Work | Findings | Call | Blocker |", "SM",
              False),
    "Version mismatch": ("| # | The mix | How we know | Work | Findings | Call | Blocker |", "VM",
                         False),
}
# Headings other replies use too: a table under one is held only when it opens the way a CR's
# does.
CR_ONLY = {"Summary": ("| # | Section | Findings |", "| # | Section | Calls |"),
           "Design": "| # | Rule |",
           "Implementation": "| # | Rule |", "Seams": "| # | Between |",
           "Version mismatch": "| # | The mix |", "Changes": "| # | What the change does |"}
# A table that follows the first one under its heading: the plan's own row, below the section
# calls of a plan review's Summary.
LATER_TABLES = {
    "Summary": ("| # | The plan |",
                ("| # | The plan | What it costs | Findings | Call | Blocker |", "P", True)),
}
# The marks in a Findings cell that hold the merge, so its row has a Blocker.
HOLDING_MARKS = ("🔴", "🟠", "🧪", "⏳", "🙋")
# The calls that ask for work on the history - squash, drop, reword, a missing description,
# split - each of which carries the history rule's finding, so never sits beside Gucci.
HISTORY_CALLS = ("🔀", "🗑", "📝", "📭", "🪓")
# The opening of a change written as the paragraph an older standard gave it.
OLD_CHANGE_RE = re.compile(r"^•\s*\*\*CH\d+\*\*")
# A heading a plan review shares with a CR, holding a table of its own there: either shape
# passes, and its own letters number its rows.
PLAN_REVIEW_TABLES = {
    "In short": ("| # | The part | What the plan says | Findings | Call | Blocker |", "T", True),
}
# The letters whose rows may number an item under a row, as **T2.a**.
ITEM_ROW_LETTERS = ("T",)
# A heading of level one to four, so a table under a sub-heading - To do's two, or a CR nested
# in a reply - is held too.
HEADING_RE = re.compile(r"^(#{1,4}) (.+?)\s*$")
# The parts a CR over several repos splits a table's section into, one heading level or more
# below it: a table under one is held as the section's own.
PART_RE = re.compile(r"^(Across repos|Repo \S.*)$")
SEPARATOR_RE = re.compile(r"^\|[\s|:-]+\|$")
# A To do row, and the heading of the entry that explains it under In detail.
TODO_ROW_RE = re.compile(r"^\|\s*\*\*(TD\d+)\*\*\s*\| ([^|]+?)\s*\|")
TODO_ENTRY_RE = re.compile(r"^#{3,4} (TD\d+) · (.+?)\s*$")
REVIEW_FILE_RE = re.compile(r"^(cr|plan-review|doc-review)-\d+\.md$")


def row_re(letters, profile_rows):
    """A row numbered with one of the letters, or - where allowed - the Profile row under it."""
    item = r"(\.[a-z]+)?" if letters in ITEM_ROW_LETTERS else ""
    number = rf"\*\*({letters})\d+{item}\*\*"
    return re.compile(rf"^\|\s*({number})?\s*\|" if profile_rows else rf"^\|\s*{number}\s*\|")


def tables_under(lines, start):
    """The tables between a heading and the next one, each as its stripped rows; none when prose
    comes before the first, so a heading other replies use too holds a CR table only when one
    opens right under it."""
    tables, rows = [], []
    for line in lines[start + 1:]:
        row = line.strip()
        if HEADING_RE.match(row):
            break
        if row.startswith("|"):
            rows.append(row)
        elif rows:
            tables.append(rows)
            rows = []
        elif row and not tables:
            return []
    return tables + [rows] if rows else tables


def cells(row):
    return [cell.strip() for cell in row.strip("|").split("|")]


def row_problems(name, header, rows):
    """Each numbered row whose Findings and Call disagree, or whose Blocker does not follow from
    its Findings, as the standard deduces it."""
    columns = cells(header)
    if "Findings" not in columns or "Call" not in columns:
        return []
    found = []
    findings, call = columns.index("Findings"), columns.index("Call")
    for row in rows:
        values = cells(row)
        if len(values) != len(columns) or not values[0]:
            continue
        if "✨ Gucci" in values[findings] and values[call].startswith(HISTORY_CALLS):
            found.append(f"a row under '{name}' reads ✨ Gucci beside a call that asks for work "
                         f"on the history, which carries its 🟡: `{row}`")
        if columns[-1] != "Blocker":
            continue
        holds = any(mark in values[findings] for mark in HOLDING_MARKS)
        blocker = values[-1]
        if holds and blocker == "-" and not values[call].startswith("👌"):
            found.append(f"a row under '{name}' has {values[findings]} in Findings and no "
                         f"Blocker: `{row}`")
        elif not holds and blocker != "-":
            found.append(f"a row under '{name}' has a Blocker its Findings do not give: `{row}`")
    return found


def check_table(name, rows, want, letters, profile_rows):
    found = []
    if rows[0] != want:
        found.append(f"the table under '{name}' opens with `{rows[0]}`, not `{want}`")
    numbered = row_re(letters, profile_rows)
    body = [row for row in rows[1:] if not SEPARATOR_RE.match(row)]
    found += [f"a row under '{name}' is not numbered **{letters.replace('|', '<n>** or **')}<n>**: `{row}`"
              for row in body if not numbered.match(row)]
    return found + row_problems(name, rows[0], body)


def table_problems(lines):
    """Each CR table whose header, row numbers or Blockers depart from the standard."""
    found = []
    owner = None  # the CR table heading, and its level, that the parts below it split
    for i, line in enumerate(lines):
        heading = HEADING_RE.match(line)
        if not heading:
            continue
        level, title = len(heading.group(1)), heading.group(2)
        if title in TABLES:
            owner = (title, level)
        elif not (owner and level > owner[1] and PART_RE.match(title)):
            owner = None
        if owner is None:
            continue
        name = owner[0]
        if name == "Changes":
            opening = next((row.strip() for row in lines[i + 1:] if row.strip()), "")
            if OLD_CHANGE_RE.match(opening):
                found.append(f"the changes under '{name}' are `•` paragraphs, not the table: "
                             f"`{opening}`")
                continue
        tables = tables_under(lines, i)
        if not tables or not tables[0][0].startswith(CR_ONLY.get(name, "|")):
            continue
        want, letters, profile_rows = TABLES[name]
        plan = PLAN_REVIEW_TABLES.get(name)
        if plan and tables[0][0] == plan[0]:
            want, letters, profile_rows = plan
        found += check_table(name, tables[0], want, letters, profile_rows)
        later = LATER_TABLES.get(name)
        for rows in tables[1:]:
            if later and rows[0].startswith(later[0]):
                found += check_table(name, rows, *later[1])
    return found


def todo_entry_problems(lines):
    """Each row of a review file's To do with no entry of its own words under In detail. Only
    a file is held to it, since a reply may quote the tables alone."""
    rows, entries, in_todo = {}, {}, False
    for line in lines:
        heading = HEADING_RE.match(line)
        if heading and len(heading.group(1)) == 1:
            in_todo = heading.group(2) == "To do"
        if not in_todo:
            continue
        row, entry = TODO_ROW_RE.match(line.strip()), TODO_ENTRY_RE.match(line)
        if row:
            rows[row.group(1)] = row.group(2)
        elif entry:
            entries[entry.group(1)] = entry.group(2)
    return [f"{number} has no entry under To do's In detail headed `### {number} · {title}`"
            for number, title in rows.items() if entries.get(number) != title]


def problems(text):
    found = []
    lines = frame.prose_lines(text)
    for block in frame.split(lines)[1]:
        if frame.owned_by_cr(block):
            found += frame.frame_problems(block)
    return found + table_problems(lines)


def write_reason(payload):
    """The reason a review file a Write or an Edit just left goes back, or None when it holds."""
    tool, tool_input = payload.get("tool_name"), payload.get("tool_input")
    if tool not in ("Write", "Edit") or not isinstance(tool_input, dict):
        return None
    path = tool_input.get("file_path")
    if not isinstance(path, str) or not REVIEW_FILE_RE.match(os.path.basename(path)):
        return None
    content = tool_input.get("content") if tool == "Write" else edited_file(path)
    if not isinstance(content, str):
        return None
    found = problems(content) + todo_entry_problems(frame.prose_lines(content))
    if not found:
        return None
    return (f"The review file {path} breaks {STANDARD}: " + "; ".join(found)
            + ". Fix only those lines or rows in the file, in place, with the Edit tool and "
            + "never through the shell, so this check reads the fix too. A corrected line "
            + f"reads as {SHAPE}.")


def edited_file(path):
    """The review file as an Edit left it, or None when it cannot be read."""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def run_write():
    reason = write_reason(json.load(sys.stdin))
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}))


def selftest():
    commit = ("- **Call:** ✅ Ship it\n"
              "- **Commit:** **Evidence:** VERIFIED · **Size:** small · **Difficulty:** easy\n")
    commits_table = ("| # | What the commit does | Findings | Call | Blocker |\n"
                     "|---|---|---|---|---|\n"
                     "| **C1** | adds a check | ✨ Gucci | ✅ Ship it | - |\n"
                     "| | **Evidence:** VERIFIED · **Size:** small · **Difficulty:** easy | | | |\n")
    bycatch_table = ("| # | What the bycatch is | Findings | Call |\n|---|---|---|---|\n"
                     "| **B1** | a stale doc (`README.md`) | 🟡 1 | ⏸ Leave for now (scope) |\n"
                     "| | **Evidence:** VERIFIED · **Size:** small · **Difficulty:** easy | "
                     "**Fix 🟡:** reword it | |\n")
    change = ("- **Call:** ✅ Do it · **Evidence:** LIKELY\n"
              "- **Effect:** adds a retry to the upload\n"
              "- **Profile:** **Evidence:** VERIFIED · **Size:** small · **Difficulty:** easy\n")
    goals_header = ("| # | Goal | How we know | Work | Findings | Call | Blocker |\n"
                    "|---|---|---|---|---|---|---|\n")
    rule_header = ("| # | Rule | How we know | Work | Findings | Call | Blocker |\n"
                   "|---|---|---|---|---|---|---|\n")
    todo_header = ("| # | What to do | Findings | Call | Blocker |\n"
                   "|---|---|---|---|---|\n")
    old_todo_header = ("| # | What to do | Where | Findings | Call | Fix Profile | Blocker |\n"
                       "|---|---|---|---|---|---|---|\n")
    todo = (f"# To do\n\n## In short\n\n### Before it merges\n\n{todo_header}"
            "| **TD1** | Stop retries | 🔴 1 | 🔧 Fix | ⛔ Hard: code |\n\n"
            "### Optional\n\n| # | What to do | Findings | Call |\n|---|---|---|---|\n"
            "| **TD2** | Rename a flag | ⚪ 1 | 🔧 Fix (rename) |\n\n"
            "## In detail\n\n### TD1 · Stop retries\n\n- **Why it matters:** they pile up.\n"
            "- **Details:** **F1** in **C3** · **Evidence:** CONFIDENT · **Size:** small · "
            "**Difficulty:** easy\n\n### TD2 · Rename a flag\n\n- **Why it matters:** x\n")
    changes_table = ("| # | What the change does | What it costs | Work | Findings | Call | Blocker |\n"
                     "|---|---|---|---|---|---|---|\n"
                     "| **CH1** | caps retries | none | **C1**, **C2** | 🔴 1 | 🔧 Needs fixes (**C2**) | "
                     "⛔ Hard: code |\n"
                     "| | **Evidence:** CONFIDENT · **Size:** small · **Difficulty:** easy | | | | | |\n")
    plan_parts_header = ("| # | The part | What the plan says | Findings | Call | Blocker |\n"
                         "|---|---|---|---|---|---|\n")
    plan_summary = ("# Summary\n\n| # | Section | Findings | Call | Blocker |\n|---|---|---|---|---|\n"
                    "| **SC1** | Against the plan template | 🟠 1 | 🔧 Needs fix | ⛔ Hard: design |\n\n"
                    "| # | The plan | What it costs | Findings | Call | Blocker |\n"
                    "|---|---|---|---|---|---|\n"
                    "| **P1** | caps retries | none | 🟠 1 | 🔧 Build after fixes (T6) | ⛔ Hard: design |\n"
                    "| | **Evidence:** LIKELY · **Size:** medium · **Difficulty:** hard | | x | | |\n")
    cases = [
        ("a commit's call alone", commit, False),
        ("an Evidence on a commit's call",
         commit.replace("✅ Ship it", "✅ Ship it · **Evidence:** CONFIDENT"), True),
        ("the retired How sure field on a commit",
         commit.replace("**Evidence:**", "**How sure:**"), True),
        ("a CR's Close call with an Evidence",
         commit.replace("✅ Ship it", "⚖️ Close call · **Evidence:** LIKELY"), True),
        ("a commit call with a reason and the badge",
         commit.replace("✅ Ship it", "🔧 Needs change (one line) (🍰 No brainer)"), False),
        ("an Evidence on a Needs test call",
         commit.replace("✅ Ship it", "🧪 Needs test (the nightly suite) · **Evidence:** CONFIDENT"),
         True),
        ("an Evidence on the branch call that waits for tests",
         commit.replace("✅ Ship it", "🧪 Merge after tests (1) · **Evidence:** LIKELY"), True),
        ("an Evidence on the branch call that waits for the work",
         commit.replace("✅ Ship it", "⏳ Finish the work first (G3) · **Evidence:** LIKELY"),
         True),
        ("a commit that waits on my call",
         commit.replace("✅ Ship it", "🙋 Needs your call (required or defaulted)"), False),
        ("a commit with nothing under its subject line",
         commit.replace("✅ Ship it", "📭 Missing description"), False),
        ("an Evidence on the call of a commit with no description",
         commit.replace("✅ Ship it", "📭 Missing description · **Evidence:** LIKELY"), True),
        ("an Evidence on the branch call that waits on my call",
         commit.replace("✅ Ship it", "🙋 Merge after your call (TD1) · **Evidence:** LIKELY"),
         True),
        ("bycatch calls",
         "- **Call:** 🗑 Drop\n- **Call:** 🗑️ Drop\n"
         "- **Call:** ⏸ Leave for now (out of scope)\n- **Call:** 🔧 Add fix\n"
         "- **Call:** 🧪 Run it\n", False),
        ("an Evidence on a bycatch Run it call",
         commit.replace("✅ Ship it", "🧪 Run it · **Evidence:** LIKELY"), True),
        ("plan calls",
         "- **Call:** ✅ Build it\n- **Call:** 🔧 Build after fixes (Section 5)\n"
         "- **Call:** 🧪 Build after a spike (the cache hit rate)\n"
         "- **Call:** ❌ Back to design (the architecture)\n", False),
        ("an Evidence on a plan's call",
         commit.replace("✅ Ship it", "✅ Build it · **Evidence:** CONFIDENT"), True),
        ("a change's block is the reply hook's", change, False),
        ("plain text", "no assessment here\n", False),
        ("the Changes table in shape", f"# Changes\n\n{changes_table}", False),
        ("the Changes table without its cost column",
         "# Changes\n\n| # | What the change does | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|\n| **CH1** | x | **C1** | ✨ Gucci | ✅ Keep it | - |\n", True),
        ("changes written as the older paragraphs",
         "# Changes\n\n• **CH1** caps retries\n✅ Keep it\n**Work:** **C1**\n", True),
        ("a Changes heading over prose that is no change is left alone",
         "## Changes\n\nA few edits to the docs.\n", False),
        ("a Changes table that is not a CR's is left alone",
         "## Changes\n\n| # | File | Lines |\n|---|---|---|\n| 1 | a.py | 4 |\n", False),
        ("the In short table in shape", f"# Commits\n\n## In short\n\n{commits_table}", False),
        ("the In short table with made-up columns",
         "## In short\n\n| # | Commit | Notes |\n|---|---|---|\n| **C1** | x | y |\n", True),
        ("an In short row numbered without its C",
         f"## In short\n\n{commits_table}| **2** | a fix | ✨ Gucci | ✅ Ship it | - |\n", True),
        ("an In short table without its Blocker column",
         "## In short\n\n| # | What the commit does | Findings | Call |\n|---|---|---|---|\n"
         "| **C1** | adds a check | ✨ Gucci | ✅ Ship it |\n", True),
        ("an In short table under prose is another reply's",
         "## In short\n\nThe gist.\n\n| # | Commit | Notes |\n|---|---|---|\n| 1 | x | y |\n",
         False),
        ("a commit with a red finding and no Blocker",
         f"## In short\n\n{commits_table}| **C2** | a fix | 🔴 1 | 🔧 Needs change (x) | - |\n",
         True),
        ("a commit fixed later keeps its finding with no Blocker",
         f"## In short\n\n{commits_table}"
         "| **C2** | a fix | 🔴 1 | 👌 Fixed later (by `abc`) | - |\n", False),
        ("a commit with only a nit and a Blocker",
         f"## In short\n\n{commits_table}| **C2** | a fix | ⚪ 1 | ✅ Ship it | ⛔ Hard: code |\n",
         True),
        ("a commit to squash reading Gucci",
         f"## In short\n\n{commits_table}"
         "| **C2** | a typo fix | ✨ Gucci | 🔀 Squash into `abc` (fixes it, keep its message) | - |\n",
         True),
        ("a commit to squash carrying its yellow",
         f"## In short\n\n{commits_table}"
         "| **C2** | a typo fix | 🟡 1 | 🔀 Squash into `abc` (fixes it, keep its message) | - |\n",
         False),
        ("the git row reading Gucci beside a squash",
         f"# Implementation\n\n{rule_header}"
         "| **IM11** | clean git history | read | **C2** | ✨ Gucci | 🔀 Fold **C2** into **C1** | - |\n",
         True),
        ("a commit to drop holds nothing",
         f"## In short\n\n{commits_table}| **C2** | a fix | 🟡 1 | 🗑 Drop (x) | - |\n", False),
        ("a commit to drop with a Blocker",
         f"## In short\n\n{commits_table}| **C2** | a fix | 🟡 1 | 🗑 Drop (x) | ⛔ Hard: drop |\n",
         True),
        ("a change to carve out holds nothing",
         f"# Changes\n\n{changes_table}"
         "| **CH2** | x | none | **C1** | ✨ Gucci | ✂️ Carve out (x) | - |\n",
         False),
        ("a change to carve out with a Blocker",
         f"# Changes\n\n{changes_table}"
         "| **CH2** | x | none | **C1** | ✨ Gucci | ✂️ Carve out (x) | 🚧 Soft: carve out |\n",
         True),
        ("a close call holds the merge by its mark",
         f"# Changes\n\n{changes_table}"
         "| **CH2** | x | none | **C1** | 🙋 1 | ⚖️ Close call | ⛔ Hard: decision |\n",
         False),
        ("a decision with no Blocker",
         f"# Changes\n\n{changes_table}"
         "| **CH2** | x | none | **C1** | 🙋 1 | ⚖️ Close call | - |\n",
         True),
        ("the goals table in shape",
         f"# Goals\n\n{goals_header}"
         "| **G1** | users see no error | the retry test | **C2** | ✨ Gucci | ✅ Met | - |\n"
         "| **G2** | an alert | - | not built: a rule | ⏳ 1 | ⏳ Not reached (x) | ⛔ Hard: code |\n",
         False),
        ("a goal not built with no Blocker",
         f"# Goals\n\n{goals_header}"
         "| **G1** | an alert | - | not built: a rule | ⏳ 1 | ⏳ Not reached (x) | - |\n", True),
        ("a goals table without its Findings column",
         "# Goals\n\n| # | Goal | How we know | Work | Call | Blocker |\n|---|---|---|---|---|---|\n"
         "| **G1** | users see no error | the retry test | **C2** | ✅ Met | - |\n", True),
        ("a contract table with an API and an invariant row",
         "# Contract\n\n| # | The promise | How we know | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|\n"
         "| **A1** | a header | read | **C3** | ✨ Gucci | ✅ Additive | - |\n"
         "| **IV1** | one retry | the test | **C2** | ✨ Gucci | ✅ Met | - |\n", False),
        ("the incidents table in shape",
         "# Incidents\n\n| # | Incident | The spec says | How we know | Work | Findings | Call | "
         "Blocker |\n|---|---|---|---|---|---|---|---|\n"
         "| **IN1** | a hung pool | Solved | the test | **C1** | ✨ Gucci | ✅ Met | - |\n", False),
        ("the design table in shape",
         f"# Design\n\n{rule_header}"
         "| **DS1** | responsibilities | read | **C1** | 🟠 1 | 🔧 Needs fix (**C1**) | ⛔ Hard: code |\n"
         "| **DS5** | one result | no multi-step write | - | ➖ Irrelevant | - | - |\n", False),
        ("the implementation table in shape",
         f"# Implementation\n\n{rule_header}"
         "| **IM4** | comments | read | **C1** | ⚪ 1 | ✅ Holds | - |\n", False),
        ("an implementation row numbered as a design row",
         f"# Implementation\n\n{rule_header}"
         "| **DS4** | comments | read | **C1** | ✨ Gucci | ✅ Holds | - |\n", True),
        ("the old code quality heading is no longer a CR table",
         f"# Code quality\n\n{rule_header}"
         "| **CQ1** | comments | read | **C1** | ✨ Gucci | ✅ Holds | - |\n", False),
        ("a Design table that is not a CR's is left alone",
         "## Design\n\n| # | Option | Cost |\n|---|---|---|\n| 1 | a cache | low |\n", False),
        ("a goals row with another table's letter",
         f"# Goals\n\n{goals_header}"
         "| **A1** | users see no error | the retry test | **C2** | ✨ Gucci | ✅ Met | - |\n", True),
        ("a goals row with no number, which only a two-row table allows",
         f"# Goals\n\n{goals_header}"
         "| | users see no error | the retry test | **C2** | ✨ Gucci | ✅ Met | - |\n", True),
        ("the To do tables in shape",
         todo, False),
        ("a To do table with the old Where and Fix Profile columns",
         f"# To do\n\n## Before it merges\n\n{old_todo_header}"
         "| **TD1** | stop retries | **C3** | 🔴 1 | 🔧 Fix | x | ⛔ Hard: code |\n", True),
        ("the In short of To do is not held to the commits' table",
         f"# To do\n\n## In short\n\n### Before it merges\n\n{todo_header}"
         "| **TD1** | stop retries | 🔴 1 | 🔧 Fix | - |\n", True),
        ("a To do table with the old Who column",
         "## Before it merges\n\n| # | What to do | Where | Who | Fix Profile | Blocker |\n"
         "|---|---|---|---|---|---|\n| **TD1** | stop retries | **C3** | 🔧 Fix | x | ⛔ Hard: code |\n",
         True),
        ("a Before it merges table whose Blocker is not the last column",
         "## Before it merges\n\n| # | What to do | Findings | Blocker | Call |\n"
         "|---|---|---|---|---|\n"
         "| **TD1** | stop retries | 🔴 1 | ⛔ Hard: code | 🔧 Fix |\n", True),
        ("an Optional table with a Blocker column",
         "## Optional\n\n| # | What to do | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|\n| **TD2** | rename | ⚪ 1 | 🔧 Fix | - |\n", True),
        ("the Was it fixed table in shape",
         "# Was it fixed\n\n| # | What was to do | Where | Findings | Call |\n|---|---|---|---|---|\n"
         "| **TD1** | stop retries | **C3** | 🔴 1 | ✅ Done (**C6**) |\n", False),
        ("a Was it fixed table with the old Now column",
         "# Was it fixed\n\n| # | What was to do | Where | Now |\n|---|---|---|---|\n"
         "| **TD1** | stop retries | **C3** | ✅ Done (**C6**) |\n", True),
        ("the Summary table in shape",
         "# Summary\n\n| # | Section | Findings | Call | Blocker |\n|---|---|---|---|---|\n"
         "| **SC1** | Commits | 🔴 1 | 🔧 Needs change | ⛔ Hard: code |\n"
         "| **SC2** | Incidents | ➖ Irrelevant | - | - |\n", False),
        ("a Summary table with the old Calls column",
         "# Summary\n\n| # | Section | Calls | Blocker |\n|---|---|---|---|\n"
         "| **SC1** | Commits | 🔧 Needs change 1 | ⛔ Hard: code |\n", True),
        ("a plan review's Summary with its plan row in shape", plan_summary, False),
        ("a plan row numbered as a section call",
         plan_summary.replace("| **P1** |", "| **SC2** |"), True),
        ("a plan row with no Blocker for its orange",
         plan_summary.replace("| ⛔ Hard: design |\n| |", "| - |\n| |"), True),
        ("a plan review's In short table in shape",
         f"## In short\n\n{plan_parts_header}"
         "| **T7** | The fix | a timeout | 🟠 1 | 🔧 Needs fix (x) | ⛔ Hard: design |\n"
         "| | | **Evidence:** LIKELY · **Size:** small · **Difficulty:** easy | | | |\n", False),
        ("a plan review's In short row numbered as a commit",
         f"## In short\n\n{plan_parts_header}"
         "| **C6** | The fix | a timeout | ✨ Gucci | ✅ Holds | - |\n", True),
        ("a plan review's row for one item of a part",
         f"## In short\n\n{plan_parts_header}"
         "| **T2** | Goals | two goals | ✨ Gucci | ✅ Holds | - |\n"
         "| **T2.a** | Goal: no hung requests | a timeout test | ✨ Gucci | ✅ Holds | - |\n", False),
        ("a plan review's row for the plan as a whole",
         f"## In short\n\n{plan_parts_header}"
         "| **T0** | The plan as a whole | a dated line | 🟡 1 | ✅ Holds | - |\n", False),
        ("an item row whose letter is missing",
         f"## In short\n\n{plan_parts_header}"
         "| **T2.** | Goal: no hung requests | a timeout test | ✨ Gucci | ✅ Holds | - |\n", True),
        ("an item row in a CR's In short table",
         "## In short\n\n| # | What the commit does | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|\n| **C1.a** | a fix | ✨ Gucci | ✅ Ship it | - |\n", True),
        ("a plan review's Before it is built table in shape",
         f"## Before it is built\n\n{todo_header}"
         "| **TD1** | one source | 🟠 1 | 🔧 Fix (plan) | ⛔ Hard: design |\n", False),
        ("a Summary table that is not a CR's is left alone",
         "## Summary\n\n| # | What changed | Where |\n|---|---|---|\n| 1 | a hook | x |\n", False),
        ("an empty section's line is no table", "# Incidents\n\nThe spec states no incidents.\n",
         False),
        ("the bycatch table in shape", f"# 🎣 Bycatch\n\n{bycatch_table}", False),
        ("a CR nested a level down keeps its tables",
         f"## 🎣 Bycatch\n\n{bycatch_table}", False),
        ("the bycatch table with made-up columns",
         "# 🎣 Bycatch\n\n| # | What | Where |\n|---|---|---|\n| **B1** | a folder | x |\n", True),
        ("a bycatch row numbered without its B",
         f"# 🎣 Bycatch\n\n{bycatch_table}| **2** | a doc | 🟡 1 | ⏸ Leave for now |\n", True),
        ("a red bycatch row holds nothing, so it has no Blocker column",
         f"# 🎣 Bycatch\n\n{bycatch_table}| **B2** | a bug | 🔴 1 | 🔧 Add fix |\n", False),
        ("no bycatch, no table", "# 🎣 Bycatch\n\nNo bycatch.\n", False),
        ("the seams table in shape",
         "# Seams\n\n| # | Between | The promise | How we know | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|---|\n"
         "| **SM1** | a and b | a flag | read | a **C2** | ✨ Gucci | ✅ Met | - |\n", False),
        ("a seams row numbered as a contract row",
         "# Seams\n\n| # | Between | The promise | How we know | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|---|\n"
         "| **A1** | a and b | a flag | read | a **C2** | ✨ Gucci | ✅ Met | - |\n", True),
        ("a seams table without its Findings column",
         "# Seams\n\n| # | Between | The promise | How we know | Work | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|\n"
         "| **SM1** | a and b | a flag | read | a **C2** | ✅ Met | - |\n", True),
        ("the version mismatch table in shape",
         "# Version mismatch\n\n| # | The mix | How we know | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|\n"
         "| **VM1** | **SM1**, new a, old b, rollout | read | **SF1** | 🔴 1 | ❌ Missed (x) | "
         "⛔ Hard: code |\n", False),
        ("a version mismatch row with no number",
         "# Version mismatch\n\n| # | The mix | How we know | Work | Findings | Call | Blocker |\n"
         "|---|---|---|---|---|---|---|\n"
         "| | new a, old b, rollout | read | **SF1** | ✨ Gucci | ✅ Met | - |\n", True),
        ("a Seams table that is not a CR's is left alone",
         "## Seams\n\n| # | Fabric | Width |\n|---|---|---|\n| 1 | linen | 2 cm |\n", False),
        ("a Version mismatch table that is not a CR's is left alone",
         "## Version mismatch\n\n| # | Library | Pinned |\n|---|---|---|\n"
         "| 1 | numpy | 1.26 |\n", False),
        ("a Goals table under a repo's part is held to the Goals header",
         "# Goals\n\n## Repo a\n\n| # | Goal | Work |\n|---|---|---|\n| **G1** | x | y |\n",
         True),
        ("a Goals table under the Across repos part passes",
         f"# Goals\n\n## Across repos\n\n{goals_header}"
         "| **G1** | x | read | a **C1**, b **C2** | ✨ Gucci | ✅ Met | - |\n\n"
         f"## Repo b\n\n{goals_header}"
         "| **G2** | y | read | **C2** | ✨ Gucci | ✅ Met | - |\n", False),
        ("a To do row under a repo's part inside Before it merges is held",
         f"### Before it merges\n\n#### Repo a\n\n{todo_header}"
         "| 1 | fix it | 🔴 1 | 🔧 Fix | ⛔ Hard: code |\n", True),
        ("a Before it merges table under any other heading is still held",
         f"# To do\n\n## Repo a\n\n### Before it merges\n\n{todo_header}"
         "| 1 | fix it | 🔴 1 | 🔧 Fix | ⛔ Hard: code |\n", True),
        ("a table under another heading inside a CR section is left alone",
         "# Goals\n\n## Notes\n\n| # | Fabric | Width |\n|---|---|---|\n| 1 | linen | 2 cm |\n",
         False),
        ("a Repo heading outside a CR section is left alone",
         "# Notes\n\n## Repo a\n\n| # | Fabric | Width |\n|---|---|---|\n| 1 | linen | 2 cm |\n",
         False),
        ("a table inside a fence is an example",
         "```\n# 🎣 Bycatch\n\n| # | What | Where |\n```\n", False),
    ]
    ok = True
    for name, text, expect_block in cases:
        got = bool(problems(text))
        if got != expect_block:
            ok = False
            print(f"FAIL {name}: blocked={got}, expected {expect_block}: {problems(text)}")
    bad = commit.replace("✅ Ship it", "✅ Ship it · **Evidence:** CONFIDENT")
    for name, payload, expect_output in [
        ("retry is never blocked", {"stop_hook_active": True,
                                    "last_assistant_message": bad}, False),
        ("bad reply is blocked", {"stop_hook_active": False,
                                  "last_assistant_message": bad}, True),
    ]:
        if bool(frame.run_payload(problems, payload)) != expect_output:
            ok = False
            print(f"FAIL {name}")
    def write(path, content, tool="Write", field="content"):
        return {"tool_name": tool, "tool_input": {"file_path": path, field: content}}

    bad_table = "# Goals\n\n| # | Goal | Work |\n|---|---|---|\n| **G1** | x | y |\n"
    for name, payload, expect_reason in [
        ("a review file with a broken table goes back",
         write("/s/cr-3.md", bad_table), True),
        ("a plan review file is checked too", write("/s/plan-review-1.md", bad), True),
        ("a doc review file is checked too", write("/s/doc-review-12.md", bad_table), True),
        ("a review file in shape passes",
         write("/s/cr-3.md", f"# Commits\n\n## In short\n\n{commits_table}"), False),
        ("any other file is left alone", write("/s/notes.md", bad_table), False),
        ("a name that only starts like a review file is left alone",
         write("/s/cr-3.md.bak", bad_table), False),
        ("a payload with no content is left alone",
         {"tool_name": "Write", "tool_input": {"file_path": "/s/cr-3.md"}}, False),
        ("an Edit of a review file that cannot be read is left alone",
         write("/s/cr-3.md", "x", "Edit", "new_string"), False),
        ("another tool is left alone", write("/s/cr-3.md", bad_table, "Read"), False),
        ("a file whose every To do row has its entry passes", write("/s/cr-3.md", todo), False),
        ("a To do row with no entry goes back",
         write("/s/cr-3.md", todo.split("### TD2 ·")[0]), True),
        ("an entry whose title is not its row's goes back",
         write("/s/cr-3.md", todo.replace("### TD1 · Stop retries", "### TD1 · Retries")), True),
        ("an entry a level down, under a repo's part, counts",
         write("/s/cr-3.md", todo.replace("### TD", "#### TD")), False),
        ("a TD row outside To do needs no entry",
         write("/s/cr-3.md", "# Was it fixed\n\n| # | What was to do | Where | Findings | Call |\n"
               "|---|---|---|---|---|\n| **TD1** | stop retries | **C3** | 🔴 1 | ✅ Done (**C6**) |\n"),
         False),
    ]:
        if bool(write_reason(payload)) != expect_reason:
            ok = False
            print(f"FAIL {name}")
    # An Edit carries only the changed lines, so the file it left is what is checked.
    with tempfile.TemporaryDirectory() as folder:
        for name, text, expect_reason in [
            ("an Edit that leaves a broken table goes back", bad_table, True),
            ("an Edit that leaves the file in shape passes",
             f"# Commits\n\n## In short\n\n{commits_table}", False),
        ]:
            path = os.path.join(folder, "cr-3.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            if bool(write_reason(write(path, "x", "Edit", "new_string"))) != expect_reason:
                ok = False
                print(f"FAIL {name}")
    # The hook itself, as the harness runs it, so the entry point's flag is covered too.
    run = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--write"],
                         input=json.dumps(write("/s/cr-3.md", bad_table)),
                         capture_output=True, text=True, timeout=10)
    if json.loads(run.stdout or "{}").get("decision") != "block":
        ok = False
        print("FAIL a broken review file is sent back as a block decision")
    print("selftest: ok" if ok else "selftest: FAILED")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    try:
        if sys.argv[1:] == ["--write"]:
            run_write()
        else:
            frame.run(problems, STANDARD, SHAPE)
    except Exception as exc:
        print(f"cr-shape: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
