# 0066 — The diagram page draws itself, and `dev:diagram` becomes `dev:atlas`

Status:  Accepted
Date:    2026-12-08
Commit:  (this commit)

Amends [ADR 0065](0065-diagrams-are-mermaid-in-markdown-and-archify-is-removed.md): the Markdown file
stays Mermaid, but `dev diagram render` no longer inlines the vendored Mermaid to draw the page.

## Context

The page rendered through Mermaid's own layout. On the Compass diagrams that layout bent most links
several times and crossed them, and the page read as a copy of Archify's look. Crossings and bends cost
a reader as much as an extra box, and readers follow one steady direction when there is one (Störrle,
78 participants); developers read a system top-down, overview to module to code (CodeMap, ICPC 2026).

> Stated by the developer, 2026-12-08: something new that carries the same idea but is clearer and
> less wordy, and ties the diagram to dev-desk and the development cycle.

## Decision

1. `scripts/dev.py` reads the Mermaid block as data (`diagram_graph`): boxes, links in the order
   written, labels, `subgraph`s.
2. `scripts/diagram-viewer.html` lays it out itself: columns by the longest path along the links,
   lanes from the subgraphs, rows pulled toward linked boxes, and lines that are straight or have
   square corners. ~100 KB instead of ~3.6 MB.
3. Three views: **Map**, **Story** (the links played in written order) and **Cycle** (open PRs from
   `gh`, commits after `drawn-at` from `git log`, stale sources from `dev diagram check`). A box opens
   a panel with Overview, Code and Sources tabs.

4. **The door is renamed `dev:atlas`**, `dev atlas check` / `dev atlas render`, and new maps land in
   `docs/atlas/`. Each diagram is one map of the project's atlas. `docs/diagrams/` is still read and
   `dev diagram …` still runs, so repos drawn before the rename keep working.

> Chosen by the developer, 2026-12-08: `dev:atlas`, over `dev:map`, `dev:pulse` and keeping `dev:diagram`.

5. `scripts/vendor/` (Mermaid 11.17.2) is deleted: nothing uses it.

## Rejected

- **Keep Mermaid's layout and restyle it.** The bends and crossings come from the layout, not the
  colours.
- **A general layout library.** A third-party file again, for diagrams of a dozen boxes.
