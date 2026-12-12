# findings — 7d: the report

Part of `dev:findings` (`SKILL.md` in the folder above). Read it at the step that points here.

**Under a flag, the sections whose source phase was skipped are omitted, never left empty.**
`--arch` skips Phases 4-5, so the report carries ARCHITECTURE only and Phase 9 files no bugs;
`--bugs` skips Phase 6, so there is no ARCHITECTURE section and nothing for Phase 9 to raise as an
epic. An empty CONFIRMED reads as *nothing found*, which is a different and much worse claim than
*not looked for*.

`docs/findings/<YYYY-MM-DD>.md`, and `<date>-<HHMM>.md` for every later run that day — two runs in one day are usually a
narrowed re-run, and overwriting the wider one loses the held PLAUSIBLE set. The file is the
artifact that makes the run reviewable and re-runnable; filing is a separate step, so nothing
reaches the tracker unread. Create `docs/findings/` if the repo has no `docs/`, and say that you did.
Reports from before this door was renamed from `dev:survey` sit in `docs/survey/`: read both when looking for an
earlier run, and write only to `docs/findings/`.

**Check whether the repo tracks it** — `git check-ignore -q docs/` — and say which answer you got. If
`docs/` is ignored the report is a local working file: still written, still read before anything is
filed, but not in the clone, so the branch-cutting rule above does not apply to it and a reader
should not be sent looking for it in the repo.

**Writing the report is a write, and the write boundary applies** (`shared/entry.md` rule 3): name
`owner/repo`, and **cut a branch in a worktree of its own before creating the file** (`shared/entry.md` rules 3–4) rather than dropping a tracked file onto
whatever branch the developer is standing on. This is the one phase that is not read-only, and it
must not be described as if it were.

```
# Findings — <repo> — <date>
Flows: <n>, from <where they were declared>       Scope: <all | flow | --arch>

## GROUPS (n)
### <id> · <outcome>
branch: group/<slug> · why: <needs chain | one flow across layers | drift epic> — <one line>
1. <entry id> — <title>
2. <entry id> — <title>

## CONFIRMED (n)          ← eligible to file
- <symptom> · <file:line> · mechanism: <exact steps> · expected: <what should happen>
  id: <C1>   type: <Data flow | Logic | UI | Architecture | Tests>   group: <G1 · 2 of 3 | none>
  touches: <File.swift › function(), property>; <Other.swift › Type>
  needs: <id> — <why>                      (one line each; omit when none)
  shares: <id> <File › code> — <different code, parallel | same code, after id>
  cases: <folded finding> · <folded finding>   (omit when one)
  held: <id> <case> — <high|low>: <what it breaks>
  plan: <SOUND | held — objection | not planned — reason>   (omit under --no-plans)
    approach: …   changes: …   test: …   risk: …   rejected: …
    lead: <what the set review changed — why>   (omit when nothing)

## PLAUSIBLE (n)          ← held, not filed
- <symptom> · why it could not be confirmed from the code
  id: <P1>   near: <entry id whose fix site it shares, if any>

## ARCHITECTURE
Actual: <counts, and how counted>   Recommend: <the majority pattern>   Cost of doing nothing: <…>
- <drift item> → <the move>
  id: <A1>   type: Architecture   group: <G3 · 1 of 4 | none>   touches / needs / shares as above

## ALREADY TRACKED (n)
<finding id> → #N · merged (same fix site) | related | register row <r>

## NET
opened <n> · merged into existing <n> · placed in a milestone <n> · unplaced <n> · open issues <before> → <after>

## COST
Declared <shape>  ·  Actual <agents, wall, tokens, calls>  ·  Overrun <what and why, or none>
<per-flow table: findings, duration, tokens, calls — FAILED rows included>
```

**Under `--walkthrough=alert`, plans are not in the report yet.** The entry carries `plan: held for the
walkthrough`, and Phase 8 writes each plan under its entry after the developer has answered —
Phase 8's anchoring rule applies to a file on disk exactly as it does to the screen. Under `decide` or
`skip`, plans are written here.

**Every verified finding is an entry with an `id:`, and its fate is written in exactly one other place.**
A finding that merges into an open issue keeps its entry under CONFIRMED (or the drift list) and gets one
`ALREADY TRACKED` line — `<id> → #N · merged` — never a free-form bullet of its own: a reader takes every
bullet in CONFIRMED as new work and every `ALREADY TRACKED` merge and `## FILED` row as done, keyed by `id`.
The FILED table's first two columns are always `id | #issue`. **The entry's first line is its title** — one
sentence, no file paths; paths go on the indented lines. Scar, 2026-09-19: a merged finding written as an
un-id'd bullet and two drift items with paths in their titles rendered as three raw report lines, and a
FILED table the reader never parsed left ten filed findings saying "not filed yet".

**The field lines are indented under their entry, one `key:` per field or several separated by three
spaces**, and `id:` is required on every entry once any entry has one — a reader resolves `needs`,
`shares`, `held` and the GROUPS lists through it, and an unresolvable reference is shown as one.

**A finding's line may be bulleted (`-`) or numbered (`1.`)** — numbering a ranked CONFIRMED list is
expected, and the section heading is what decides a verdict, not the marker. A drift list keeps its
`**Drift — CONFIRMED**` / `**Drift — PLAUSIBLE**` heading inside `## ARCHITECTURE`: those bold lines
are what separate the section's verdicts from its prose, for a human and for a parser alike.

### The `## COST` section — reconcile the estimate, or it never improves

Right-Size makes this skill declare a fan-out before spending it. Declaring without ever reporting
the actual is half a rule: the next run's estimate is then guesswork with a track record it cannot
read.

```
## COST
Declared   6 finders + ~2 checkers per finding  (floor: 12 agents)
Actual     6 finders + 14 checkers = 20 agents · 7m04s wall · 412k tokens · 231 tool calls
Overrun    +2 agents — one flow returned 5 findings where the floor assumed 2

Plans      5 planners + 5 reviewers + 2 reworks = 12 agents · 3 SOUND · 1 held · 1 lead rework

Per flow          findings   duration   tokens   calls
  auth                   2      1m12s      38k      14
  checkout               0        52s      21k       9
  account                1      1m41s      47k      19
  admin                  5      2m03s      61k      27   ← the overrun
  build              FAILED     0m14s       3k       2   ← died, NOT clean
  export                 0      1m08s      29k      11
```

- **A failed finder is a row, not a silence.** `FAILED` and `0 findings` mean opposite things and
  a missing row means neither. Whatever a dead flow leaves behind, it is not evidence of clean code.
- **Wall time is not the sum of the durations** when agents run concurrently. Report both: the sum
  is what it cost, the wall is what it felt like.
- **Run inline with no fan-out and this section says so**, with no per-agent figures invented. A
  sequential run has no per-agent data, and a plausible-looking table is worse than its absence.
