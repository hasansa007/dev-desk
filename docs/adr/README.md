---
type: index
reviewed: 2026-12-09
---

# Architecture Decision Records

One file per decision, `NNNN-kebab-title.md`. The number is allocated by reading this directory,
never guessed. A landed ADR's `## Decision` is never edited — it is superseded by a new one and its
`Status:` updated to point there. An ADR with an empty `## Rejected` is a note, not an ADR.

Owned by `dev:docs`, which requires one only for a decision that reverses or amends an earlier one, or
is costly to undo; any other decision is one line in `DECISIONS.md`. See [0001](0001-adrs-live-in-docs-adr.md) for the convention itself.

**The index is [`../DECISIONS.md`](../DECISIONS.md)** — one line per decision in force, superseded numbers
listed under its `Superseded` headings. This directory is the archive behind it, and has no table of its
own (ADR 0068): two indexes were two edits per decision. `ls` lists the files in order.

ADRs marked *superseded* are history, not rules in force.
