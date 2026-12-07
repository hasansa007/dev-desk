# 0064 — Dev Desk is a Claude Code plugin; the Mac app is removed

Status:  Accepted
Date:    2026-12-07
Commit:  (this commit)

Reverses [ADR 0012](0012-the-mac-app-lives-in-apps-desk.md) and every decision that only shaped the app —
listed under *Superseded* in [`docs/DECISIONS.md`](../DECISIONS.md).
Amends [ADR 0008](0008-replace-the-board-add-the-opportunity-door.md) (the opportunity door is gone),
[ADR 0019](0019-deep-features-cant-skip-the-architecture-gate.md) (`dev:audit` no longer checks it) and
[ADR 0047](0047-diagrams-are-architecture-data-flow-and-one-sequence-per-flow.md) (no sequences).

## Context

The app — about 31,000 lines of Swift plus 10,600 of tests — was good in theory and costly in practice:
nobody else works on it, every door change had a second reader to keep in step, and it competed with
apps that already host the `claude` CLI. The value was never the window. It was the doors, the
pipeline, the hooks and one worktree per task, and all of those already ship as the `dev` plugin.

> Stated by the developer, 2026-12-07: the app is right in theory but not in practice, with no one
> working on it and following it up; delete it, and use the plugins from Loop, super.engineering or
> the terminal through the Claude CLI.

## Decision

1. **The plugin is the product.** `apps/desk/`, its two workflows and its Swift conformance suite are
   deleted. The plugin runs wherever the `claude` CLI runs.
2. **The per-task worktree stays.** The pipeline creates it; the app only displayed it.
3. **Fewer doors, 21 → 15:**
   - `dev:create` replaces `create-issue`, `create-bug` and `create-epic` — one door, one section per type.
   - `dev:code-review #N` replaces `dev:review` — Phase 15 is its second mode.
   - `dev:findings` is the hunter, with four lenses — bugs, outdated APIs, weak tests, architecture —
     and replaces `dev:ideation` and `dev:insights`.
   - `dev:audit` is removed; `pr-gates.sh` keeps the mechanical presence checks.
4. **`dev:arch` draws `dataflow` by default and a `ui` screen map when the repo has screens.**
   `architecture` stays only when asked for by name, as the one type whose pins can be re-checked;
   `sequence` is no longer drawn.
5. **`docs/DECISIONS.md` is the readable record.** One line per decision in force. ADRs stay the
   archive, and a new one is written only when a decision reverses an earlier one.

## Rejected

- **Freeze the app instead of deleting it.** A frozen app still reads the doors' files and breaks
  silently when they change. Git history keeps every line if it is ever wanted back.
- **Keep both, with a lean app.** Halves the maintenance cost, not removes it, for a window nobody
  else uses.
- **Keep all 21 doors.** Three filing doors differed only in a template; three discovery doors read the
  same flows; review and code-review share one subject, the diff.
