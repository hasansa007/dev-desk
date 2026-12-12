---
type: guide
reviewed: 2026-12-08
---

# Command reference

Every door, what it takes, what it gives back, and how it is typed. New here?
Start with [Getting started](GETTING-STARTED.md).

Examples use Claude Code syntax. For other agents, see [CLI compatibility](GUIDE.md#running-it-on-another-cli).
Installed as a plugin, every door is namespaced — the root door is `/dev:dev`, not `/dev`.

## Start or capture work

| Command | Purpose |
| --- | --- |
| `/dev` | Orient: detect where the repo is and offer the two or three doors that fit. Read-only. |
| `/dev <issue or description>` | Start the full development workflow. |
| `/dev:create` | File a feature, a bug or a parent epic for later, without implementing it. |
| `/dev:board` | Show current work, the queue, next tasks and statistics; move, cancel or delete a card. |
| `/dev:findings` | Hunt an app for bugs, outdated APIs, weak tests and architectural drift; file the confirmed. |
| `/dev:roadmap` | Propose themes from the repo's own evidence; write milestones and epic parents. |

```text
/dev
/dev:board
/dev #496
/dev:create bug the course list loses its scroll position
/dev:findings
/dev:roadmap
```

Bare `/dev` **orients**: one detection pass over the repo, then the two or three doors that fit it —
resume a branch with work on it, open the board when the tracker is stocked, stock an empty tracker,
or say what a fresh project is still missing. It is read-only: it never cuts a branch and never
starts work.

`/dev:board` is the board itself. It shows the queue, what is in flight and what is next, then asks.
Its writes are bounded: move a card, cancel it with a reason, or delete it behind a hard gate.

Findings writes provenance into each issue's `## Suspected` section. Its code inspection does not
replace runtime verification.

## Continue delivery

| Command | Starting point | Result |
| --- | --- | --- |
| `/dev:verify` | An existing branch | Verification evidence, followed by documentation checks |
| `/dev:docs` | A diff | Documentation and decision checks; PR `## DOCS` content |
| `/dev:code-review` | A branch | Verified review findings, spec-compliance, consistency and security passes; Phase 13's gate |
| `/dev:pre-prod` | A branch ready for delivery | PR preparation, review gates, and an approved merge |
| `/dev:code-review #N` | A PR with feedback | Addressed feedback and a return to the merge stage |
| `/dev:prod` | Verified pre-production work | Production checks and an approved promotion |
| `/dev:rollback` | A broken production release | Change classification, safe revert with dual-branch sync, and audit trail |

```text
/dev:verify
/dev:docs
/dev:code-review
/dev:pre-prod
/dev:code-review https://github.com/you/repo/pull/123
/dev:prod
/dev:rollback
/dev:rollback <sha>
```

These commands let you resume from durable work across sessions. A full `/dev` run already includes
the delivery stages; you do not need to call each command manually. Verification continues into
documentation checks; merges and production promotion require approval.

`/dev:rollback` classifies the broken promotion (code-only vs migration), proposes a safe revert with
dual-branch sync, and pauses for human approval before executing.

`/dev:code-review` is Phase 13. It uses the separate `code-review` integration as its engine and adds
the spec-compliance and security passes around it. Given an open PR with human review comments, it
runs Phase 15 instead: address each comment, push, and return to the merge gates.

## App and maintenance tools

| Command | Purpose |
| --- | --- |
| `/dev:launch` | Build and launch the app. |
| `/dev:launch-kill` | Stop this project's servers started by the launch workflow. |
| `/dev:shots` | Capture screens from the running app. `matrix` shoots every width, theme and font scale in the project's `ui_matrix`; `compare` does it on the base branch and this one, as before/after pairs, with an overflow and bidi check per shot. |
| `/dev:comment-budget` | Report comments and docstrings that exceed the documentation budget. Add `--apply` to make changes. |
| `/dev:atlas` | Draw one map of the project's atlas: Mermaid in Markdown where every box cites its file, opened as a page with Map, Story and Cycle views. Bare, it shows a menu: a flow's data path, the screen map, the architecture, check, or update a stale one. `check` and `update <name>` go straight there. Older maps in `docs/diagrams/` still count. |

```text
/dev:launch
/dev:shots
/dev:shots compare
/dev:atlas
/dev:atlas the dev family
/dev:atlas check
/dev:launch-kill
```

The tools operate independently of pipeline phases. `launch-kill` and `shots` reuse launch procedures
instead of duplicating them.

## `dev` — the optional helper

A stdlib-only Python helper for the parts that are computable rather than judged. Every command above
works without it; when present, the doors use it instead of doing the same work by hand.

| Command | Purpose |
| --- | --- |
| `dev doctor` | Check the environment: repo, origin, base branch, `gh` auth, install root. |
| `dev board [--json]` | Classify open issues into columns from git and `gh`. |
| `dev state checkpoint\|read\|verify` | Record which pipeline phase a branch reached; `verify` fails when the record disagrees with git. |
| `dev project [--number N] [--apply]` | Mirror the computed board into a GitHub Project v2 board. Dry run unless `--apply`. |
| `dev run <door> [args]` | Dispatch a door to an agent CLI for headless or CI use. Prints the command unless given `--execute`. |
| `dev atlas check [files]` | Check that every box in `docs/atlas/*.md` (and older `docs/diagrams/*.md`) cites a file and line range that exist. `dev diagram …` is the old name and still works. |
| `dev atlas render <file> [--out page.html] [--offline]` | Write one offline HTML page for a diagram: Map, Story (the links played in order) and Cycle (open PRs, changes since drawn, stale sources); click a box for its code and sources on GitHub. `--offline` skips the PR lookup. |

```bash
python3 ~/.claude/.dev-root/scripts/dev.py doctor
```

`install.sh` puts `dev` on your `PATH` by linking it into `~/.local/bin` (or `~/bin`) when one of
those is already on your `PATH`. It never edits your shell profile and never replaces a `dev` that
belongs to another tool — if it can't link, it says so and prints the alias to use instead.

[User guide](GUIDE.md) · [Pipeline details](WORKFLOW.md)
