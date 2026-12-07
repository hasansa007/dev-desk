---
type: guide
reviewed: 2026-09-25
---

# System model

What dev-desk is made of, which part holds what, and which part wins when two disagree.

[Guide](GUIDE.md) · [Workflow](WORKFLOW.md) · [Commands](COMMANDS.md) · [Diagram](../arch/dev-system.html)

The family is a set of doors — `/dev` and 15 siblings, shipped as the Claude Code plugin `dev` — that run one shared pipeline, [`shared/pipeline.md`](../../shared/pipeline.md), against a repository's git history and its GitHub tracker. The doors write what they learn into files the next run reads back: `PROJECT_MAP.md`, ADRs, dated reports and per-branch checkpoints. Two optional helpers sit beside them: the `dev` CLI, which records checkpoints and computes the board, and four Claude Code hooks, which check tool calls at the points the pipeline names.

## The four layers

| Layer | Holds | Written by |
| --- | --- | --- |
| 1 · Truth | git branches and commits; GitHub issues, milestones and PRs | git and GitHub, through the doors |
| 2 · Memory | `PROJECT_MAP.md`, `docs/adr/`, `docs/findings/` reports, `.dev/<branch>.json` | Phases 10 and 12, `dev:findings`, `dev state checkpoint` |
| 3 · Engine | the doors; `shared/pipeline.md`, Phases 0–16; four human gates: 5 discuss · 6 architecture · 14 merge · 16 prod | prose, executed by the agent |
| 4 · Helpers | the `dev` CLI: `state · board · run · project · doctor`; hooks: `branch-guard`, `pr-gates`, `teardown`, `context-load` | `scripts/dev.py`, `hooks/` |

Each layer is authoritative over every layer numbered above it, so when a checkpoint or a map disagrees with git, git wins.

### Where the doors write

A doc's type comes from its `type:` front matter, else from its folder, so a frozen artifact is typed without ever being edited. [`skills/docs/docs.base`](../../skills/docs/docs.base) is the Obsidian Base that reads this mapping; `dev:docs` offers to copy it into a repo.

| Folder | Written by | Type | Reviewed? |
| --- | --- | --- | --- |
| `specs/`, `docs/superpowers/` | Phase 7; the superpowers brainstorming and planning skills | `spec` | no — frozen |
| `docs/findings/` | `dev:findings` | `findings` | no — frozen |
| `docs/adr/` | Phase 12, `dev:docs` | `adr` | no — superseded, never edited |
| `docs/arch/` | `dev:arch` | — (HTML/JSON; the Base shows Markdown only) | re-pinned by Phase 12 |
| `PROJECT_MAP.md` | Phase 10 | `map` | yes |
| a report, a mockup, a decision log or a snapshot, by `type:` | the repo | `report`, `design`, `history`, `artifact` | no — frozen |
| anything else in `docs/` without `type:` | the repo | `untagged` | yes |

A frozen doc is a record: it is never reviewed, and never deleted as "old" — the Base keeps it out of *Needs review* instead. A living doc carries `reviewed:`, which `dev:docs` stamps when it confirms the doc current.

## No container

Dev Desk was also a Mac app that read these records and ran each task's shell and agent in its own
worktree. It was removed on 2026-12-07 ([ADR 0064](../adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md));
the plugin runs wherever the `claude` CLI runs — a terminal, or any app that launches it. The per-task
worktree stays: the pipeline creates it.

## See also

- [ADR 0064 — the plugin is the product and the Mac app is removed](../adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md)
