---
name: findings
description: >
  The HUNTER: reads an existing app's flows for real bugs, outdated APIs, weak tests and
  architectural drift, verifies every finding against the code, plans a fix for each confirmed one,
  has a second agent attack the plan, then files on request. Plans only, never implements. Writes
  `docs/findings/<date>.md` first; unverified findings are held, never filed.
  Trigger on: "what's wrong with this app", "find the bugs", "survey the code", "audit the
  architecture", "the architecture is inconsistent", "what should we fix", "review the whole app",
  "hunt for bugs", "what's outdated", "which tests are weak".
allowed-tools: ["Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)", "Bash(gh issue view:*)", "Bash(gh issue list:*)", "Bash(gh pr view:*)", "Bash(gh pr list:*)", "Bash(gh pr diff:*)", "Bash(gh pr checks:*)", "Bash(gh repo view:*)", "Bash(rg:*)", "Grep", "Glob", "Bash(grep:*)", "Read", "Write", "Agent"]
---

# findings — read the app, report what is wrong, file the confirmed

A **tool**, not a phase, and it sits **upstream of Phase 0**. `dev:board` renders the board;
nothing stocked it. Every door from Phase 0 on assumes you already know what is wrong — this is the
one that finds out.

**It plans. It never implements.** No fix, no refactor, no rewrite, not even an obvious one. Each
confirmed finding gets a fix **plan** — files, change, proving test, risk — reviewed before anyone
sees it (Phase 7c), never a diff. The output is a report and, on confirmation, issues. `/dev #N`
does the work afterwards, starting from the plan rather than from nothing.

**The main context is the lead.** It dispatches every subagent, owns the architecture pass (Phase 6),
and reviews the plans as a set (7c) — the one place a plan that is right alone and wrong beside its
neighbour can be seen.

## The four lenses

Every finder looks through all four unless `--lens` narrows it. Each finding names its lens.

| Lens | Asks | Where it runs |
|---|---|---|
| **bugs** | what does this do that it should not? | Phase 4 finders, Phase 5 verification |
| **api** | which call, SDK or dependency is deprecated, superseded or pinned to a version with a known problem? | Phase 4 — *The API lens* |
| **tests** | which behaviour has no test, and which test passes without proving anything? | Phase 4 — *The tests lens* |
| **arch** | where do the patterns in use disagree, and who owns state? | Phase 4b and Phase 6 |

It replaced `dev:ideation` and `dev:insights` on 2026-12-07: one hunter instead of three doors.

## Phase 1 — Arguments

| Token | Meaning | Default |
|---|---|---|
| (nothing) | every flow it can discover | this |
| A flow name (`checkout`) | that flow only | all |
| `--arch` | Phase 6 only — skip Phases 4 and 5 entirely | both |
| `--bugs` | Phases 4 and 5 only — skip Phase 6 | both |
| `--lens=bugs,api,tests,arch` | only these lenses (`--arch` and `--bugs` are shorthands) | all four |
| `--plan=decide\|alert` | how the fan-out is approved (Phase 4) | `alert` |
| `--no-plans` | skip Phase 7c — findings without fix plans, the old shape | plans on |
| `--walkthrough=decide\|alert\|skip` | Phase 8 | `alert` |
| `--file=decide\|alert\|skip` | Phase 9 | `alert` |
| `--max-agents=<n>` | the most agents this run may start — finders, checkers, planners and plan reviewers together | none |

### The stops are chosen before the run starts (ADR 0043)

This door stops three times: to approve the fan-out, to walk each finding through, and to file. A run
started in the background — where **nobody is there to answer** — is told up front
what each stop does. A run with no stop arguments asks at all three, exactly as before.

| Value | Means |
|---|---|
| `alert` | stop and ask; in the background, end the turn with the question so the app shows **Answer…** |
| `decide` | take the decision this skill's own rules make, **write it and its reason into the report**, and carry on |
| `skip` | do not run that stop at all (not valid for `--plan`) |

**Never ask at a stop whose value is `decide` or `skip`** — not "just to be safe", not once. A run
that asks anyway is a run that hangs in the background.

**`--max-agents` is a wall, not a target.** Plan first (Phase 3 flows, Phase 4 finders, ~2 checkers per
expected finding, ~2 more per expected entry for fix plans unless `--no-plans`). If the plan exceeds it, **start nothing** and end with exactly one line, first:

```
Refused: the plan needs <n> agents and the limit is <max>. Narrow the scope (one flow, --bugs or --arch) or raise --max-agents.
```

A caller treats a run that ends with `Refused:` as failed, with that line. Never narrow silently to fit.
If checkers alone would push a started run past the limit, stop spending, write the report with what
was verified, and name what was left unverified — the limit still holds. Plans are spent last and
cut first: past the wall, plan the entries in cost order and mark the rest `plan: not planned — agent
limit`.

**Every run is from scratch.** A report that is deleted, only in git history, or older than today is
never evidence: every finding in this run is found and verified in this run. Earlier reports are read
only by Phase 2's dedupe, as *what was already tracked*.

## Phase 2 — Resolve the repo, then read what is already tracked

Read `~/.claude/.dev-root/shared/entry.md` — **the absolute path, because this skill runs
inside somebody else's repo**, where a bare `shared/entry.md` resolves to a file that does not
exist. The resolved repo is the boundary, for reading, for writing and for filing.

Also read `~/.claude/.dev-root/shared/pipeline/00-principles.md` → **Guiding Principles
and Right-Size the Process**, and `~/.claude/.dev-root/shared/pipeline/18-output-and-universal-rules.md` → **Universal Rules**. Right-Size is not optional here despite this being a tool: it owns the
fan-out rule, and Phases 4 and 5 are the largest fan-out in the family.

**A findings run that files a bug already in the tracker has made the board worse.** Dedupe runs at
Phase 9, once findings name files — **searched per path, never as a bulk list**:

```bash
gh issue list --repo <owner/repo> --state open --search "<path> in:title,body" \
  --json number,title,body
```

**Why per-path and not `--limit 200`.** The match key is the file path plus the symptom, and both
live in the **body** — which `--json number,title,labels` does not return at all, so a bulk list
cannot dedupe even in principle. Searching also has no 200-issue ceiling to silently truncate
behind, which `shared/entry.md`'s *scope limiter* rule forbids relying on. `--repo` is explicit
because the repo being read is the resolved one, not whatever `cwd` points at.

**If `gh` errors or the repo has Issues disabled, say so and stop.** An empty result and a failed
query must never render the same — `dev:board` Phase 3's rule, and the reason it exists is that a
failed dedupe files every finding as new.

When a match is uncertain, file nothing and report **possible duplicate of #N**: a wrong merge hides
a real bug, a wrong split costs one close.

**Decision records are evidence, not background.** Read the repo's ADRs, design docs, RFCs or
`DECISIONS.md` — whatever it keeps — and report, as findings like any other:

- **a promise never kept** — "revisit", "later", "deferred", a TODO in the text — checked against the code
- **a rejection whose reason depended on a design that has since changed** — the verdict may still
  stand, but the reason no longer does, and nobody re-checked it
- **a record or a test that pins known-wrong behaviour** instead of deciding it — writing a bug down
  makes the eventual fix look like a regression
- **no recorded decision about who owns state.** A set of records that each fix one defect, with none
  deciding ownership, is how ownership drifts one fix at a time — itself a finding for Phase 6

Observed 2026-09-30: a take-home's ten ADRs each fixed one defect; none decided ownership, one
promised a revisit that never happened (it became a review finding), and one documented wrong route
equality with a test pinning it.

## Phase 3 — Discover the flows from evidence

A **flow** is a user-reachable path through the app: an entry point plus the code it exercises.
Find them from what the repo declares, never from imagination —

| Stack | Where flows are declared |
|---|---|
| Next.js / React Router | `app/**/page.*`, `pages/**`, route definitions |
| iOS | coordinators, `NavigationStack` destinations, storyboard segues |
| Android | nav graph, `NavHost` composable destinations |
| Any | HTTP handlers, CLI subcommands, queue consumers, cron entry points |

**Read `docs/flows.md` first when the repo has one** — the project's flow list, shared with `dev:atlas` and the
Diagrams screen (ADR 0047): one bullet per flow, `- <Name> — also: <other names>`. Keep the flow ids in your
*Per flow* table (`build-create`), and make sure each one is on the list — as a flow's name or in its `also:` —
adding it where it belongs. That is what keeps the same flow from being three rows under three names.

**Print the flow list and its source before reading any of it.** A flow you cannot point at a declaration
for is one you invented, and every finding under it inherits that.

If nothing declares flows, say so and fall back to **one directory below the source root** — the
same unit `dev:comment-budget` uses, and for the same reason: it has to be small enough that one finder's
pass fits one context.

**A nested project is not a flow of THIS one.** A tracked directory carrying its own manifest —
`package.json`, `Package.swift`, `build.gradle`, `pyproject.toml`, `ARCHITECTURE.md`,
`PROJECT_MAP.md` — is a separate project: a test fixture, an example app, a vendored sample. **Print
it as excluded, with the manifest that identified it**, and read it only if asked by name.

> **2026-09-10, found by the verification gate.** This family's own repo tracks
> `tests/e2e-project/`, a complete Next.js app with its own `package.json` and
> `ARCHITECTURE.md`, used to exercise the doors. `git ls-files` includes it and
> `src/app/status/page.tsx` is a genuine declared route — so an unguarded run reports a **fixture's**
> flow as this repo's, and every finding under it is real code that nobody ships. Excluding build
> output by construction does not exclude a whole application checked in as a test.

**Enumerate with `git ls-files`, never with a directory walk.** Tracked files only means build
output, vendored trees and anything `.gitignore`d are excluded *by construction* — `node_modules`,
`dist`, `.next`, `Pods`, `target` — rather than by a blocklist that needs a new entry per ecosystem
forever. A finder auditing compiled assets burns a whole agent to find nothing. Label the results **modules, not flows**; a finding under a module says
*this code is wrong*, a finding under a flow says *a user hits this*, and only the second can be
ranked by cost. Everything downstream reads "flow" as "flow or fallback unit".

## Phase 4 — Fan out, one finder per flow

**Read `~/.claude/.dev-root/skills/findings/references/finders.md` now and run it in full.** It holds the finder brief each flow's agent gets,
what a finder must return, and 4b, the cross-flow consistency sweep. It is moved out of this file
only to keep it short; it is not optional.

## Phase 5 — Verify adversarially, before anything is filed

**Never skipped.** `--arch` skips the bug *hunt*, not the verification: Phase 6's counts and drift
items are findings too, and an epic proposing the wrong target pattern is the costliest thing this
skill can file. A count is checked by recounting from the file list, independently.

Every finding gets **two independent checkers, each prompted to refute it**, and each must open the
named file and its callers rather than reasoning from the finding's own text. Two, not one: a
single checker that agrees produces a confirmation indistinguishable from a rubber stamp.

**Checkers are the larger spend, and they scale on findings, not on flows.** Two per finding
means a flow returning 5 findings costs 10 checkers — so the total is not knowable at Phase 4 and
the declared estimate is a floor, not a bound. Say so when declaring it, report checker progress the
same way as finders, and **stop and re-ask if the checker count passes twice the declared
estimate** rather than spending through it silently.

**Checkers never see each other's verdict**, and **disagreement resolves to PLAUSIBLE, never to
CONFIRMED** — the safe verdict is the one that holds the finding out of the tracker, since a wrong
CONFIRMED costs a close and a wrong PLAUSIBLE costs a line in a report.

This is not ceremony. **2026-08-23/24:** three review rounds over one skill returned 15, 15 and 15
findings; what separated the real ones was being checked against code rather than against how
plausible they sounded, and a fourth round still found more.

| Verdict | Meaning | Fate |
|---|---|---|
| **CONFIRMED** | the checker reproduced the reasoning against the code and could not refute it | eligible to file |
| **PLAUSIBLE** | it may be real; the checker could not confirm it from the code alone | **held in the report with the reason**, never filed |
| **REFUTED** | the code does not do what the finding claims | **listed in the report**, one line each, with the refutation |

**Refuted findings are listed, not just counted.** A checker told to refute will sometimes refute a
real bug, and a bare count leaves that unauditable and makes the next run re-derive it from scratch.
The report carries the symptom and the refutation so a human can overturn it.

**A test counts as a guard only if a named change to the code makes it fail.** When a finding rests on
"a test covers this", or a flow's tests are its evidence, the checker names the mutation — *delete the
line that clears the error* — and says whether the test would catch it. One that would not is a finding
of `type: Tests`: a regression guard that cannot fail is decoration. Observed 2026-09-30: a test named
for clearing an error on success built a second, fresh store and asserted on that one.

A run that refutes **nothing** is a run whose checkers were agreeing rather than checking — the same
tell as `dev:comment-budget`'s "a run that keeps nothing". A run that refutes **almost everything** is the
opposite failure, and the list is what makes it visible.

## Phase 6 — The architecture pass — count before recommending

**Skipped under `--bugs`.** Separate from the bug hunt, and it produces **an ADR or an epic, never
a pile of bug issues**.

1. **Name what is actually there, with counts.** *"11 screens: 7 MVVM, 3 MVC, 1 TCA"* — measured by
   reading them, and say how you counted.
2. **Recommend the pattern the codebase already mostly is — unless confirmed defects trace to it.**
   Unification means moving the minority to the majority, and recommending TCA to a codebase that is
   70% MVVM for no defect is a **rewrite wearing the word unify**. But **consistent is not correct**: a
   pattern applied everywhere can put state in the wrong owner everywhere. When CONFIRMED findings
   trace back to the majority pattern itself — the ownership inventory (Phase 4) shows the same misplaced
   owner behind several of them — the recommendation is the ownership that removes them, as individual
   moves, **each naming the confirmed findings it removes**. A move no confirmed finding traces to is
   not recommended.
3. **List the drift as individual moves**, each one a slice someone could take.
4. **Count implementation patterns too, not only screen architectures.** Under `--arch`, where no
   finder ran, build 4b's inventory here by reading each flow's recurring jobs. A split in how images
   are decoded is drift just as much as a split between MVVM and MVC.
5. **Never recommend a rewrite**, and never recommend a pattern absent from the codebase unless the
   developer asks for one **or confirmed findings trace to the one that is there** (rule 2). *"It is
   already consistent"* is a finding only after the ownership inventory is clean too — a consistent
   codebase whose defects share one misplaced owner is not a clean one.

Observed 2026-09-30: this rule, as first written, produced an ADR that rejected view models because
the app "is already consistent on one pattern" — quoting "a rewrite wearing the word unify". The
developer's eventual design was a view model per entity, and it removed four review findings the
consistent pattern had caused.

State the cost of doing nothing, or the recommendation is a preference.

## Phase 7 — Shape tickets and groups, then write the report

### 7a — One ticket per fix, and every shared line of code named

A report row is read as a ticket — by a person and by any tool that lists every row. Twenty-six rows
for eight fixes is a board nobody starts. So before writing, shape the verified findings:

- **Fold findings that are one fix into one entry.** Same fix site and one change fixes all of them —
  a defect and the drift item on the same line (`print` on the search path, and "print where the code
  uses os.Logger"), or three symptoms of one matcher. The entry keeps every mechanism and names them
  in `cases:`. Sharing a *file* is not a fold; sharing the *fix* is.
- **Name the code, not only the file.** `touches:` lists `File.swift › function()` — the functions,
  properties or types the fix changes. A file alone cannot tell two tickets that edit different
  functions (parallel, git merges them cleanly) from two that rewrite the same one (they must wait).
- **Write the direction.** `needs: <id> — <why>` when this fix does not apply until that one has
  landed: it edits code the other moves, or reads state the other introduces. Directional, and never
  inferred from a shared file alone.
- **Write every meeting.** `shares: <id> <File › code> — different code, parallel` or `— same code,
  after <id>`. Both tickets carry the line, so whichever starts second knows.
- **Held cases stay held, with their criticality.** A PLAUSIBLE case whose fix site is a confirmed
  entry's is listed on that entry as `held: <id> <case> — <high|low>: <what it breaks>` — high only
  when it breaks something the README or the app's audience relies on. It is never folded into a
  CONFIRMED entry: the developer decides at Phase 8, and a yes turns it into a case there.

### 7b — Group what must ship together

A **group** is tickets that must reach the base branch together to make one outcome true. It gets one
branch, `group/<slug>`; its tickets merge into that branch as their agents finish, and the group merges
once, with one review. Tests, in order of strength:

1. **A `needs` chain.** B needs C → same group. Half of it on the base branch is a broken state.
2. **One user flow across layers** — the data, logic and UI tickets of one screen or behaviour.
3. **One drift epic** from Phase 6.

**Not a group:** a shared file (that is `shares:`), a shared root cause (that is one ticket), a shared
type or severity. **Hotfix and security tickets are never grouped** — they go to the base branch alone,
first, and open groups pull the base branch in afterwards.

Order inside a group runs **data → logic → UI → tests**, then by `needs`. Size follows the outcome,
not a number; a group large enough to hide its own order is split into subgroups, one level deep.
Everything ungrouped runs on its own branch: it starts now when its `shares` are all different code,
and otherwise waits for the ticket it shares code with and branches from that ticket's work.

Every entry carries `type:` — **Data flow** (state, threading, source of truth), **Logic** (the rules
are wrong), **UI** (renders wrong over right data), **Architecture** (structure, no behaviour change) or
**Tests** — and `id:`, the reference every `needs`, `shares`, `held` and group line uses.

### 7c — Plan each fix, and have the plan attacked

**Skipped under `--no-plans`.** Runs on what 7a–7b shaped: **one planner per group** (it plans the
group's tickets in group order, because a `needs` chain is one design) and **one per ungrouped
CONFIRMED entry or confirmed drift move**. PLAUSIBLE and REFUTED are never planned — a plan for a bug
that may not exist is a plan someone will execute.

**The lead briefs each planner** with the entry (mechanism, `touches`, `needs`, `shares`, `held`),
Phase 6's recommendation and its cost-of-doing-nothing, and the repo's ADRs that touch the fix site.
A planner that does not know the target pattern plans the fix in the pattern that caused the bug.

**Each planner opens the code and returns, per entry:**

```
approach: <one sentence — the change, in the codebase's own pattern>
changes:  <File › code — what changes>   (one line each; names code, never shows it)
test:     <the test that FAILS before the fix and passes after, and the assertion that makes it fail>
risk:     <callers and flows the change reaches, and what could break there>
rejected: <option — why it lost>   | alternatives considered: none — one correct form
```

`test:` is Phase 5's guard rule turned around: a test that would pass on today's code proves nothing
about the fix. If the surface has no test harness, the line says so and names the manual check.

**Each plan gets one reviewer, prompted to refute it**, who opens every file in `changes:` and the
callers `risk:` names — never reasoning from the plan's own text. It answers:

| Verdict | Means | Fate |
|---|---|---|
| **SOUND** | the change removes the mechanism, the test fails today, the risk list is complete | written as `plan:` |
| **REWORK** | the approach holds; a change, caller or test is missing or wrong | back to the planner **once**, with the objection, then re-reviewed |
| **UNSOUND** | the approach does not remove the mechanism, or breaks something the risk list missed | back **once** for a new approach; still unsound → held |

A plan still not SOUND after its one round is written `plan: held — <the reviewer's objection>`. It is
not softened into a SOUND one. One reviewer, not two as in Phase 5: a plan is not filed as a fact,
`/dev #N` re-plans at Phases 5–7 anyway, and the lead's set review below is the second reader.

**Then the lead reviews the plans as a set**, in the main context, against four questions:

1. **Do two plans change the same code differently?** `shares … same code` says they meet; the plans
   say whether they agree. Two incompatible edits to one function → REWORK the later one in `needs`
   order, carrying the earlier plan as a constraint.
2. **Does a plan contradict Phase 6 or an ADR?** A fix that adds a pattern Phase 6 recommends moving
   away from, or reverses a recorded decision without saying so, is REWORK — or, if the plan is right
   and the decision is stale, a line for `dev:docs`.
3. **Does the order hold?** A plan that only works after another lands must say so in `needs:` — add
   the edge, and re-run 7b's grouping test if it creates a chain.
4. **Does a plan's fix site touch a held PLAUSIBLE case?** Name it on the plan's `risk:`.

A set-review REWORK gets the same one round. **Record every lead change on the entry** as
`lead: <what changed — why>`, so a reader can tell a reviewer's plan from the lead's correction.

**Cost:** planners + reviewers + reworks go in `## COST` as their own rows, the same way finders do.

### 7d — Write the report

**Read `~/.claude/.dev-root/skills/findings/references/report.md` and write the report exactly in its shape**, including the `## COST`
reconciliation. The template is moved out of this file only to keep it short.

## Phase 8 — Walk it through, one finding at a time (BEFORE the filing offer)

**`--walkthrough`:** `alert` runs this phase as written. `skip` goes straight to Phase 9. `decide` asks
nothing: each confirmed entry's 7c plan (or, under `--no-plans`, your handling) and its `alternatives
considered` / `rejected:` line are under the entry in the report, where the developer reads it later.

**The developer's stated purpose for this gate: build their own model of the system, not receive
one.** A finding they can restate is worth more than three they approved. So this phase is not a
summary — it asks first and answers second, on **every** confirmed finding.

For each, in order:

1. **State the mechanism and the constraints. Then STOP.** No fix, no recommendation, not even a
   hint of direction. The moment a proposed answer is on screen, whatever they say next is a
   reaction to it rather than their own reasoning, and the gate has produced nothing.
2. **Ask how they would handle it.** Wait for a real answer.
3. **Then give yours — the reviewed plan from 7c, with its verdict — and diff the two explicitly:**
   name where they agree, where they differ, and what each choice costs. If theirs is better, say so
   plainly and take it. A `plan: held` is shown with its objection, not presented as an answer.
4. **Print the alternatives line either way:**
   - `alternatives considered: none — one correct form` for a mechanical finding, or
   - `rejected: <option> — <why it lost>`, one line each, for a real fork.

**That line is the audit.** It is how the developer sees whether a decision was presented as
mechanical when it was not — so it is printed even when it is empty, and *especially* then.

**When the developer's answer changes the approach, the reviewed plan no longer stands.** Re-run 7c's
reviewer once on the developer's approach before writing it, and record both: a developer's plan can
miss a caller as easily as an agent's.

**When the developer's answer replaces yours, the entry says so:** `decided by developer — replaces:
<what you proposed>`. The report records whose design it is; a reader should never have to reconstruct
from a transcript that the chosen approach was the developer's and the proposal was the one corrected.

**A principle the developer states becomes a constraint for the rest of the run.** *"Views hold no
state"*, *"data in, actions out"*, *"the cache is the only owner of images"* — list each one, verbatim,
under a `constraints:` line at the top of the walkthrough, and **check every later proposal — every
remaining 7c plan included — against the list before showing it**. A proposal that breaks one is not shown; fix it first. Observed 2026-09-30:
after the developer ruled out view-held state and view-started loads, proposals put them back four
times, each one corrected by hand.

**`just do it` skips the current finding. `just do it all` skips the rest of the phase.** No
re-asking, no friction, no second attempt at persuasion — and the bulk form matters here more than
anywhere: this is the family's widest fan-out, so a 20-finding run without it costs 20 separate
escapes, which is the ceremony GUIDE principle 4 refuses. `shared/pipeline.md` Phase 5 gives the
whole-step scope by default because it gates ONE plan; this phase gates N findings, so it needs both. A gate that argues with a skip is a gate that gets routed around.

**Never batch.** One finding, one answer, one diff. A list of five questions gets one answer about
the last one.

---

## Phase 9 — Offer to file, shaped for parallel work

**`--file`:** `alert` asks before filing anything, as written. `skip` files nothing — the report is the
result, and filing is a later `/dev:findings --file=alert` on the same report or `/dev:create`. `decide` files the confirmed set by the rules below
without asking, and lists what it filed at the end of the report.

Ask before filing anything (under `alert`). Then, for the confirmed set:

- **Merge before you file** — `~/.claude/.dev-root/shared/duplicates.md`, applied per confirmed
  finding against Phase 2's per-path search and recorded in `## ALREADY TRACKED`. **One addition at
  this door:** a finding that matches a row of the repo's decided-but-not-built register (e.g.
  `docs/06-roadmap.md`) is filed and the row is named in the report, so `dev:docs` re-points it — this
  door does not edit docs.
- Bugs → `dev:create bug`, one per finding, mechanism carried into `## Steps` intact.
- **Name this run in `## Suspected`, and say what the verdict does NOT cover:** *"found by
  `dev:findings` <date>; two checkers confirmed the mechanism against the code — not reproduced at
  runtime."* That field is already the unverified one, which is exactly the right strength. Phase 4
  reads it to start its evidence ladder at layer 3 instead of layer 1, and to know it must still run
  layers 3–5. Without the line the issue is indistinguishable from a hand-written one and the
  adversarial verification is spent twice.
- **The fix plan goes in `## Suspected` too, at the same strength:** *"proposed fix (dev:findings
  <date>, reviewed against the code, not built):"* followed by the `plan:` block verbatim, `held` and
  `lead:` lines included. It is the starting hypothesis for `/dev #N` Phases 5–7, never an approved
  plan — the developer approves a plan at Phase 5, not here.
- Architecture → `dev:create epic` for the drift, or an ADR when it is a decision rather than work.
  **`dev:docs` owns ADRs** — their numbering and location are its rules, not this skill's. Hand it over rather than inventing a path.
- **The coordination lines go in `## Scope`** — `dev:create bug`'s existing field for *where it
  bites*: `touches`, `needs`, `shares` and `group`, verbatim from the report. Do not invent a
  template field: per `docs/guide/CONTRIBUTING.md`, a per-type field belongs to `dev:create`
  itself, not to a caller asserting one from outside.
- **A shared file is not a block; shared code is an order.** `shares … different code` runs in
  parallel. `shares … same code, after <id>` and `needs` wait, and the one that waits branches from
  the work it waited for (`shared/pipeline/04-phase-03-branch-naming.md` → *Shared code*). Calling
  every shared file a block serialises a codebase behind its utils module; calling nothing a block
  sends two agents to rewrite one function and leaves the merge to whoever finishes second.
- **A group files as a `dev:create epic` parent with its tickets as sub-issues**, in group order.
  This is the one caller that files an epic's slices itself (ADR 0040): Phases 4–5 already
  investigated each one against the code, which is what `dev:create epic` waits for Phase 5 to do.
  **With no tracker** (ADR 0027) the group is a parent entry in `docs/backlog/` and each ticket's
  entry carries `group:`, `order:`, `needs:` and `touches:` in its header.
- **Starting over adopts what already started.** Before filing, match every entry against open
  issues and `docs/backlog/` by key and title. A ticket already in progress or done is adopted — its
  group and order are recorded on it — never filed a second time.
- **Set a priority label on each filed issue, from the cost ranking.** `dev:board` Phase 5 orders
  NEXT by `P1 → P2 → P3`, then slice, then oldest `updatedAt` — ten issues filed the same minute
  share a timestamp, so without labels the order it shows is arbitrary and this phase's ranking dies
  in the report. If the repo has no priority labels, say so: the ranking then lives only here.
- **Set `impact:` and `complexity:` from the same ranking**: impact is what the defect costs while
  it stands, complexity the cost of fixing it. Both are proposals the developer corrects
  (`docs/guide/WORKFLOW.md` → *Rating an issue*), and a label the repo lacks is offered, never
  created silently.
- **Every filed issue lands in a milestone, or is named as unplaced** (`duplicates.md` step 3). Read the open milestones
  (`gh api repos/<o>/<r>/milestones --jq '.[] | "\(.number) \(.title) — \(.description)"'`) and assign
  each filed issue whose milestone's *because* covers it. The rest go in the report under
  `unplaced:` with one line each, and the run ends by offering `dev:roadmap` for them. **Do not create
  milestones here** — themes are `dev:roadmap`'s decision, with its per-theme yes. Scar, 2026-09-17:
  10 bugs filed, 0 in a milestone, while 3 open milestones covered 5 of them.
- **File at most 10 top-level items per run — a group counts as one — and name what was held.**
  `dev:board` shows the top 2–3 of BACKLOG, so ten is already more board than anyone reads at once;
  thirty is a backlog that gets skipped wholesale. Rank by cost-if-it-bites — say which one you ranked first and why, so it is a claim
  that can be argued with. The rest stay in the report, which is why the report is written first.

## Never

- **Never implement.** Not a fix, not a rename, not an obvious one-liner, not a diff inside a plan.
  A plan names the code it changes; it does not write it.
- **Never plan a PLAUSIBLE finding**, and never write a `held` plan as if it were SOUND.
- **Never file a PLAUSIBLE finding**, and never file without asking.
- **Never show the fix before asking for theirs** — on screen or in the report (7d). Phase 8 is worthless the instant an answer is
  visible; anchoring is not undone by asking politely afterwards.
- **Never invent a flow, a finding, or a count.** An honest *"this flow is clean"* is a result;
  `shared/entry.md`'s *a result is not a claim* applies to every number in the report.
- **Never recommend an architecture the codebase does not already mostly use** — unless confirmed
  findings trace to the one it does use, and then only as moves each tied to those findings (Phase 6).
- **Never read a repo other than the resolved one.**

## Next — ask, never stop flat

**First, print the flow strip** (`~/.claude/.dev-root/shared/flow.md`): mark the steps done, show where the developer is and what is next, then give the ask below.

`shared/entry.md` → *Never end silently* applies here as to every sibling.

Under `decide` or `skip` at every stop, end with the report's path and what it holds — never a question.
Otherwise: report written → **walk the findings through (Phase 8)** → offer the filing, naming the branch it would cut. Filed → name the first issue by
cost and hand to `/dev #N`. **Nothing found → say so plainly, name what was covered and what was
not, and offer `dev:board`** — a clean findings run is a real answer, but the board may still hold work,
and stopping at "nothing" makes the developer remember there is somewhere else to look.
