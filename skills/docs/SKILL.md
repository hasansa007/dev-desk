---
name: docs
description: >
  Check that docs, ADRs and PROJECT_MAP are current for a branch's diff BEFORE it merges — prices
  and limits, decisions with their rejected alternatives, env vars, migrations, new modules, and
  work deliberately deferred. Produces the PR body's `## DOCS` section.
  Trigger when the user says "are the docs updated", "check the ADRs", "docs gate", "did we write
  this decision down", "is PROJECT_MAP current", or before merging anything that changed a number
  or a decision.
allowed-tools: ["Bash(gh issue view:*)", "Bash(gh issue list:*)", "Bash(gh pr view:*)", "Bash(gh pr list:*)", "Bash(gh pr diff:*)", "Bash(gh pr checks:*)", "Bash(gh repo view:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)", "Bash(python3 ~/.claude/.dev-root/scripts/dev.py:*)"]
---

# Dev — Docs & Decisions Gate

Standalone entry into **Phase 12 — Docs & Decisions Gate** of the dev pipeline.

## Input

A branch, or any diff.

**Use the two-dot form against the base — `git diff <BASE_BRANCH>` — not `<BASE_BRANCH>...HEAD`.**
Three dots only sees committed work, so running this gate before committing reports a clean diff
while the files sit modified on disk. Verified 2026-08-31; the same trap is spelled out under the
cited-file check below.

## Run

1. Read `~/.claude/.dev-root/shared/entry.md` and apply it.
2. Read `~/.claude/.dev-root/shared/pipeline/13-phase-12-docs.md` → execute **Phase 12** against the diff.
3. Output the `## DOCS` section verbatim, ready to paste into the PR body.

## Why this exists as its own entry point

This gate has **failed in execution before.** A funnel branch merged with green suites and a full
verification table but no ADR and a stale `PROJECT_MAP` claim — caught only because the developer
thought to ask. Making it invocable means the question "are the docs actually current?" can be
asked directly, at any time, instead of depending on remembering it mid-run.

The rationalization it counters: *"suites green + evidence table done = ready."* It is not. The
ADR is part of the diff.

## The check

| If the diff contains… | Then update… |
|---|---|
| a changed price, limit, cap or plan | the monetization/pricing doc — every number AND why it is that number |
| a decision that reverses or amends an earlier one, or is costly to undo (data model, public API, dependency, migration) | a new ADR in `docs/adr/`, and its line in `docs/DECISIONS.md` |
| any other decision with a rejected alternative | one line in `docs/DECISIONS.md` — the decision, then `rejected: <option> — <why>`. No ADR file |
| a new/changed env var, migration or runbook step | the release/ops doc |
| a new module, flow or entry point | `PROJECT_MAP.md` (`TECH_STACK` / `SYSTEM_FLOW`) |
| work deliberately deferred | `ORPHANS & PENDING` — not a memory of it |
| a moved/renamed/deleted file that any `docs/atlas/*.md` cites | the diagram — update its Evidence, or delete it |

## Front matter sits on line 1

Obsidian and GitHub read front matter only when `---` is the file's first line; a link or title above
the block turns `type:` / `reviewed:` into plain text and the doc falls out of every view that reads
them (observed prototyping #95: a `↩ [Map]` link above the block, in a project repo). Flag every
Markdown file the diff touches — untracked new ones included — that carries those keys but does not
open with `---`:

```bash
: "${PRE_PROD:?set to the pre-prod branch entry.md resolved}"
{ git diff --name-only "$(git merge-base "origin/$PRE_PROD" HEAD)" -- '*.md'; git ls-files --others --exclude-standard -- '*.md'; } |
while read -r f; do [ -f "$f" ] && [ "$(head -1 "$f")" != "---" ] && grep -qE '^(type|reviewed):' "$f" && echo "FRONT MATTER NOT ON LINE 1: $f"; done
```

A hit fails the gate: move the block to the top.

**The vault view.** When the repo has `docs/` or `specs/` but no `*.base` at its root, offer once to
copy `~/.claude/.dev-root/skills/docs/docs.base` there — opening the repo root in Obsidian then shows
a **Needs review** table of the living docs, oldest `reviewed:` first. Folder types are in
`docs/guide/SYSTEM-MODEL.md` → *Where the doors write*. Copy it only on a yes.

**Keep the vault current** — only in a repo with a `*.base` at its root:

- **Refresh the Base.** The family's Base opens with `# dev:docs docs.base rev N`; a copy whose first line
  is `# Folder → type mapping …` is rev 1. When the repo's copy has an older rev, show `diff` against
  the family's and offer once to replace it. A Base without either line is the repo's own — leave it.
- **Stamp what you confirmed.** For each living doc (a type not listed frozen in *Where the doors write*)
  that the diff touches and this gate finds current, set `reviewed:` to today, adding a `type:` /
  `reviewed:` block on line 1 if it has none. A doc the gate did not actually check keeps its old date —
  the date says someone looked, not that the file changed.
- **Frozen docs are not "old".** A spec, findings, ideation, ADR, report, design, history or artifact doc is never
  proposed for deletion as outdated or unused, however stale it looks: it is the record, and the Base
  already keeps it out of *Needs review*. Observed 2026-09-26 — a "delete old content" cleanup in a
  project repo queued `specs/archive/` and `docs/findings/` for `git rm`.

## Where ADRs live — this skill owns it

`skills/findings/SKILL.md` delegates here explicitly: *"`dev:docs` owns ADRs — their numbering and
location are its rules, not this skill's."* So they are stated here, once.

`docs/adr/NNNN-kebab-title.md`, four digits, monotonic. **`docs/DECISIONS.md` is the one index**: one
line per decision in force, linking its ADR when it has one, edited in the same commit. A superseded
decision's line is replaced, and its number listed under a `Superseded` heading. Create the file with
the first decision when the repo has none. There is no second index to keep in step.

**Allocate the number by reading the directory, never from memory:**

```bash
ls docs/adr/[0-9]*.md | tail -1        # the highest that exists; the next one is +1
```

Guessing it is the same defect class as the three wrong line counts that forced the CI budget check
(`docs/guide/CONTRIBUTING.md`, 2026-08-23/24) — a number asserted rather than measured.

The shape:

```markdown
# NNNN — <the decision, as a statement, not a topic>

Status:   Accepted · YYYY-MM-DD | Superseded by NNNN
Reverses: <the rule or ADR it overturns>   | Costly to undo: <why>

## Decision   3–5 bullets, present tense
## Rejected   each losing option, and WHY it lost — one line each
## Evidence   the output, measurement or quote that settled it
```

**About 20 lines.** No Context or Consequences essay — the commit and the PR carry the story, and a
reader opens an ADR for the decision and what lost. If it will not fit, it is two decisions.

- **An ADR with an empty `## Rejected` is a note, not an ADR.** If nothing lost there was no
  decision; put it in the skill file instead.
- **No ADR for a decision nothing earlier contradicts and a revert can undo.** Its `DECISIONS.md`
  line, with its `rejected:` clause, is the whole record — a file per wording change is the cost that
  made ADRs a chore nobody reads.
- **Never edit a landed ADR's `## Decision`.** Supersede it with a new one and update the old
  `Status:`. The wrong turn is the value — editing it away leaves the next reader to re-propose the
  option that already lost.
- **`## Evidence` is not optional.** *A result is not a claim* applies here as everywhere: an ADR
  asserting a tradeoff it never measured is the thing this gate refuses elsewhere.
- **Squash merges delete commit-message rationale.** Two of this repo's own decisions survived only
  in PR bodies, which are not in the clone. That is what the directory is for.
- **Check that the repo tracks `docs/` before relying on the ADR as a shared record.**
  `git check-ignore -q docs/` — if it is ignored, the ADR exists on one machine only: not in a clone,
  not visible to a reviewer, gone with the checkout. That is a legitimate choice, but it changes what
  the ADR is for. When it holds, put the losing options in the **PR body** as well, since that
  becomes the only shared copy.


## The check that actually fails things

The table above asks whether the right document was **touched**. That is the easy half. The gate is
whether **every claim in the section you touched is still true** — a partial edit passes the
touched-test while leaving the doc lying.

For each doc the diff modifies, reread the **whole paragraph around the edit** — not your diff of
it — and ask of each sentence: *is this still true after this branch?* Fix or delete what is not.

Observed 2026-08-03: a branch added its ADR **and** updated its PROJECT_MAP
paragraph — green on every row of the table — while leaving three claims in that same paragraph
describing a rail the dialog no longer has. One mention had been fixed, three had not. **A partial
sweep is indistinguishable from a complete one from the outside**, so the pass criterion is the
reread, not the edit.

**Claims about intent and history get checked against the record, not reread for plausibility.**
"Deliberately", "as inherited", "removed the X trap", "verified" — each is checked against git, the
diff or a probe before this gate passes (`shared/entry.md` → *A written claim carries its evidence*).
Observed 2026-09-22: an ADR said a build setting was "deliberately changed" while the baseline
commit it described was labelled "as inherited"; the setting was an experiment left unreverted. Both
sentences survived a reread because each was plausible alone. Only `git show <baseline>` against
the received source could have caught it.

## Committed diagrams — the one doc check that is mechanical

`dev:atlas` lands diagrams in `docs/atlas/<name>.md`: a Mermaid block plus an Evidence table that
cites a file, folder or line range for every node. So unlike prose, a stale diagram can be
**detected by running something**:

```bash
python3 ~/.claude/.dev-root/scripts/dev.py atlas check     # every docs/atlas/*.md
```

Run it over every diagram in the repo, not only the ones this branch touched: any diff can move a
file some other diagram cites. It checks the tree as it is now, uncommitted work included. `STALE`
names each node whose file is gone or whose range runs past the end. **That fails the gate.** Fix it
by re-reading the system and re-running `dev:atlas`, or by deleting the diagram.

### What the check cannot see — re-read touched files

A citation that still resolves can still be wrong. Insert 30 lines near the top of a cited file and
every range below slides down: the file exists, the lines exist, the check passes, and the rows now
quote different code. So list the cited files this branch changed, against the base `entry.md`
resolved, and treat any overlap as **re-read required**:

```bash
: "${PRE_PROD:?set to the pre-prod branch entry.md resolved}"
BASE=$(git merge-base "origin/$PRE_PROD" HEAD) || { echo "cannot resolve base — gate not run"; exit 1; }
git diff --name-only "$BASE" | while read -r f; do       # bare $BASE: uncommitted work counts
  grep -l "\`$f" docs/atlas/*.md 2>/dev/null | sed "s|$| cites $f: RE-READ|"
done
```

**A hit is not automatically a failure.** It means a person opens those ranges and confirms they
still say what the node claims, then updates the row if they moved.

**What no command catches:** every citation can resolve while the diagram is wrong. A node deleted
from the system, an edge that no longer exists, a lane that was merged all leave the cited files
where they were. When a branch changes the ARCHITECTURE rather than just moving files, open the
diagram and look at it.

## Output

Either the list of ADRs and docs updated in this branch, or the explicit line:

> none needed — checked: no price/limit, no decision-with-alternative, no env/migration,
> no new module, no deferred work, no doc made stale, no `docs/atlas/` diagram invalidated

Either way, state the reread: *"reread §X and §Y in full — N claims corrected"*, or *"reread §X in
full — still accurate"*. An unstated reread did not happen.

If the repo has any `docs/atlas/*.md`, state the diagram result too — *"N/N diagrams pass
`dev atlas check` at `<sha>`"*, or which one went stale and what was done. Say when there are none.

A PR without a `## DOCS` section is not ready to merge.

## Guards

- **Write the alternatives you REJECTED, with their arithmetic.** A log listing only what was
  chosen cannot tell a future reader why the obvious other path is wrong — so they will re-propose
  it, and you will re-argue it from memory.
- **State what is decided but NOT built.** A doc describing behaviour that does not exist is worse
  than silence — mark it pending, with what it needs.
- **A change implementing PART of a decision must record the remainder.** Go back to that ADR and
  write which half is live and which is still intent.
- Docs written after the merge get written from memory, and memory keeps the conclusion while
  losing the reason. **Run this before the merge, never after.**

## Next — ask, never stop flat

**First, print the flow strip** (`~/.claude/.dev-root/shared/flow.md`): mark the steps done, show where the developer is and what is next, then give the ask below.

This gate is read-only and mid-pipeline, so finishing it is not finishing anything. End by naming
the rest and asking (`entry.md` → *Never end silently*):

> "Docs gate clean — ADR written, the PROJECT_MAP section reread. Next is Phase 13 (`dev:code-review`)
> on the same diff, then `dev:pre-prod` (Phase 14) opens the PR and merges to `<pre-prod branch>`.
> Continue?"
