# 0067 — Findings plans each fix and has the plan attacked, before anything is built

Status:   Accepted · 2026-12-09
Reverses: `skills/findings/SKILL.md` — *"It suggests. It never implements."* (now: *it plans, never implements*)

## Decision
- Phase 7c: one planner per group or ungrouped CONFIRMED entry, briefed by the lead (main context) with
  Phase 6 and the ADRs at the fix site. A plan names approach, changes, a test that fails today, risk.
- One refuting reviewer per plan (SOUND / REWORK / UNSOUND), one rework round, else `plan: held`.
- The lead reviews the plans as a set: conflicting edits, Phase 6/ADR contradictions, missing `needs`.
- Plans reach the issue in `## Suspected` as a reviewed proposal; `/dev #N` still plans at Phases 5–7.
  Under `--walkthrough=alert` a plan is written only after the developer answers. `--no-plans` opts out.

## Rejected
- A new door chaining findings → plans → `/dev` → code-review: duplicates findings' fan-out and blurs finding with building.
- Two reviewers per plan, as Phase 5: a plan is not filed as fact, and `/dev #N` re-plans anyway.
- A diff inside the plan: implementation by another name, and it anchors harder than prose.

## Evidence
The developer, 2026-12-09: *"i'm talking about findings and a fix plan - before the fix"*.
