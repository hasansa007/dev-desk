# dev:board — history

Moved out of `skills/board/SKILL.md` on 2026-12-09 (ADR 0068): the incidents
behind its rules. The skill keeps only what is proven and what is not.

**2026-08-05 — bare `/dev` had no defined behaviour.** Entry 1's routing table had three rows —
issue ref, family name, free text — and **no row for empty input**. A bare `/dev` fell toward the
free-text row, whose Entry 2 reads *"the argument text is the feature description"*; with no
argument there is no seed, so the outcome was whatever got improvised, up to and including cutting
a branch for an invented feature at Phase 3. This door is that missing row.

**2026-08-05 — first run against a real tracker found two design errors** (15 open / 135 closed).
Both are written up at 4.1 and 4.3: a bare `#N` grep invented an epic child and would have reported
1/5 instead of 0/4, and two branches carrying 7 unmerged commits between them were invisible because
their issues are closed. The first was caught only because the *right* answer and the *wrong* answer
differed — the earlier draft printed `0/4` correctly by luck, from a method that computes `1/5`.

**2026-09-10 — the rules moved into code, and the scar came with them.** Phases 3–5 are now also
`scripts/dev.py`, where 4.1's parse is a tested function whose fixture is that exact epic body —
four checklist children plus the same roadmap issue twice in prose. The prose above remains the
specification; the code is an implementation of it, and the fallback in Phase 0 exists so this door
never depends on it.

**Proven:** the single-fetch shape, the priority mix, the epic-parent-not-startable rule, the
task-list child parse, and the unmerged-commit test (a merged branch correctly silent at 0, two
unmerged ones correctly flagged).

**Undated, therefore unproven:** CURRENT detection from a branch name, slice ordering, the `stats` /
`all` / label-filter arguments, the whole of Phase 7 (no write has yet been made through this door),
and the QUEUE column (no repo it has run against has had a milestone).
