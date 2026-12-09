# 0068 — ADRs only for reversals, in a short form, with one index

Status:   Accepted · 2026-12-09
Reverses: `skills/docs/SKILL.md` — *"a decision with a rejected alternative → a new ADR"*; amends 0001 (`docs/adr/README.md` as the index)

## Decision
- `dev:docs` asks for an ADR only when a decision reverses or amends an earlier one, or is costly to
  undo (data model, public API, dependency, migration). Any other decision is one `DECISIONS.md` line
  carrying `rejected: <option> — <why>`.
- The ADR shape is Status / Reverses / Decision / Rejected / Evidence, about 20 lines.
- `docs/DECISIONS.md` is the one index. `docs/adr/README.md` keeps the convention and loses its table.
- The five `## Scar tissue` sections move to `docs/history/<door>.md`; each door keeps a `## Status`
  with what is proven and what is not.

## Rejected
- Dropping ADRs: a reversal with no recorded loser gets re-proposed — the reason 0001 exists.
- Keeping both indexes: every decision cost two edits, and they drifted.
- Moving the inline "Observed …" notes out too: each sits under the rule it explains and tells the agent
  running the door how far the rule reaches. Only the end-of-file history moved.

## Evidence
67 ADRs in this repo, typically 40–60 lines, each needing a README row and a DECISIONS line. The
developer, 2026-12-09: *"regarding the ADRs, do we need it, how it can be more efficent for both u and i"*.
