# dev:code-review — history

Moved out of `skills/code-review/SKILL.md` on 2026-12-09 (ADR 0068): the incidents
behind its rules. The skill keeps only what is proven and what is not.

**2026-09-10 — Phase 13 was the one phase with no door.** Phases 11, 12 and 14 each had one
(`dev:verify`, `dev:docs`, `dev:pre-prod`); 13 was ~18 lines in `shared/pipeline.md` that said *run
`/code-review`*. The family's own architecture diagram carried the observation as a card: *"Phase 13
is /code-review — 20 lines that say run it."*

That gap had a cost beyond tidiness: the protocol around the engine — the spec-compliance pass, the
diff-triggered security pass, verdict handling, re-running Phase 11 rows — lived only inside a phase
description, so invoking the review directly skipped all of it and looked complete.

**The engine stayed.** Replacing a working fan-out with a hand-rolled one would have been a
downgrade wearing a family name. This door owns the protocol and calls the engine.

**Run 2026-09-12 twice, and 2026-09-30 over another repo's merged range** (`baseline...main`, a
take-home). The spec table ran against a README's required behaviours; the engine's findings needed
their line numbers remapped; the ADRs in the diff went unread, and a design discussion afterwards found
the ownership problem the review had split into four separate findings. Phases 4b's ownership lens and
4c came from that run. The `--quick` path and the re-verification trigger are still designed, not observed.
