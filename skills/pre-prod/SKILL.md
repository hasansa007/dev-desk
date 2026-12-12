---
name: pre-prod
description: >
  Take finished work to PRE PROD — push, open the PR, run the pre-merge gates (docs, code review),
  then merge to the pre-prod branch (`staging`, typically). Ends at pre prod, never at
  production.
  Trigger when the user says "open a PR for this", "PR this branch", "merge to staging", "take this
  to staging", "ship this to pre prod", or when work is finished and needs to reach the shared
  environment. NOT for promoting staging to production — that is `dev:prod`.
allowed-tools: ["Bash(gh issue view:*)", "Bash(gh issue list:*)", "Bash(gh pr view:*)", "Bash(gh pr list:*)", "Bash(gh pr diff:*)", "Bash(gh pr checks:*)", "Bash(gh repo view:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)"]
---

# Dev — Pre Prod

Standalone entry into **Phase 14 — PR Creation → Review → Merge → Pre Prod**.

## Input

A branch with the work committed. The base is the **pre-prod branch** resolved by
`shared/entry.md` — never assume it.

## Run

1. Read `~/.claude/.dev-root/shared/entry.md` and apply it. **State the resolved base branch
   before doing anything** — getting this wrong means a PR that never deploys.
2. Read `~/.claude/.dev-root/shared/pipeline/15-phase-14-pr-and-merge.md` → execute **Phase 14** in full, including the
   `Phase 14 Additions` from `dev/SKILL.md` when the source is a GitHub issue (`Closes #N`, labels).

## The sequence and its guards

**push → PR → review → merge → pre prod.** The sequence, the pre-merge gates, the runbook override,
the required PR sections and the commit-hygiene rules are all written in **Phase 14** and Universal
Rules — and only there. This door is loaded alongside the pipeline, not instead of it; a gate copied
here is a gate that will disagree with Phase 14 the first time either is edited.

The one thing worth saying twice, because getting it wrong is silent: **this ends at PRE PROD.**
Never report the work as "shipped" or "live".

## Next — ask, never stop flat

**First, print the flow strip** (`~/.claude/.dev-root/shared/flow.md`): mark the steps done, show where the developer is and what is next, then give the ask below.

End by naming what remains and asking (`entry.md` → *Never end silently*):

> "Merged to `<pre-prod branch>` — this is pre prod, not production. Phase 16 (`dev:prod`) promotes
> it, and it needs its own decision plus any pending migrations applied first. Promote now, or let
> it sit in pre prod?"

`dev:code-review #N` (Phase 15) if reviewers request changes — it loops back into these gates, not forward.
