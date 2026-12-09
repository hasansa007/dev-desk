# dev:launch-kill — history

Moved out of `skills/launch-kill/SKILL.md` on 2026-12-09 (ADR 0068): the incidents
behind its rules. The skill keeps only what is proven and what is not.

**2026-08-05 — killing the port holder orphans the background worker.** Three `worker.py` processes
were found alive with PPID 1, started Aug 1, Aug 4 and Aug 4 — one leaked per dev session. All three
carried `DATABASE_URL=…127.0.0.1:54322`, the same local `build_jobs` queue as the live worker: four
consumers racing for the same jobs, three running code up to five days stale.

`.vscode/dev.sh` runs the worker in a `( … ) &` subshell and traps `kill $WLOOP`, where `$WLOOP` is
the **subshell**, not the worker. Killing the listener makes `npm` exit, which fires the trap, which
kills the subshell — and `worker.py` reparents to init and polls on. `lsof -ti:3007 | xargs kill`,
which `dev:launch` printed as its "Stop:" line until this tool replaced it, is exactly that command.

**The durable fix belongs in `dev.sh`** — trap the worker's own PID, or kill the process group. This
tool cleans up after the bug; it does not remove it.

**2026-08-05 — first real run.** It freed `:3007`, killed the 7-process chain, spared
the soak test and Supabase — and left one orphan, because 4.2 listed descendants *after* the kill
and Phase 6 only counted them. Both fixed above. A dry run had passed cleanly the same day: dry mode
never kills, so it cannot expose a defect that only appears *after* something dies. **A dry run is
not a run.**

**2026-08-05 — second run, end to end, clean.** Server started from the fixed `dev.sh`, then killed
by this tool with an unrelated project deliberately left running on `:3000` as a foreign control:

```
:3007 free · worker.py count=0 · no leftover chain
other project :3000 still up · supabase :54321 up
```

It also falsified the phase's own rationale: SIGTERM at the root was swallowed by `railway run`, the
trap never fired, the poll ran its full budget and SIGKILL did the work. Right outcome, wrong reason
— which is why 4.2 now TERMs the members directly before escalating.

**Proven:** Phases 3–6 end to end, the pre-kill snapshot, the ownership boundary (a live foreign
server survived), and the orphan sweep.

**2026-08-05 — rung 2, tested against both failure shapes.** Root that does not *forward* TERM
(the `railway` case): rung 1 left the children orphaned, rung 2 reached them directly, their own
traps fired and cleaned up — **no SIGKILL needed**. Root that *ignores* TERM via `trap "" TERM`:
useless, because `SIG_IGN` is inherited across fork/exec, so the whole subtree ignores it and only
the reap ends it. Both shapes end at zero survivors; they differ only in whether the shutdown is
graceful.

**Undated, therefore unproven:** the harness-shell stop list in 4.1 beyond the one `zsh -c` shape it
has met, and the extension gate on a project whose worker is not a `.py`.
