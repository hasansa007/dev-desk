---
type: map
reviewed: 2026-09-21
---

# PROJECT_MAP

The pipeline's memory. Phase 1 loads it; Phase 4 skips its exploration fan-out when this file
already covers the area — so **an entry here that is wrong costs more than one that is missing.**

Maintained by Phase 10 of any `/dev` run.
Created 2026-09-10.

---

## TECH_STACK

**This repo is a skill family, not an application.** It ships prose that agents execute, plus a
small deterministic helper.

| | |
|---|---|
| Doors | 15 × `skills/<name>/SKILL.md`, plus the root `SKILL.md`, shipped as the Claude Code plugin `dev` (`.claude-plugin/`) |
| Shared contracts | `shared/entry.md` (workspace + write boundary) and `shared/pipeline.md` (17 phases; 11–14 each have a door) — the files nearly every door reads |
| Flow files | a file one flow reads lives with that flow ([ADR 0015](docs/adr/0015-files-live-with-the-flow-that-reads-them.md)): `platforms/web/` and `platforms/mobile/` hold each platform's `MASTER_PROMPT.md`, `FEATURE_PROMPT.md` and Phase 10/11/14 overlays (`pipeline-web.md`; `pipeline-{ios,android,kmp}.md`); `skills/prod/prod-secrets*.md` is the production secrets pre-flight |
| Helper CLI | `scripts/dev.py` — **stdlib only**, Python 3.9-compatible. `state` · `board` · `run` · `doctor` · `project` |
| Hooks | `hooks/*.sh` — bash + `jq`, installed into `~/.claude/hooks/` |
| Tests | stdlib `unittest`, one file per script under `tests/<area>/test_*.py`, run as `PYTHONPATH=. python3 <file>` |
| CI | `.github/workflows/` — `line-budget.yml` (sums `shared/pipeline.md` + `shared/pipeline/*.md` against the ceiling and count in `docs/guide/CONTRIBUTING.md`; it measured the index alone from the 2026-09-14 split until #90 and was red on every run for a week),  and `tests.yml`. Each installed **on its own**; `hooks/pr-gates.yml`, beside the `pr-gates.sh` hook that mirrors it, is a template for *other* repos and is deliberately never installed here |
| Install | `install.sh` symlinks the clone into each CLI's skills dir as `dev`, maintains the family's root at `~/.claude/.dev-root`, and links `scripts/dev.py` as the `dev` command into `~/.local/bin` (or `~/bin`) when one is already on `PATH`. A **plugin** install creates no per-CLI link, so `context-load.sh` maintains the same root from its SessionStart hook ([ADR 0054](docs/adr/0054-the-install-root-is-one-hidden-symlink-not-a-skills-directory.md)). **`apps/desk/install.sh` is a different thing**: it builds Dev Desk Release, ad-hoc signed, into `~/Applications` — the bundle you actually open, which is not the DerivedData one Xcode builds (ADR 0024's context) |

**Paths inside the family are the INSTALL ROOT** (`~/.claude/.dev-root/…`), never the clone path.
Absolute on purpose: doors run inside somebody else's repo, where a relative `shared/entry.md`
resolves to nothing.

**Agent CLIs with verified non-interactive invocations:** `claude -p`, `codex exec`. Antigravity
and Gemini are not supported — see ORPHANS.

## SYSTEM_FLOW

**One pipeline; every door is an entry into it at a different floor.**

```
bare /dev ─▶ dev:board (board) ─▶ name an issue ─▶ /dev #N
#N | free text ─▶ Phases 1-8 (reason) ─▶ 9-10 (build) ─▶ 11-13 (gates) ─▶ 14 (PR ▸ merge)
```

**Four gates stop for a human on purpose:** Phase 5 (discuss), 6 (architecture), 14 (merge),
16 (prod). Everything between them runs without asking.

**The stocking loop** — what puts work on the board:

```
dev:findings  bugs · outdated APIs · weak tests · architectural drift ─▶ docs/findings/<date>.md
                                             │
dev:roadmap   reads those + the repo's own recorded gaps + ORPHANS & PENDING below
              └─▶ milestone (= dev:board's QUEUE) + epic parents, PARENTS ONLY
                  └─▶ /dev #E ─▶ Phase 5 cuts slices ─▶ children
                      └─▶ dev:board 7.3 closes the epic, then the milestone
```

**Two axes on the board.** Columns come from `git`/`gh` and cannot be stale. The
`planning`/`coding`/`validation` phase comes from `.dev/<branch>.json` and **can** lie — so git wins
every disagreement, and no state file means no phase claim at all.

**This repo is SINGLE-STAGE.** No `staging` or `develop` on the remote, so `main` is both pre-prod
and prod: the Phase 14 merge *is* the production merge, Phase 16 is skipped, and its secrets
pre-flight moves up into Phase 14.

**`docs/` is tracked here** (changed 2026-09-10) so an ADR can be part of the diff that introduces
its decision. Skills still probe `git check-ignore -q docs/` per repo, because the answer differs.

**No container.** The Mac app that read these files was removed on 2026-12-07 (ADR 0064); the
plugin runs wherever the `claude` CLI does.

## ORPHANS & PENDING

**Doors that exist but have never been exercised.** Each says so in its own `## Scar tissue`:

| | |
|---|---|
| `dev:board` Phase 7 | **first writes 2026-09-12**: six children of #59 closed as completed with per-criterion evidence, two held open with the gap named, the epic commented at 6/8. Move, cancel and delete are still unproven, as is the QUEUE column (this repo has no milestone) |
| `dev:roadmap` | never written a milestone |
| `dev:code-review` | **run twice 2026-09-12**: over #69 after the fact (15 findings, 1 narrowed, 1 sub-point refuted) and over the branch that fixed them; **and 2026-09-30** over another repo's merged `baseline...main` (10 engine findings: 2 confirmed, 6 plausible, 2 refuted). The `--quick` path is still designed, not observed; the security pass has only ever run **by hand**, because `security-review` reads pending changes and every diff so far was already merged. Phase 4c (records and claims) and the ownership lens are new since, and unobserved |

**Repo state that blocks parts of the design:**

- **No `roadmap-declined` label**, so the declined-theme round trip is untested. `epic`,
  `impact:high|medium|low`, `complexity:high|medium|low` and `plan-not-final` exist since
  2026-09-12, created for epic #59 (ADR 0020).
- **No `project` token scope**, so `dev project`'s live path — listing, field discovery and item edits — has never run. Its planning core is fixture-tested.
- **QUEUE fills since a milestone exists** — the board of 2026-09-20 put 3 of 11 open issues in it,
  resolved as the oldest open milestone because none has a due date.
- **`dev board` reaches `pr_created`/`human_review` since 2026-09-20.** `cmd_board` reads open pull
  requests once and attaches one per issue, by head branch or by a closing line in the body. A draft
  is In progress. Still unobserved on a live tracker: this
  repo's one open PR closes no issue, so both columns are covered by fixtures only.

**Open in the doors and `dev`:**

- **An epic with sub-issues is not recognised as decomposed.** `scripts/dev.py`'s `is_startable`
  looks for `- [ ] #N` checklist lines in the parent's body, while `shared/pipeline.md` Phase 5
  forbids checkbox slices and requires the `sub_issues` API. So a parent filed the way the pipeline
  demands — #59 is the first — is offered as startable in `dev board`.
- **`docs/arch/` predates the 2026-12-07 trim.** Its diagrams still draw the Mac app and the removed
  doors; they need a redraw, not a re-pin.

**Deferred deliberately:**

- **`LICENSE` and publishing** — repo is `PRIVATE` with `licenseInfo: null`. Public distribution
  needs both; without a licence nobody may use it even once public.
- **The CLI never edits a *target* repo's `.gitignore`.** It does not need to: the first write into
  `.dev/` also writes `.dev/.gitignore` (`*`), inside the family's own folder, so `.dev/` — phase
  state — ignores itself. State written by hand, without the CLI, lacks it; `dev doctor` still
  reports that case.
- **Changelog generation** — deferred, not rejected.

**Known environment gaps:**

- **Antigravity CLI is not installed**, though `install.sh` links skills into its directory. The
  binary on `PATH` is a shim that reports the real CLI missing, so `dev run --agent antigravity` is
  refused rather than guessed. Gemini has no confirmed non-interactive invocation either.
- **Two of the three evidenced diagrams have an orphaned pin.** `docs/arch/dev-family.architecture.json`
  (pinned `90bcc4fa…`) and `docs/arch/dev-journey.architecture.json` (pinned `f1bc5fcb…`) each cite
  a commit that is not an ancestor of `main` or this branch — an earlier squash merge likely dropped
  it from history while the commit object itself is still present locally (`git cat-file -t`
  succeeds), which is why `archify validate` still reads `ok` today. Neither pin resolves for a
  fresh clone, or after this machine's next `git gc`. Not caused by PR #50: none of the 115 files
  it changed intersect either diagram's cited paths. Needs a re-pin at a reachable commit;
  `docs/arch/` is out of this task's touch-list. **`dev-family` needs a redraw, not only a re-pin:**
  it still draws a `dev:ui` component citing `skills/ui/SKILL.md`, and its CLI note lists `ui` —
  both retired 2026-09-11 (ADR 0014). The family has 15 doors since 2026-12-07; the
  diagram still draws 22. **Both IRs also cite files that moved on
  2026-09-11** ([ADR 0015](docs/adr/0015-files-live-with-the-flow-that-reads-them.md)): `dev-family`
  cites the iOS, Android and web overlays and the secrets pre-flight at their old `shared/` paths, now
  under `platforms/mobile/`, `platforms/web/` and `skills/prod/`; `dev-journey` cites the secrets
  pre-flight. Each IR must name the new paths before it can be re-pinned at a commit after the move.
