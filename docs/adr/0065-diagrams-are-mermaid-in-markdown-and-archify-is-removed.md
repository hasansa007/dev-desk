# 0065 — Diagrams are Mermaid in Markdown; Archify and `dev:arch` are removed

Status:  Accepted
Date:    2026-12-08
Commit:  (this commit)

Reverses [ADR 0002](0002-diagrams-land-in-the-repo.md), [0003](0003-the-staleness-probe-bumps-the-revision.md),
[0004](0004-compare-cited-paths-not-the-whole-tree.md), [0005](0005-re-assert-head-before-validating.md) and
[0033](0033-every-diagram-type-lands-in-docs-arch.md): all of them describe Archify's IR, pins and HTML.
[ADR 0047](0047-diagrams-are-architecture-data-flow-and-one-sequence-per-flow.md)'s choice of types stands.

## Context

`dev:arch` rendered through Archify, an external package fetched as an unpinned branch archive at run
time. It was the family's one third-party dependency. Its output was a ~750 KB HTML file beside a JSON
IR, and its evidence pinned each node to one commit, so a squash merge orphaned the pin: two of the
three committed diagrams cited commits no fresh clone could resolve, and all of them still drew the Mac
app removed by ADR 0064. Evidence worked for `architecture` only.

> Stated by the developer, 2026-12-08: delete Archify and build something new in its place, so the old
> one is gone and the new one works and is simple.

## Decision

1. **`dev:diagram` replaces `dev:arch`.** It writes one file, `docs/diagrams/<name>.md`: front matter,
   a Mermaid block, and an `## Evidence` table with one row per node citing a path, folder or
   `path:start-end`.
2. **`dev diagram check`** (in `scripts/dev.py`, stdlib) checks that every node has a row, every row is
   a node, and every cited file and line range exists in the tree now. Evidence applies to every type.
3. **`dev:docs` runs that check** in place of the Archify probe, plus the existing re-read of touched
   cited files.
4. `docs/arch/` (Archify HTML and IR) and `docs/assets/dev-journey.png` (rendered from it) are deleted.

## Rejected

- **Keep Archify, pin a version.** Still a run-time download of an unaudited package for one door, and
  the commit-pin model still breaks on squash merges.
- **Mermaid with no check.** A picture is trusted more than prose because it looks checked; without the
  citation check it would rot silently.
- **Pin evidence to a commit, as Archify did.** Checking against the tree as it is now cannot be
  orphaned by a merge, and is what `dev:docs` needs to know.

## Consequences

- No third-party dependency remains. Diagrams render on GitHub, in Obsidian and in most editors.
- The check proves citations, not shape: a wrong edge between existing files passes. `dev:docs` still
  asks a person to look when the architecture changes.
- Mermaid syntax is not validated locally; a broken block shows a render error on GitHub.
