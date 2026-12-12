---
name: create
description: >
  File a FEATURE, a BUG or an EPIC into the repo's GitHub tracker — read the tracker's house style,
  pick the type, draft the whole issue, ask only what could not be inferred, then create it with
  real labels.
  Trigger when the user says "file an issue", "create an issue", "open a ticket", "file a bug",
  "log this bug", "report this", "file an epic", "this is a big one", "capture this", or describes
  work they want recorded rather than started now.
  Does NOT investigate, reproduce or fix — that is `/dev #N` afterwards.
allowed-tools: ["Bash(gh issue view:*)", "Bash(gh issue list:*)", "Bash(gh pr view:*)", "Bash(gh pr list:*)", "Bash(gh pr diff:*)", "Bash(gh pr checks:*)", "Bash(gh repo view:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)"]
---

# Dev — File an Issue

Standalone entry into **Phase 0 — Filing**. Produces an issue number, nothing else — for an epic,
**one** number: the parent.

## Pick the type

The caller may name it (`/dev:create bug …`, `/dev:create epic …`). Otherwise infer it, and say
which you picked in one line:

| Type | When | Default type label |
|---|---|---|
| **bug** | something that exists is broken | `bug`, if `gh label list` shows it |
| **epic** | work that plainly spans several branches or sessions | whatever the repo uses for epics — read `gh label list` |
| **feature** | everything else — the default | whatever the repo uses for features (`enhancement` / `feature` / `task`) |

Never assume a label exists. Drafting is your job, not the caller's: one sentence of input is enough.

## Run

1. Read `~/.claude/.dev-root/shared/entry.md` and apply it.
2. Read `~/.claude/.dev-root/shared/pipeline/01-phase-00-filing.md` → execute **Phase 0 — Filing** in full.
3. Fill the type's template below.
4. **Propose `impact:` and `complexity:`**, marked as assumptions for the developer to correct
   (`docs/guide/WORKFLOW.md` → *Rating an issue*). For a bug, impact is what it costs while broken
   and complexity the cost of fixing it; for an epic, both are for the whole outcome, not one slice.
   Offer to create either label the repo lacks; never create one silently.

## Guards for every type

- **State it once.** No preamble, no "currently…", no restating one section inside another. Two
  sentences that say one thing are one sentence. A `Done when` row you cannot execute is prose, not
  a condition.

## Feature

### Template

```
## What
<the outcome, stated as what the user can do afterwards — not as an implementation>

## Why
<the reason it is worth doing; the trigger or the cost of not doing it>

## Done when
- <observable condition>
- <observable condition>
```

**`## What` describes the outcome, not the change.** *"A learner returns to a course and lands where
they left off"* survives a redesign; *"add a scrollPosition field to the course store"* is a plan,
and it silently decides Phase 5's answer before Phase 5 has run.

**`## Done when` is the seed of Phase 11's Pass 1** — one verification row per line. A condition you
cannot imagine executing is one to rewrite now, while it is one line, rather than at Phase 11 where
it becomes an unrunnable row.

### Guards

- **Escalate rather than cram.** If drafting reveals this is several tasks with different surfaces,
  say so and file it as an epic instead. One issue that is secretly three is the shape that
  later gets half-closed — and Phase 0's *one item per invocation* rule exists for exactly this.
- **Do not design it.** No file paths, no component names, no schema. The issue states the outcome;
  Phase 5 discusses the shape and Phase 6 weighs alternatives. A design smuggled into the issue body
  arrives at Phase 5 already looking decided.

## Bug

### Template

```
## What happens
<the symptom, in the words a user would use>

## Steps
1. <exact mechanism — the menu path, the URL, the state>
2. …

## Expected
<what should happen instead>

## Scope
<where it bites: which pages, flows, platforms — and where it does NOT, if known>
```

`## Steps` carries the **mechanism, never the intent** — the same standard Phase 11's Pass 3 applies
to verification rows. *"Open a course with 40+ lessons, scroll to lesson 30, press back"* is a step;
*"navigate to a long course"* is a wish.

### Guards

- **A cause you already happen to know is a note, not the report.** Put it under `## Suspected` and
  mark it unverified. Phase 4 reproduces before theorising, and an authoritative-sounding cause in
  the issue body is exactly what makes it skip that.
- **Never guess `Expected`.** If the correct behaviour is genuinely unclear, spend one of Phase 0's
  two questions on it — a bug whose expected state is wrong sends the fix the wrong way.

## Epic

### This files the PARENT ONLY — that is the point

The slices are cut at **Phase 5**, on the first `/dev #N` against this epic, because that is the
first moment they are *informed*: context load, stack discovery and investigation have all run by
then. Cut here, they would be imagined from a description — and a wrong slice boundary is expensive,
because each slice becomes a branch, a PR and a promotion.

So this skill does not decompose, and it does not ask you to. It captures the boundary; Phase 5
finds the seams inside it.

**One caller arrives informed: `dev:findings`** (ADR 0040). Its tickets were each investigated and
checked against the code by two refuting checkers before a group was drawn around them, so it hands
this skill the parent **and** the sub-issues, in group order. Filing them is not decomposing — the
seams were found at the findings run's Phases 4–5, which is the investigation this rule waits for.

### Template

```
## Goal
<the outcome the whole epic delivers, in one or two sentences>

## Why now
<the trigger, or the cost of not doing it>

## In scope
- <area>

## Out of scope
- <area — and why. This is the line Phase 5 cuts slices INSIDE>

## Done when
- <observable, epic-level — true only when every child is closed>
```

`## Out of scope` is the section that earns its place. An epic without a stated boundary grows one
task at a time, and nobody can point at the commit where it happened.

### Guards

- **Slices never go in the body**, not as prose and not as `- [ ]` lines — even when they seem
  obvious now. Phase 5's decomposition step owns why, and the `sub_issues` mechanics with it.
- **If it turns out to be one task, file one task.** Say so and file it as a feature. An epic with
  a single child is overhead with a label on it.

### Next

Phase 0 hands off as usual — but for an epic the handoff is specifically:

> "Filed epic #N. Running `/dev #N` next will investigate it and propose the slices at Phase 5
> before filing any children. Start now, or leave it?"
