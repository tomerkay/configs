# Bracket everything I am meant to copy

**Anything you hand me to copy-paste is sandwiched between two marker lines: a
line of exactly 32 `=` immediately before it, and a second line of exactly 32 `=`
immediately after it.** Both sides, every time - a marker on top with nothing at
the bottom is not bracketing, it is a stray row of `=`. That covers a command to
run, a `! <command>` suggestion, a config or YAML snippet, a query, a commit
message, a chat message, a value to paste into a UI. If I am going to select it
with the mouse and paste it somewhere else, it is bracketed.

**A copy block opens with a line that says it is to copy**: `Copy this:`
on its own line above the top marker, or, for a step of the list "What I
act on comes last" gives, the step's own line, which says to run or paste
it. A snippet I only read is bracketed too, as `before-and-after.md` says,
and this line is what tells the two apart.

The exact shape, fence included - a block that quotes a markdown file, or
a diff, takes the four-backtick fence `before-and-after.md` gives:

````
Copy this:

================================
```
the thing I copy
```
================================
````

**The markers go outside the code fence, on their own lines** - the fence opens
below the top marker and closes above the bottom one. Everything between the
markers is then exactly what I paste and nothing more. Inside the fence they
become part of what I copy and the command breaks.

**Leave a blank line above the top marker and below the bottom one.** A row of
`=` sitting directly under a line of prose is a markdown heading underline: the
prose swells into a title and the marker itself disappears from my screen.

**Output I only read gets no markers** - explanations, findings, a diff you
show me unasked, a summary you are about to post yourself, an illustrative
snippet of my own code - except a snippet of how a thing would look that I
asked to see, a diff included, which `before-and-after.md` brackets with no
"Copy this:" line.
Bracketing the rest buries the real ones. Two blocks I am meant to copy get
two bracketed blocks, never one bracket around both.

## What I act on comes last

**Everything I am to run or paste goes at the end of the reply**, after
every explanation and right above the ❓ block, which stays last but for
a line another rule fixes below it: a
command, a `! <command>`, a `/goal` line, a value for a UI. It is one
numbered list in the order to run, and every step another depends on is
listed before it, in the same reply - never a turn later. I read the
reasoning first, then act from top to bottom without scrolling back.

**A step that must run is marked, never moved**: it carries a ⚠️, and a
list holding one opens with `⚠️ Run these, in order:`, however urgent
the step is - one that must run before anything else is the list's
first step, still at the end of the reply. A list of optional steps
carries no ⚠️. The mark is what keeps the step from being missed; a
step at the top of the reply sits above reasoning I have not read yet,
and is the one I skip.

**A file or a link I am meant to open is named at the end of the reply
too**, above the steps to run, as `deliverables.md` says.

## A command I am to run

Three recommendations, not rules, for a command a reply hands me to run:

- **It is written as `! <command>`.** The `!` runs it in this session,
  so its output lands in the conversation and you read the result
  yourself, with nothing for me to copy back. A command meant for
  another machine or another terminal stays bare.
- **It is the real command, never a template.** Every path, host, name
  and flag is the one it needs here, found by a read before the reply,
  so it runs as pasted. A `<placeholder>` stays only for a value no read
  of yours can find, and the reply then says which value it is and
  where I find it: a template run as pasted fails, and one I fill in by
  hand is one more step to get wrong.
- **When you could run it yourself, you offer to.** A command that
  waits on my go-ahead, and that nothing stops you from running, is put
  to me as a ❓ proposal that you run it, with its `!` form in the steps
  above: a yes has you run it, and a paste runs it with you watching. A
  command you cannot run - one a sandbox, a permission rule or a hook
  refuses you, or one a rule leaves to me alone - gets the `!` form
  only, with one line saying why. A read you can run is run, never
  offered.
