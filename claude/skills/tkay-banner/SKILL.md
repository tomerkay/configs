---
name: tkay-banner
description: A status line for Claude Code, the banner under the prompt that shows the session at a glance - where it runs, on which model, and what it has used so far. Use when asked to set up, install, use, update or remove this banner or status line, or when it shows nothing or an error.
---

# The banner

`scripts/banner.sh` prints the banner. Claude Code runs it after each
reply, hands it the session's details as JSON, and shows the line it
prints. What the line holds is the list at the end of the script; a part
with nothing to show is left out.

Claude Code takes its status line from the `statusLine` setting and from
nowhere else, so installing this skill shows nothing yet: the setting has
to point at the script.

## Set it up

1. **Check that `jq` is installed** (`command -v jq`). Without it the
   banner says so in place of its line; stop and tell me how to install
   it. `git` is needed only for the branch.
2. **Read the `statusLine` setting in my user settings**,
   `~/.claude/settings.json`. When it already runs this skill's script,
   however the path is spelled, say the banner is already set up and
   change nothing. When it holds anything else, show it to me and ask
   before replacing it.
3. **Set it to run the script by its full path**:

   ```json
   "statusLine": {
     "type": "command",
     "command": "sh '${CLAUDE_SKILL_DIR}/scripts/banner.sh'"
   }
   ```

   Every other key of the file stays as it is. When the session may not
   write that file, give me the block to paste and say where.
4. **Tell me it shows after the next reply**, with no restart.

**The setting holds the folder this skill sits in.** When that folder
moves - the skill is reinstalled elsewhere, or a plugin update gives it a
new folder - the banner goes blank, and setting it up again fixes it.

## Remove it

Delete the `statusLine` key from the same file, after showing me the
value it holds.

## Writing the session's cost to a file

**Off unless `~/.config/tkay-banner.json` exists.** Its `cost_file_dirs`
key lists folders, each a full path that may hold `*`. On every run the
script writes the session's cost so far, in dollars, into the file
`session-cost-<session id>` of each folder that already holds one. It
never creates the file: whoever wants a session's cost creates it, empty,
and reads it later.

```json
{"cost_file_dirs": ["/full/path/to/a/folder", "/full/path/with/*/any/*"]}
```

Create or change this file only when I ask for it.

## When it shows nothing

Run the script by hand with a session's JSON on its input and read what
it prints: Claude Code shows the line only when the script exits with
success, and hides its errors. The
[status line documentation](https://code.claude.com/docs/en/statusline)
lists the JSON it hands over.
