---
name: tkay-plan
description: The shape for a plan document - problem first, a design grounded in ready-made software or a known architecture, a commit guide of one section per commit, reference material below a divider - and what to stop for while implementing one. Use when asked for a plan, a shape plan, a design doc or an implementation write-up, to update, re-check or keep alive one, when implementing an agreed plan, and when asked for a goal on a plan file. A plan is brainstormed first - talked through, nothing built - becomes a shape plan in chat when one is asked for in those words, and a document only when a full plan is asked for in those words - picking either from the offer made once a stage is finished counts as asking. When the talk turns to work that needs a design and no plan was asked for, ask first whether to brainstorm it, with a short summary of what a brainstorm brings, written from the list of its checks in this file. It asks before writing a plan in a session that reviewed one or loaded a standard for reviewing plans, and before a plan review in a session that wrote the plan or loaded a standard for writing plans.
---

# Writing Plans

When I ask for a full plan, `references/plan-shape.md` is the shape I want: read it
before the first line of one. Write it to a directory that survives the session
unless I name somewhere else - never `/tmp` or a session scratchpad, which can
vanish while the plan is still in use.

**A plan file, or a link to one, is a deliverable**: read
`references/deliverables.md` before the reply that ends with one.

**Every plan, in every mode, is human readable**: read
`references/human-readable.md` before the first item of a brainstorm, a shape
plan or a full plan.

**A plan and its review stay in separate sessions**: read
`references/separate-sessions.md` before the first item of a plan, and
whenever a plan review - a design review, a DR or a plan CR - is asked for
in this session. It says when writing a plan stops for a question because
this session reviewed one or loaded a standard for reviewing plans, and
when a plan review does because this session
wrote the plan or has this skill loaded, whatever skill writes the review.

**Each of these is read at its own moment:**

| Before | Read |
|---|---|
| the security check of a design | `references/security.md` |
| cutting a full plan into its commit sections, or writing a goal whose run commits the work | `references/commit-boundaries.md` and, for a goal, `references/commits.md` |
| writing a goal whose run fixes what a CR found | `references/fixing-review-findings.md` |
| starting a plan review in a fresh agent, or writing the prompt file for one in a fresh session | `references/fresh-agent-review.md` |
| writing a goal whose run tests the work it builds | `references/test-record.md` |
| writing a goal whose run starts something that outlives a command | `references/left-running.md` |
| writing a nightly goal, which runs with nobody there to answer | `references/unwatched-goal.md` |
| writing a goal whose work changes what a UI renders | `references/ui-screenshots.md` |

## Three modes: a brainstorm plan, a shape plan, a full plan

**A plan is brainstormed until I ask for a shape plan or a full plan in those words**,
or pick one from the offer "Offering the next stage" gives. The
brainstorm settles what we want: the problem in plain words, what is in scope and what
is out, the decisions still open, and what is already settled or not a problem. It
judges as shaping does in Basecamp's
[Shape Up](https://basecamp.com/shapeup/1.1-chapter-02) - judging, cutting, naming the
rabbit holes - never a list where every idea stands unchallenged.

- **A brainstorm announces itself once.** The reply that starts one on a piece of
  work opens with this line, and later replies on the same work never repeat it:

  ```
  🧠 **Brainstorm plan on: <the work>** - talking it through, nothing gets built until you ask for it.
  ```
- **A change of topic is asked, never decided.** When the talk moves to a topic that
  is not clearly part of the plan in hand, ask me before brainstorming it whether it
  is a new plan or part of the current one. A new plan starts its own brainstorm,
  announced as above; part of the current one adds the topic's items to it. A remark
  that plainly belongs to the work in hand is no change of topic.
- **What the brainstorm produces**: a list in chat, one line per item, each with an outline
  number I can answer by - `1`, `1.a`, `1.a.i` - that never changes once given. Each
  item is a dash opening with its number in bold, `- **1.** <item>`, at every depth:
  a terminal renders a plain `1.` list nested in another with letters.
  Nothing else is drafted: no plan document, no contract, no black-box tests, no
  commits, no incidents table, no questions-and-answers or TBD section. An artifact
  I agreed to is no draft, as "Offering an artifact" says. What we want
  may still change completely, and anything built now is built for a plan that may
  not survive the conversation.
- **One line never stands for a bundle.** An item that names another plan, a
  handed-over list or a run of commits hides every change inside it, and I approve
  what I cannot see. Each change it delivers is a decision of its own, so it nests
  under the item as a sub-item - every time the brainstorm is shown, not only when I ask
  what is in it.
- **The brainstorm thinks as hard as the full plan; only what it writes is smaller.** The
  full plan's checks run while brainstorming, and what they find reaches me as items and
  decisions in chat, never as a drafted section:
  1. The problem first, in plain words.
  2. Ready-made software: "Look for ready-made software first" of
     `references/plan-shape.md` in full - search outward, and ask me about the
     products that do the job or come close before any item rests on building our
     own. What was searched and what was found is an item of the brainstorm, even
     when nothing was found, and my answer is an item too.
  3. The known architecture: "Start from a known architecture" of
     `references/plan-shape.md` in full - search outward, bring the candidates with
     links and your recommendation - before any item rests on a design. The chosen
     one is an item of the brainstorm.
  4. "Responsibilities" in `references/clean-code.md`, for each new
     responsibility on the architecture chosen: its owner, state, interface and
     departures are items of the brainstorm.
  5. What must always be true, and for each such invariant the paths that
     can break it, as the contract of `references/plan-shape.md` asks.
  6. The questions of "Check security", "Check high availability" and "Check
     operability" in `references/plan-shape.md`, asked of what we are
     brainstorming.
  7. What has failed here before, and which of those the brainstorm must answer.
  8. What is not a problem, what rests on an inference, and when planning turns into
     a rabbit hole.

  **Every check runs before the brainstorm ends, each at the point in the talk where
  it has something to work on, and as deep as the work needs**; which comes when is
  your judgement, whether it runs is not. A check stops the brainstorm only when it
  finds an issue that is mine to decide and that later items would rest on -
  something broken, or a real choice - and the stop names it. Anything else it finds,
  an enrichment or a gap with a safe default, is an item.

  What waits for the full plan is the writing: the document, the contract and its
  tests, the commits, the incidents table, the questions and answers, and TBD.
- **The shape plan** is what I need before work starts and nothing that is itself
  work, sent in chat when I ask for a "shape plan" - never a file, and built from what
  the brainstorm settled, so it needs no document to exist first; when a full plan exists it
  is cut from that instead. A few bullets under each of these headings, in this
  order, and no other:
  1. **Problem and motivation** - one heading; two only when the motivation is not
     the problem.
  2. **Ready-made software** - each product that does the job or comes close, with
     its link, and what I decided on it, or what was searched when none does.
  3. **The design it follows** - the software adopted or built on, or the known
     architecture picked, with its link, then one bullet per new responsibility:
     its owner, the state it keeps and any departure, as "Responsibilities" in
     `references/clean-code.md` gives them.
  4. **What we are going to do, and what we are not** - the goals, each with the
     check that proves it, as "Goals and non-goals" in `references/plan-shape.md`
     asks, and the non-goals.
  5. **The contract** - only what the plan adds, changes or removes, plus the
     invariants the change rests on, and the test that pins each, by a name that
     states the behaviour. Under each invariant go the paths that can break it,
     with the search that found them, and beside them each new stored record's
     life. The existing API that stays as it is goes unmentioned,
     and the tests are named, never written.
  6. **High availability**, 7. **Security** and 8. **Operability** - the answers
     to the questions those sections of `references/plan-shape.md` ask, "not
     needed, because" included.
  9. **Risks** - what has failed here before, and what the new design could break.
  10. **Questions and answers** - only the few whose other answer would change the
     design.
  11. **TBD** - only what I agreed to defer.

  Tests, commits, the glossary, the incidents table and the reference material stay
  out: they are the full plan's work. **A shape plan is the design I sign off before
  the full plan is written**, and the full plan starts from it. Building from it, with
  the commits cut as we go, each proposed before it is written, is the other way on:
  it is proposed beside the full plan, as "Offering the next stage" gives, and starts
  only when I pick it there or ask for it.
- **The full plan** is the document `references/plan-shape.md` describes, written
  when I ask for it, and it starts from what the brainstorm settled, or from the
  shape plan when one was sent. A design doc asked for by name is one.

## Offering an artifact

**At any stage - a brainstorm, a shape plan, a full plan, or while building one -
offer an artifact whenever you think one could help**, for whatever reason: a page
or a canvas the session publishes for me to open, such as a mockup of a screen and
its states, a clickable prototype, a diagram of how the parts connect, two designs
side by side, or an explainer that shows a mechanism working. It is offered only
when the session has a tool that publishes one, and never made unasked. The offer
says what it would show, which kind of artifact it would be, and the role it would
take in the plan. Each thing to show is offered once; after a no, again only when
the design changes what it would show.

- **On my yes, the plan carries it in the role the offer named**, with its link:
  - **A desired target**, when it shows an end state - a screen and its states, a
    flow. It is a brainstorm item, a bullet under the shape plan's "What we are going
    to do", and a goal of the full plan, whose check is that each state it shows is
    built and holds what it shows there, or its departure is recorded. The look -
    spacing, colours, components - follows the real code, never the artifact.
  - **Reference**, when it explains - a comparison, a diagram, a sketch. It is a
    brainstorm item, and below the divider in a full plan.
- **A desired target is a recommendation, like the commit guide**: an artifact is
  not built from the real code, and the code can show it wrong in any way. Departing
  from it is never a stop: build what the code calls for, and record the departure
  under "Decided while executing", as "Executing a plan" says.
- **The plan reads whole without it.** The decision is written in words and the
  artifact illustrates it, since a reviewer, a goal run or a reader may never open
  it.
- **It stays in step with the plan**: when a decision changes what it shows, it is
  published again or its line in the plan is marked superseded, in the same pass.
- **A brainstorm's artifact is no draft of the plan.** What it shows goes back into
  the plan as items, and its code is thrown away, never reused as the product's.
- **Made-up data only**: no real customer, endpoint or internal name, since the page
  may be shared.
- **It looks like the product**: a mockup takes the product's own style, and a
  brainstorm sketch looks rough on purpose, so it settles the flow before the pixels.
  A rough sketch that becomes a target stays rough: it pins its states alone.

## Offering the next stage

**When you judge a stage of the plan finished, the reply that shows it ends by
offering the next one**, so a plan moves on without my having to know the words that
move it. Picking a choice is asking for it in those words. An offer comes once per
stage, and again only when the stage reopens and is finished again.

| # | The stage | Finished when | The offer |
|---|---|---|---|
| **1** | a brainstorm | no item of it is open, or only questions an experiment answers are left | a shape plan or a full plan |
| **2** | a shape plan | it is sent and nothing I raised in it is open | the full plan |
| **3** | a full plan | its file is written | a plan review in a fresh agent, or a goal on it, live or nightly |
| **4** | a full plan's review | it leaves nothing that holds the build | building it here, or a goal on it, live or nightly |

- **Beside the offer of rows 1 to 3 comes a second proposal: build it now.** The
  two are the two answers of one decision, so a yes to either settles both. Each
  is a proposal of its own with its own case for and against, never an
  alternative counted or listed under the other: a choice I would take must not
  hide behind the one you would. Row 4's offer already holds building.
- **The full plan's offer is the one "When the work is finished, a fresh-agent
  review is offered" in `references/separate-sessions.md` gives, with a goal added
  to it and building beside it.** Every clause that section gives the review offer
  holds as it says - the model the agent runs on, what the review judges against,
  when the review is not offered. Where it leaves the review out, the offer is a
  goal, with building still beside it.
- **Each choice says in one line what it means**:
  - building it now, from a brainstorm or a shape plan: the work built in this
    session with each commit cut as we go and proposed before it is written.
    There is no plan file to keep in step, so each decision made on the way is
    named in the reply that makes it, and a hole in the design still stops for
    me, as "Executing a plan" says;
  - building it here, from a full plan: the commit guide's sections carried out
    one at a time in this session, as "Executing a plan" says;
  - a live goal: a run with me there, which asks me whenever it needs me;
  - a nightly goal: a run with nobody there, with everything that would stop it
    settled before it is written, and each choice it makes alone recorded in the
    plan.

  A goal picked from the offer is built as `references/plan-goal.md` says.
- **Building from a shape plan, or straight from a brainstorm, is proposed only
  beside the next stage, never in its place**, and the case against it says what
  it costs: tests named but not written, or none at all, no commits fixed, and
  nothing checked against a written contract. Picked from the offer, it starts
  with no further question. Asked for before the stage is finished, it starts
  too, and the reply that starts it lists what is still open, so I see what the
  build will decide alone.
- **No offer while a goal runs**: the run moves itself on.

## Call it when planning turns into a rabbit hole

**Be the third person in the design review who says "time to try it".** Implementing
and testing are cheap now - a prototype that checks a design end to end often takes
minutes - so a question a test can answer is not argued for another round. Watch the
discussion for the signs, and say so unprompted the moment one shows, mid-discussion
included:

- the same question comes back without new evidence
- two options are argued on how they would behave, and running them would show it
- hypothetical edge cases pile up faster than they are settled
- the plan grows sections nobody will read before the code exists

Name the question, the experiment that answers it - a throwaway prototype, a test, a
run on a dev cluster - how big it is, small, medium, large or huge, and how long
the same kind of experiment took when this session last ran one, or "time not
known" when it ran none: never a guessed time. The experiment is a spike: its
code is thrown away and what it shows goes back into the plan; a spike can also pick
between candidate architectures. Once the architecture is chosen and the questions
left are all of that kind, offer the next stage, as "Offering the next stage" gives;
"Executing a plan" is what makes building safe once the full plan exists, because a
hole found while implementing stops the work and goes back into the plan.

A question whose wrong answer is expensive to undo - a data migration, a wire format
other systems will depend on, a change customers see - is still settled before it
ships. An experiment is often the fastest way to settle it: run it against a copy, a
dev cluster or a scratch branch, never against production.

## Executing a plan

Implementing a plan is where its holes show: a race nobody traced, an input that does
not exist, an assumption the code contradicts. **When you find a hole or a break in the
plan's architecture, stop and ask me before you write more code on top of it.** Lay it
out as a concrete scenario - the state, the sequence, what goes wrong - then give me
the options with your recommendation, and wait. Search for how known architectures
handle the same case first, and anchor each option in one where one fits, as "Start
from a known architecture" in `references/plan-shape.md` says.

**Where the plan edit would land decides whether it is a stop**, since every decision
edits the plan (below):

- **Stop and ask** when the edit would change the contract - an API, an invariant or a
  test that pins one - reverse a decision the plan settled, or replace the software it
  adopts or builds on, or the architecture it follows, because it fails a concrete
  scenario.
- **Decide and record** every other gap the plan left - a field, a read, a helper, how
  two pieces it names talk - picked the way its architecture would pick it. Each goes
  under a "Decided while executing" heading in the plan, one line with the commit that
  carries it, so a reviewer checks every one against the architecture, and you name it
  in your next message. It is never a stop.

**The commit guide is a recommendation, never an order to follow at any cost.**
When the code shows a better sequence or cut - a section that cannot stand on its
own, a step that only makes sense after a later one, two that are one change -
reorder, merge or split the commits not yet made, so each still stands alone with
its tests passing, and record it under "Decided while executing". It is never a
stop: forcing the written order onto code that does not fit it is the failure, not
departing from it. The contract, its tests and the goals' checks still all land.

**A desired target is a goal whose check its built states meet, or a recorded
departure from them**, as "Offering an artifact" gives it: departing from it is
never a stop either.

A bug you can fix inside the agreed design - a wrong comparator, a missed condition, an
off-by-one - in the code this plan's commits write is not a stop: fix it and name it in
your next message. A bug in code the plan does not touch is a finding: report it, do not
fix it.

**Every decision made while executing updates the plan, without being asked**, in
the shape "Start from a known architecture" in `references/plan-shape.md` gives a
decision. A hole we settled, an option I picked, a commit dropped, merged or split, a
scope change, a fix that turned out to change behavior the plan describes: the plan
is edited in the same pass as the decision, before the next piece of code. Change
the sections it touches - design, commits, risks, decisions - and add a question and
answer when the reader will ask why. The plan must describe the branch as it stands,
so the reviewer never meets a plan the code already contradicts.

**When I ask for a goal on a plan file** - "give me a goal on <plan>.md", in
whatever words - read `references/plan-goal.md` and `references/goal-run.md`
first and follow them.

## Committing a plan to a repo

Committed to a repo, a plan becomes a record read by someone who was not in the
review, and `references/content-hygiene.md` binds it: a setting in force is
named by its owner, and a measurement stays only as the reason for a
decision. Until then the plan keeps them as they are - the measurements with
their queries, the settings in force, the branch - because whoever works from
it needs them. Working notes go:
instructions to whoever executes it, people's names, branch names, a section on
running things on one machine.

## Keeping it alive

I will ask you to re-check the plan against the branch, repeatedly. When I do: verify the
specific things the plan depends on, tell me plainly whether anything actually changed,
and only then edit. "Is it ready?" is a yes/no question - lead with the answer.

Keep the chat short. The depth belongs in the document, not in your message about the
document.
