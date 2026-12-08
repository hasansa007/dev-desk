# Dev Desk

**A Claude Code plugin that takes a GitHub issue or a plain description to production, one git worktree per task.**

It investigates a problem, plans a solution, writes the code in the task's own worktree, and verifies
the change before release. You approve the decisions that matter — what to build, which approach to
take, when to merge, and when to promote to production. It runs wherever the `claude` CLI runs: a
terminal, or any app that launches it.

Dev Desk was also a Mac app until 2026-12-07; it was removed and the plugin is the product
([ADR 0064](docs/adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md)).

## Using it

```text
/dev #496
/dev fix the course list losing its scroll position
```

Bare `/dev` **orients**: it detects where the repo actually is and offers the two or three doors that
fit — resume work in flight, open the board, stock an empty tracker, or set up a fresh project. It is
read-only and never starts work.

![The dev workflow, from discovery to production](docs/assets/dev-journey.png)

*Rendered by [Archify](https://github.com/tt-a1i/archify) from `docs/arch/dev-journey.architecture.json`, where every box is pinned to a real file at a real commit. Step 1 is bare `/dev`, which detects which of four situations you are on; the numbered path that follows is the discovery route, for a codebase you do not know. `docs/arch/dev-family.html` predates the 2026-12-07 trim and still draws 21 doors.*

**→ [Command reference](docs/guide/COMMANDS.md)** — every door, what each one takes and returns,
with worked examples.

### Installing the skill

**Claude Code — as a plugin.** The better path: a plugin carries the [hooks](hooks/README.md) as well
as the doors, and the symlink below cannot. The repo is its own marketplace, so point Claude Code at
it:

```text
/plugin marketplace add hasansa007/dev-desk
/plugin install dev@dev-desk
```

Restart Claude Code, then check a door is there — `/dev:board`, say. The root door is **`/dev:dev`**
on this path, not `/dev`: a plugin namespaces every skill under its own name. Four hooks come with
it: `branch-guard` denies a write on a protected branch, `pr-gates` checks a PR body and a push,
`teardown` blocks a stop while debug Chrome is alive, and `context-load` injects PROJECT_MAP at
session start. `branch-guard` becomes global this way, which is safe — it exempts the repo it ships
in — but every repo you work in gets the protected-branch rule.

**Codex, Antigravity, or Claude Code without the plugin:**

```bash
dev-desk/install.sh
```

Links the checkout into the skill directories that exist, skips the ones that don't, and skips Claude
Code when the plugin is installed, so the two never give you every door twice. Installed this way the
hooks do not come with it and `/dev` keeps its bare name — see [hooks/README.md](hooks/README.md).

**Installing is required, not optional.** Every path inside the family resolves through the install
root (`~/.claude/.dev-root/…`), which is what lets it run on any machine regardless of where you
cloned it. A clone that has never been installed has no root to resolve against.

### `dev` — the optional helper

A stdlib-only Python helper for the parts that are computable rather than judged: `dev doctor`,
`dev board`, `dev state`, `dev project`, `dev run`. Every door works without it; when it's there, the
doors use it instead of doing the same work by hand. `install.sh` puts it on your `PATH` when
`~/.local/bin` or `~/bin` already is. Details in the
[command reference](docs/guide/COMMANDS.md#dev--the-optional-helper).

## Learn more

- [Getting started](docs/guide/GETTING-STARTED.md) — first install, first run, and the four situations.
- [Command reference](docs/guide/COMMANDS.md) — every door, with worked examples.
- [User guide](docs/guide/GUIDE.md) — usage, compatibility, and troubleshooting.
- [Workflow](docs/guide/WORKFLOW.md) — phases, approvals, and known limitations.
- [System model](docs/guide/SYSTEM-MODEL.md) — the layers and what's not built yet.
- [Decisions](docs/DECISIONS.md) — every decision in force, one line each.
- [Contributing](docs/guide/CONTRIBUTING.md) — structure, design rules, and maintenance.

MIT. Built with [Claude Code](https://claude.com/claude-code).
