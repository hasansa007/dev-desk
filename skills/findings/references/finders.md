# findings — Phase 4: fan out, one finder per flow

Part of `dev:findings` (`SKILL.md` in the folder above). Read it at the step that points here.

**Skipped under `--arch`** (Phase 6 builds the pattern inventory itself). Otherwise dispatch one agent per flow
(`superpowers:dispatching-parallel-agents`). **One flow per agent, never two.** A whole codebase does
not fit one context, and a finder that runs out mid-flow does not announce it — it just returns
fewer findings, which reads exactly like a clean flow.

**Live progress is `/tasks`, not something this skill prints.** The harness already shows every
running subagent with its elapsed time and token count, live and continuously — a snapshot printed
between dispatches would be strictly worse. **Name the flow in each agent's task description**
(`findings: checkout`) so that view is readable at a glance instead of six identical rows, and point
the developer at `/tasks` when you declare the fan-out.

**What `/tasks` cannot show, and this skill must record**, per finder as it returns:

- **the finding count** — `/tasks` knows an agent finished, not what it concluded
- **done-with-nothing vs died** — both leave no findings, and they mean opposite things. A crashed
  finder read as a clean flow is the failure mode this whole phase exists to prevent
- **duration, tokens and tool calls at completion** — `/tasks` shows them live and they are gone
  once the run ends; Phase 7 reconciles the estimate against them, and unrecorded, the estimate can
  never get better

**Declare the fan-out before spending it** (Right-Size, `shared/pipeline.md`): *"18 flows → 18
finders, then ~2 checkers per finding, then a planner and a reviewer per confirmed entry."* This is the family's largest fan-out — 60 routes is 60
finders and can be 300 checkers. **What happens next is `--plan`:**

- **`alert`** (the default) — ask *"Go, or narrow it?"* and wait. **Above 12 flows, propose a narrowing
  first** rather than asking them to approve a number they have no way to price.
- **`decide`** — the developer approved the run by starting it with a limit. Check the plan against
  `--max-agents` (refuse as above if it is over), then go without asking, and record in `## COST` which
  flows were chosen and why, and the planned agent count.

**Split flows finely enough for one finder each.** A flow is one thing a user does — load and grant
access, search, open a detail, favourite — not one screen. Two finders each covering half an app will
return fewer findings without saying so.

Each finder returns, per finding: the symptom, the file and line, the **mechanism** that produces
it, and what it expected instead.

**Each finder also returns a pattern inventory for its flow**, even when it finds nothing: how the flow
does each recurring job — decodes images, injects its model, loads, shows empty/error states, searches,
refreshes, formats dates — one line each with file:line. It is not a finding. It is the raw material for
4b, the only place a pattern applied in one flow and missed in another can be seen.

**Each finder runs an idiom lens over its flow:** hand-rolled UI or plumbing where the platform or the
project's framework already ships it: a custom search bar, pull-to-refresh, empty state or observation
wrapper beside the first-party one; a hand-written fetch cache beside the data library already in the
dependencies; a bespoke date or currency formatter beside the platform's. It also looks for **redundant
state**: a value stored raw and re-derived on every render, or assigned twice. Each is a finding with a
mechanism: what the first-party version gives that the hand-rolled one does not. The families people
miss: **navigation rows** rebuilt as a tap handler plus a drawn chevron (`NavigationLink`, a router
`Link`, an `<a>`); **two-state controls** built as a button that flips a flag (`Toggle`, a checkbox,
`role="switch"`, which carry their state to accessibility); **a control nested in a control** (a button
inside a tappable row, `<button>` inside `<a>`); **the same async boilerplate at every call site** of a
shared component; **a shared component living in one screen's file**.

**Each finder builds a state-ownership inventory for every UI unit in its flow** — screen, component,
view — one line per piece of state it holds, naming its owner. The inventory is not a finding; these are:

- **a copy that goes stale** — a value passed in when its source keeps changing
- **data it could look up** from its owner instead of holding
- **one selection kept in two places** — a router and a store, the URL and component state
- **a view that loads instead of reading** — `@State` + `.task`, `useState` + `useEffect` fetching,
  `LaunchedEffect` writing local state, a fetch in `viewDidLoad`
- **a data-source decision made in the view** — a `??`, ternary or switch choosing what to show,
  which the model should have decided and handed over as one value
- **a display-only component that knows where its data comes from**
- **one component's state in a shared store** — a global store, slice or app-wide model holding data
  only one instance reads
- **a model holding a dependency it only uses to answer events**, where passing data in and sending
  actions out to the parent would do

**The API lens.** Each finder lists the external APIs, SDK calls and dependencies its flow uses, and
checks each against the version the project pins and the vendor's current documentation — a web search,
never memory, because what is current changes. A finding is a call that is deprecated, removed in a
version the project is about to reach, superseded by a first-party replacement the project already
depends on, or pinned to a version with a published fix it lacks. The mechanism names the vendor's
page and the version. "A newer major exists" alone is not a finding.

**The tests lens.** Each finder maps the flow's behaviours to the tests that cover them. Findings:
a behaviour with no test at all; a test that cannot fail — it asserts on a mock it configured, or on
nothing; a test that pins known-wrong behaviour; a test skipped or quarantined with no issue named. The
mechanism names the behaviour and the test file, or says none exists.

**Each finder runs three narrower lenses:**

- **Claims.** Every checkable word in a comment, docstring or decision record — "never", "always",
  "off the main thread", "thread-safe", "O(1)", "idempotent" — is checked against **every** path,
  fallbacks and error paths included. A comment is a claim, and a false one is worse than none.
- **Identity keys.** A list key, an effect's or task's dependency key, a cache key: each must change
  when the thing it stands for changes. A key that says *whether* something exists, not *which*, never
  reloads when it is replaced.
- **Shown vs matched.** Does the UI show why a result matched the query? Does a fallback value repeat
  another field on the same screen?

Observed 2026-09-30: a per-flow audit of a two-screen app blessed its one consistent pattern while
image state lived in views, favourites in the list store, and the detail screen held a stale copy of
its contact — four review findings, one ownership cause. None of it was visible as a consistency split.

**A finding without a mechanism is a guess.** *"Open a course with 40+ lessons, scroll to lesson 30,
press back"* is a finding; *"navigation seems fragile"* is a feeling. This is `dev:create bug`'s
`## Steps` standard applied one step earlier, and it is the whole difference between a findings run and a
vibe.

**Each finder walks its flow as a user, with realistic inputs — not only as a reader of the code.**
Its prompt names them: the formats people type (a local vs international phone number), the fields
people leave empty (a birthday with no year, a contact with no name), and first-run paths (a denied
permission on a fresh install). A code-first pass finds smells; behaviour bugs have none.
Observed 2026-09-22: a code-first audit of a contacts app found concurrency and duplication and
missed a search that could not find `054…` for `+972 54…`; per-flow finders prompted with inputs
found it, a yearless birthday rendering as year 1, and a denial screen showing "Something Went Wrong".
**Every CONFIRMED verdict is `read in code`**, never `reproduced at runtime`, unless a checker ran it —
the report says which, per `shared/entry.md` → *A written claim carries its evidence*.

### 4b — The cross-flow consistency sweep

**Runs in the main context after every finder returns, before Phase 5.** Lay the inventories side by
side, job by job. **A job done two ways across flows is a finding**, anchored at the minority site and
citing the majority one: *"the list decodes images once into the model; the detail screen keeps raw
bytes and decodes them on every appearance."* A pattern introduced for a reason (an ADR, a commit
message) and not carried everywhere it applies ranks above a stylistic split. The ADR says why the
pattern exists, so the site it missed has the same problem the pattern fixed.

Observed 2026-09-29: a pattern applied to one flow and missed in its neighbour survived AI generation and
AI review, and a human reviewer rated it critical. No per-flow reader could see it, because the two sites
were in different flows.
