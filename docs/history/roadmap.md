# dev:roadmap — history

Moved out of `skills/roadmap/SKILL.md` on 2026-12-09 (ADR 0068): the incidents
behind its rules. The skill keeps only what is proven and what is not.

**2026-09-10 — written to close a loop that had no terminator.** Before this door, nothing in the
family created a milestone: the only mention of the word in the real files was a `gh issue view
--json …,milestone` in `SKILL.md` that fetched the field and never used it. `dev:board`'s QUEUE
column existed but had never rendered, because nothing made a queue.

**The reference framework this was modelled on generated roadmaps with competitor analysis** — 17
features, MoSCoW priorities, 24 competitor insights. That half was deliberately not adopted: its
claims cannot be checked against the repo, and every other door in this family refuses to file what
it cannot verify. A roadmap is the artifact where that discipline matters most, because it is the
one people plan from.

**2026-09-16 — first real run (studyhub-deploy): 5 milestones, 13 parents, and 4 of those parents
duplicated open issues.** Phase 2 read the tracker and Phase 6 created a parent per epic line anyway,
so reading was never acting. The next day's survey filed 10 bugs into none of the 5 milestones.
Closed 2026-09-18; *Adopt before you create*, the survey-freshness alert and the `NET` line exist
because of it.

**Still unproven:** the `roadmap-declined` round trip (one decline, #771, never yet re-read by a later
run), and whether three-to-five themes is the right ceiling.
