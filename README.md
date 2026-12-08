# Dev Desk

**A Claude Code plugin that takes a GitHub issue or a plain description to production, one git
worktree per task.**

It investigates a problem, plans a solution, writes the code in the task's own worktree, and
verifies the change before release. You approve the decisions that matter: what to build, which
approach to take, when to merge, and when to promote to production. It runs wherever the `claude`
CLI runs.

## Install

The repo is its own plugin marketplace:

```bash
claude plugin marketplace add hasansa007/dev-desk
claude plugin install dev@dev-desk
```

Inside a Claude Code session the same thing is `/plugin marketplace add hasansa007/dev-desk` and
`/plugin install dev@dev-desk`. Restart Claude Code, then check that a door is there, for example
`/dev:board`.

### Update

```bash
claude plugin marketplace update dev-desk
claude plugin update dev@dev-desk
```

Restart Claude Code to load the new version.

### Other CLIs (Codex, Antigravity) or no plugin

```bash
git clone https://github.com/hasansa007/dev-desk.git && dev-desk/install.sh
```

`install.sh` links the checkout into the skill directories that exist and skips Claude Code when the
plugin is installed, so you never get every door twice. Installed this way the hooks do not come
with it and the root door keeps its bare name, `/dev`. See [hooks/README.md](hooks/README.md).

Either way, every path inside the family resolves through one install root,
`~/.claude/.dev-root`. The plugin maintains it from its SessionStart hook; `install.sh` writes it
otherwise. A clone that was never installed has no root and the doors cannot find their files.

## Use

```text
/dev:dev #496
/dev:dev fix the course list losing its scroll position
/dev:dev
```

The root door is **`/dev:dev`** under the plugin, because a plugin namespaces every skill under its
own name (`/dev` after `install.sh`). With no argument it **orients**: it reads where the repo is
and offers the two or three doors that fit, such as resuming work in flight, opening the board,
stocking an empty tracker, or setting up a new project. It is read-only and never starts work.

### The doors

| Door | What it does |
|---|---|
| `/dev:dev` | The full pipeline, from issue or description to production |
| `/dev:board` | What you are on, what is queued and what is next, plus moving a card |
| `/dev:create` | File an issue, bug or epic |
| `/dev:roadmap` | Propose what to build next, from the gaps and findings the repo already recorded |
| `/dev:findings` | Hunt the codebase for bugs, outdated APIs, weak tests and architecture problems |
| `/dev:verify` | Run the verification checklist on an existing branch, in the real app |
| `/dev:docs` | Check that docs, ADRs and PROJECT_MAP are current before a merge |
| `/dev:code-review` | Review a branch's diff, verifying each finding against the code |
| `/dev:comment-budget` | Bring existing comments down to one line each |
| `/dev:pre-prod` | Push, open the PR, run the pre-merge gates, merge to pre-prod |
| `/dev:prod` · `/dev:rollback` | Promote verified work to production, or recover a broken release |
| `/dev:launch` · `/dev:launch-kill` | Build and launch the app (simulator, device, or web dev server), and stop it |
| `/dev:shots` | Capture screens from the running app, sized for the stores if asked |
| `/dev:atlas` | Draw one map of the system where every box cites the file it stands for, and open it as a page: Map, Story (the data moving step by step) and Cycle (open PRs, changes, stale sources); bare, it offers a menu |

Each door's inputs, outputs and examples are in the
**[command reference](docs/guide/COMMANDS.md)**.

### Hooks

The plugin installs four hooks: `branch-guard` denies a write on a protected branch, `pr-gates`
checks a PR body and a push, `teardown` blocks a stop while debug Chrome is alive, and
`context-load` injects PROJECT_MAP at session start. `branch-guard` applies in every repo you work
in. Details in [hooks/README.md](hooks/README.md).

### `dev`, the optional helper

A stdlib-only Python script for the parts that are computed rather than judged: `dev doctor`,
`dev board`, `dev state`, `dev project`, `dev run`, `dev atlas check`, `dev atlas render`. Every door works without it. `install.sh` puts it
on your `PATH` when `~/.local/bin` or `~/bin` already is; otherwise run
`python3 ~/.claude/.dev-root/scripts/dev.py doctor`.

## Learn more

- [Getting started](docs/guide/GETTING-STARTED.md): first install, first run, and the four situations.
- [Command reference](docs/guide/COMMANDS.md): every door, with worked examples.
- [User guide](docs/guide/GUIDE.md): usage, compatibility, and troubleshooting.
- [Workflow](docs/guide/WORKFLOW.md): phases, approvals, and known limitations.
- [System model](docs/guide/SYSTEM-MODEL.md): the layers and what is not built yet.
- [Decisions](docs/DECISIONS.md): every decision in force, one line each.
- [Contributing](docs/guide/CONTRIBUTING.md): structure, design rules, and maintenance.

Dev Desk was also a Mac app until 2026-12-07; the plugin is now the whole product
([ADR 0064](docs/adr/0064-dev-desk-is-a-plugin-and-the-mac-app-is-removed.md)).

MIT. Built with [Claude Code](https://claude.com/claude-code).
