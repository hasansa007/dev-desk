---
type: index
reviewed: 2026-12-09
---

# Decisions in force

One line per decision that still holds. **Read this, not the ADRs.** Each line links the ADR that
carries the reasoning and the rejected alternatives; open one only when you need the why.

Keeping it short: a new decision adds one line here. An ADR is written only when a decision reverses
or amends an earlier one ([ADR 0064](adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md)), and
the line it replaces is edited in the same commit.

## Product

- Dev Desk is the Claude Code plugin `dev`: 15 doors, 4 hooks, one shared pipeline. There is no app. — [0064](adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md)
- Every task runs in its own git worktree; the project folder stays on its base branch. — [0017](adr/0017-a-tasks-shell-opens-in-its-own-worktree-when-asked.md)
- Paths inside the family resolve through one hidden symlink, `~/.claude/.dev-root`, never the clone path. — [0010](adr/0010-paths-point-at-the-install-root.md), [0054](adr/0054-the-install-root-is-one-hidden-symlink-not-a-skills-directory.md)
- A file one flow reads lives with that flow; the root holds only entry points. — [0015](adr/0015-files-live-with-the-flow-that-reads-them.md)

## Records

- ADRs live in `docs/adr/`, numbered, superseded rather than edited. — [0001](adr/0001-adrs-live-in-docs-adr.md)
- An ADR only for a reversal or a decision costly to undo, ~20 lines; anything else is one line here with its `rejected:`. This file is the only index. — [0068](adr/0068-adrs-only-for-reversals-one-index-short-form.md)
- `docs/` is tracked, so an ADR ships in the diff that makes its decision. — [0009](adr/0009-track-docs-so-an-adr-can-be-part-of-its-own-diff.md)
- The pipeline stays under the line ceiling in `docs/guide/CONTRIBUTING.md`, checked in CI. — [0007](adr/0007-raise-the-pipeline-line-ceiling-to-988.md)

## Pipeline

- Deep features cannot skip the architecture gate (Phase 6). — [0019](adr/0019-deep-features-cant-skip-the-architecture-gate.md)
- A walkthrough always asks for your approach before showing its own. — [0006](adr/0006-ask-for-their-approach-before-showing-yours.md)
- A ticket fans out into slices under an orchestrator, with its decisions asked up front. — [0049](adr/0049-a-ticket-fans-out-into-slices-under-an-orchestrator.md)
- A live `/dev` run counts as In progress until its first checkpoint. — [0061](adr/0061-a-live-dev-run-is-in-progress-until-its-first-checkpoint.md)

## Hooks

- Every merge asks, not only the one into prod; `gh api … /merge` counts as a merge; a remote branch or tag deletion asks; a bare `git push` from a protected branch is denied like a named one. These apply in this repo too: only the pipeline gates are exempt here. rejected: asking on prod merges only (a staging merge and an API merge went through with nobody asked) · denying remote deletions (they are routine after a merge; the developer decides, the hook only asks)
- `pre-prod` is protected like `staging` in both hooks. rejected: leaving it to `pr-gates` alone (`branch-guard` let the first write through)

## Skills

- A door's `description` stays under 1024 characters, trigger phrases included; detail lives in the body or in `references/`. rejected: long descriptions (the end, where the triggers are, is cut)
- `allowed-tools` pre-approves read-only commands only, in Claude Code's `Bash(cmd:*)` form; anything that writes, pushes, merges, kills or deletes still asks. rejected: bare command names (they matched no tool and approved nothing) · `Bash(git:*)` (it would pre-approve push and reset)
- `dev:launch` and `dev:findings` keep their spine in `SKILL.md` and move per-platform steps, the finder brief and the report template to `references/`, read at the step that points there.
- UI changes are verified through `dev:shots compare`: the project's `ui_matrix` (widths, themes, font scales, pages; `.devdesk/run.json`) on base and branch, with an overflow and bidi check per cell.

## Tracker and board

- `/dev:board` is the board; a GitHub Project board mirrors it and never decides. — [0008](adr/0008-replace-the-board-add-the-opportunity-door.md), [0011](adr/0011-the-project-board-mirrors-it-never-decides.md), [0053](adr/0053-kanban-is-renamed-board-in-the-door-and-the-folder.md)
- Board rules are a registry, `shared/board-rules.json`, pinned by a conformance test. — [0055](adr/0055-the-shared-board-rules-are-a-registry-both-readers-are-pinned-to.md)
- The doors propose `impact:` and `complexity:` labels; you correct them. — [0020](adr/0020-impact-and-complexity-are-labels-the-doors-propose.md)
- Without a tracker, work is recorded in `docs/backlog/`, and promoted on request. Its Done comes from its own file; it records its branch. — [0027](adr/0027-work-without-a-tracker-is-recorded-locally-and-promoted-on-request.md), [0037](adr/0037-a-local-card-carries-its-own-done.md), [0045](adr/0045-add-task-files-where-the-tracker-is-checks-for-duplicates-and-can-start.md)
- The active milestone is the top of the Plan order (`.devdesk/plan.json`), else the nearest due date. — [0046](adr/0046-one-task-model-three-views-findings-keeps-its-name.md)

## The flow

- Every door ends with one strip — findings › roadmap › board › #N plan › build › verify › docs › review › pre-prod › prod — with the steps done marked from evidence, where the developer is, and the next step (`shared/flow.md`). rejected: a `dev where` command (the developer would have to remember to run it, and that is the problem) · drawing the full diagram every time (too long to read on every door)

## Findings, the hunter

- `/dev:findings` hunts through four lenses: bugs, outdated APIs, weak tests, architecture. — [0064](adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md), [0042](adr/0042-survey-is-renamed-findings-in-the-app-the-door-and-the-folder.md)
- It files tickets in groups and names the code they share. — [0040](adr/0040-a-survey-files-tickets-in-groups-and-names-the-code-they-share.md)
- It is told its stops before it starts, and refuses past its agent limit. — [0043](adr/0043-a-findings-run-is-told-its-stops-before-it-starts.md)
- Consistent is not correct: it can recommend a new owner for state. — [0057](adr/0057-consistent-is-not-correct-findings-can-recommend-a-new-owner.md)
- It plans a fix for each confirmed finding, has a reviewer attack each plan and the lead review them as a set, and never writes the fix. — [0067](adr/0067-findings-plans-each-fix-and-has-the-plan-attacked.md)

## Diagrams

- `/dev:atlas` draws Mermaid in Markdown, `docs/atlas/<name>.md`, with an Evidence row citing a file for every box; no third-party renderer. — [0065](adr/0065-diagrams-are-mermaid-in-markdown-and-archify-is-removed.md)
- It draws `dataflow`, and a `ui` screen map when the repo has screens; `architecture` only when asked. — [0064](adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md), [0047](adr/0047-diagrams-are-architecture-data-flow-and-one-sequence-per-flow.md)
- Bare `/dev:atlas` offers a menu built from the repo (its flows, screens, existing and stale diagrams); an argument skips it.
- `dev atlas render` turns a diagram into one offline HTML page that draws the diagram itself (Map, Story, Cycle views; ADR 0066), so nothing is fetched at run time. The page is not committed; the Markdown is the source.
- `dev:diagram` is renamed `dev:atlas`; maps land in `docs/atlas/`, and `docs/diagrams/` and `dev diagram …` still work. — [0066](adr/0066-the-diagram-page-draws-itself.md)
- `dev:docs` fails a branch whose diagram cites a file or line range that no longer exists (`dev atlas check`). — [0065](adr/0065-diagrams-are-mermaid-in-markdown-and-archify-is-removed.md)

## Superseded by 0064 — the Mac app

Kept for history only: 0012, 0013, 0014 (the app half; `/dev:ui` stays retired), 0016, 0018, 0021,
0022, 0023, 0024, 0025, 0026, 0028, 0029, 0030, 0031, 0032, 0034, 0035, 0036, 0038, 0039, 0041, 0044,
0048, 0050, 0051, 0052, 0056, 0058, 0059, 0060, 0062, 0063.

## Superseded by 0065 — Archify

Kept for history only: 0002, 0003, 0004, 0005, 0033. ADR 0047's choice of diagram types still holds.
