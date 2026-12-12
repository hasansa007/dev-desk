---
name: atlas
description: >
  Draws one map of the project's atlas: a Mermaid block in Markdown where every box cites the real
  file it stands for, checked with `dev atlas check` and opened as a page (Map, Story, Cycle) with
  `dev atlas render`. Types: dataflow (the default),
  ui (a map of the app's screens, when it has a visual side) and architecture (only when asked).
  Lands one file, `docs/atlas/<name>.md` (older maps in `docs/diagrams/` still count), which GitHub,
  Obsidian and most editors render as is.
  No third-party renderer, nothing to install.
  Declines to draw a target too small to need a diagram.
  Trigger on: "draw the architecture", "map this system", "diagram the pipeline", "show me how
  this fits together", "data flow diagram", "map the screens", "ui map", "architecture diagram",
  "visualize the codebase", "make a diagram for the deck", "check the diagrams", "update the diagram",
  "atlas", "open the atlas".
argument-hint: "[dataflow|ui|architecture|check|update] <target>"
allowed-tools: ["Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)", "Bash(rg:*)", "Grep", "Glob", "Bash(python3 ~/.claude/.dev-root/scripts/dev.py:*)"]
---

# atlas — map the system, and cite every box

A **tool**, not a phase. It maps to no phase number, takes a target (a repo, a subsystem, a diff,
or a plain description), and returns one Markdown file. It never edits code and never files an issue.

This is the only door that draws the **shape** of a system: the thing prose serves worst, and the
thing someone needs when onboarding, reviewing a design, or presenting the work.

## Phase 0 — Load the contract

1. Read `~/.claude/.dev-root/shared/entry.md` and apply it: **the absolute path, because this skill
   runs inside somebody else's repo.** It resolves the repo and defines the write boundary.
2. Read `~/.claude/.dev-root/shared/pipeline/00-principles.md` (**Guiding Principles**) and
   `~/.claude/.dev-root/shared/pipeline/18-output-and-universal-rules.md` (**Universal Rules**)
   only. A tool runs no phase; Simplicity First is what lets Phase 2 refuse a diagram.

**Name the repo and cut a branch before writing.** The menu and `check` write nothing, so they need no branch. A repo needs a commit (`git rev-parse HEAD`
succeeds) so the file can say which commit it was drawn at. No `origin` is fine: name the diagram
after the checkout's folder and say so.

## Phase 1 — Arguments, or the menu

**No argument → show the menu and stop for an answer.** Build it from the repo, do not read code yet:

```bash
ls docs/atlas/*.md 2>/dev/null                              # what exists
python3 ~/.claude/.dev-root/scripts/dev.py atlas check       # what is stale
sed -n 's/^- \([^—]*\).*/\1/p' docs/flows.md 2>/dev/null       # the flows, by name
```

> **What should I draw?**
> 1. **A flow's data path** — <the flows from `docs/flows.md`, numbered 1a, 1b…; or "name one" when there is no list>
> 2. **Screen map** — every screen and how a user moves between them *(only when the repo has views, pages or routes)*
> 3. **Architecture overview** — the parts of the system and how they connect
> 4. **Check the diagrams** — <N> in `docs/atlas/`, <M> stale *(only when there are any)*
> 5. **Update a stale diagram** — <each STALE file> *(only when one is stale)*

Leave out a line that does not apply rather than offering it disabled. Take a number, a flow's
letter, or words, and go on as if that had been the argument.

**An argument skips the menu:**

| Token | Meaning | Default |
|---|---|---|
| A target (`the build pipeline`, `web/app/lib`, a flow name, a description) | what to draw | asked by the menu |
| `dataflow` · `ui` · `architecture` | force the type | `dataflow`; `ui` only when the repo has screens; `architecture` only when asked by name |
| `check` | run `dev atlas check` over `docs/atlas/`, report, and stop. Read-only | — |
| `update <name>` | redraw one existing diagram: keep its type and title, re-read its cited files, fix its nodes and Evidence, then Phase 5 | the stale ones, if only one |
| `--out <path>` | where the file lands | `docs/atlas/<name>.md` in the invoked repo |
| `--scratch` | keep it out of the tree, a throwaway look | off |

**Write into `$SCRATCH` instead, never a guessed path in the tree, when:**

- `docs/` is git-ignored (`git check-ignore -q docs/`). A file under an ignored folder looks
  committed and is not. A `docs/` that does not exist yet is **not** ignored: create it.
- `--scratch` was passed.
- The target is **another** repo. `docs/atlas/` is for the invoked repo's own system.

**Name the flows.** Read `docs/flows.md` first when the repo has one: one bullet per flow,
`- <Name> — also: <other names>`. Use its names for a dataflow's flows and a ui map's screens. A
flow you name that is not on it: add a bullet. A word you would have used instead: add it to that
flow's `also:`. The list keeps one flow from showing up under three names.

## Phase 2 — Refuse the diagrams that are not worth drawing

Before reading any code, ask what the picture would show that a sentence does not. **Decline and
say why** when:

- The target is one function, one file, or a linear call chain with no branch.
- The answer is a list, not a shape: "which routes exist" is `rg`, not a diagram.
- Nothing about the target is contested, surprising, or hard to hold in the head.

A declined diagram costs a sentence; a drawn one costs the reader's trust when it restates the obvious.

## Phase 3 — Pick the type, then read the code

| Type | Answers | Mermaid |
|---|---|---|
| dataflow | sources, transforms, stores, boundaries: **the default** | `flowchart LR` |
| ui | the app's screens and how a user moves between them, only when the repo has views, pages or routes | `flowchart LR`, one node per screen, one edge per navigation |
| architecture | what exists, who owns it, how it connects: **only when asked by name** | `flowchart TB` with a `subgraph` per layer |

Sequence, workflow and lifecycle diagrams are not drawn. Asked for one, draw the dataflow of the
flow it names and say that is what you did.

Record the commit once, before opening anything, and keep the tree clean while you read:

```bash
SHA=$(git rev-parse HEAD); git status --porcelain   # must be empty
```

Then read the real code. **Every node comes from a file you opened.** A node you cannot point at
does not go in.

## Phase 4 — Write the file

One file, this shape:

````markdown
---
type: atlas
kind: dataflow
drawn-at: <full SHA>
---

# <What this shows, in the user's words>

```mermaid
flowchart LR
  upload[Upload a video] --> queue[(Job queue)]
  queue --> worker(Transcode worker)
  worker --> store[(Storage)]
```

## Evidence

| Node | Source |
|---|---|
| upload | `web/app/upload/page.tsx` |
| queue | `server/jobs/queue.ts:12-40` |
| worker | `server/jobs/transcode.ts` |
| store | `server/storage/index.ts:1-30` |
````

Rules for the block, because the checker reads it:

- **Give every node an id and a label once**: `id[Label]`, `id(Label)`, `id[(Label)]`, `id{Label}`.
  Ids are letters, digits, `_` and `-`. Edges may then use the bare id.
- **Say what a box does under its name** with `<br>`: `store(Data store<br>src/data/store.js)`. The page
  shows the first part as the title and the rest as a smaller line under it.
- **The shape says what the box is**, and the rendered page colours it by shape:

  | Shape | Means | Example |
  |---|---|---|
  | `id(Label)` rounded, green | something that **runs**: a module, a service, a worker, a job | `worker(Transcode worker)` |
  | `id[(Label)]` cylinder, purple | something that **stores**: a database, a file, a cache, a queue, a sheet | `queue[(Job queue)]` |
  | `id{Label}` diamond, red | a **decision** that sends data one way or another, and only that | `door{Which backend?}` |
  | `id[Label]` plain, cyan | a person, a screen, or something outside the system | `upload[Upload a video]` |

  A debouncer or a cache is not a decision: it runs or it stores. Pick the shape by what the code does.
- No `click` lines and no `style`/`classDef`: the page adds colour and click-through itself, and GitHub
  ignores clicks.
- **Every node has one Evidence row**, and every Evidence row is a node. A source is a repo-relative
  path, a folder, or `path:start-end`; several are comma-separated. Cite the lines you read, not the
  whole file, when the node is one part of a big file.
- Keep it to about 12 nodes. More than that, split it into two diagrams or draw at a coarser grain;
  a fact that does not need its own box goes in a sentence under the diagram.
- A description-only diagram (no repository was given) carries `evidence: none` in its front matter
  and no Evidence table, and says so in its first line. "No repository" never applies to code you
  can read.

## Phase 5 — Check, then hand back

```bash
python3 ~/.claude/.dev-root/scripts/dev.py atlas check docs/atlas/<name>.md
```

`ok` means every cited file and line range exists in the tree now. `STALE` lists each broken
citation: fix the row, or the node, and run it again. **Never hand back a diagram that does not
pass.** Then render the page, into `$SCRATCH` unless `--out` was given:

```bash
python3 ~/.claude/.dev-root/scripts/dev.py atlas render docs/atlas/<name>.md --out "$SCRATCH/<name>.html"   # --offline: no PR lookup
open "$SCRATCH/<name>.html"      # macOS; xdg-open on Linux. Only when the developer is at the machine
```

One self-contained HTML file (~100 KB) that draws the diagram itself, with no Mermaid inside:

- **Map**: one icon tile per box, coloured by shape, in left-to-right order of the links, the diagram's
  `subgraph`s as lanes, the lines straight or with square corners. Hover a box to light up its links.
- **Story**: plays the links one at a time, in the order they are written in the block, with the
  link's label as the caption. **Write the links in the order the data really moves.**
- **Cycle**: rings the boxes that an open PR changes (read with `gh`), that changed after `drawn-at`
  (`git log`), or whose source is stale. `--offline` skips the PR lookup.
- Click a box: a panel with tabs. Overview (what feeds it, what it feeds, open work, commits since the
  drawing), Code (the cited lines, with a chip per function that jumps to it), Sources (each one, with
  its GitHub link at `drawn-at`).

Notes under the diagram open from the notes button. The page is not committed by default: the
Markdown file is the source, and the page can be rebuilt from it at any time.
Re-assert that HEAD did not move while you read:

```bash
[ "$(git rev-parse HEAD)" = "$SHA" ] || echo "HEAD moved: re-read the cited files"
```

Close by naming the decision (`entry.md` → *Never end silently*):

> "Drew `docs/atlas/<name>.md` on `<branch>` at `<sha>`: N nodes, all cited, `dev atlas check`
> passes. The page is at `<path>.html`. The Markdown is in the tree, uncommitted. Landing it makes it
> `dev:docs`'s to keep current. Commit it, or drop it?"

## Rules

- Never write a diagram of another repo into this one.
- Never draw from memory of a codebase; re-read at the commit you record.
- Never claim runtime behaviour. An edge says what the code is wired to do, not what production did.
- Never commit a diagram as part of unrelated work: landing one is its own decision.

## Known limits

| | |
|---|---|
| The check proves the citations, not the shape | It catches a moved or deleted file and a line range past the end. It cannot tell that an edge is wrong while every file still exists, or that a cited range shifted inside a file. That still needs a reader |
| Mermaid syntax is not validated by `check` | The page reads the block itself and skips a line it cannot read, so count the boxes and links on the rendered page against the block before handing back |
| Exported images carry no evidence | The Markdown file is the source and the page is its view; a screenshot of either carries no sources |

## History

Replaced `dev:arch` on 2026-12-08 ([ADR 0065](../../docs/adr/0065-diagrams-are-mermaid-in-markdown-and-archify-is-removed.md)).
`dev:arch` rendered through Archify, an external package fetched at run time; its diagrams were
750 KB HTML files whose commit pins broke after squash merges.
