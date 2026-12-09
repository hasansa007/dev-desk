# The flow — where the developer is

Every door ends by printing this strip, with the step it just finished marked, **before** the
*Never end silently* ask (`shared/entry.md`). The developer and the agent then both see the same
thing: what was done, where they are now, and what comes next. Without it, each door's output stands
alone and the order between the doors exists only in someone's memory.

## The strip

```
findings › roadmap › board › #N plan › build › verify › docs › review › pre-prod › prod
```

| Step | Door | Phases |
|---|---|---|
| findings | `dev:findings` — find what is wrong, plan each fix | upstream of 0 |
| roadmap | `dev:roadmap` — group it into milestones | upstream of 0 |
| board | `dev:board` — pick the next issue | upstream of 0 |
| #N plan | `/dev #N` — investigate, discuss, plan | 0–8 |
| build | `/dev #N` — implement, pre-PR checks | 9–10 |
| verify | `dev:verify` | 11 |
| docs | `dev:docs` | 12 |
| review | `dev:code-review` | 13 (and 15 on an open PR) |
| pre-prod | `dev:pre-prod` | 14 |
| prod | `dev:prod` | 16 |

## How to print it

Two lines, before the ask:

```
◆ findings ✓ › roadmap › board › #N plan › build › verify › docs › review › pre-prod › prod
  here: findings done — 7 confirmed, 5 planned, 0 filed · next: board, or roadmap to make a queue
```

- **`✓` marks the steps done in this line of work, `●` the step you are on.** Done means evidence: a report
  on disk, an issue filed, a `dev state` checkpoint on the branch (`dev state read`), a merged PR.
  Never mark a step from memory, and never mark one that was skipped. Write `skipped` after it instead
  (`roadmap skipped`), so the developer can see that a step was skipped.
- **Name the issue once it exists:** `#42 plan ✓ › build ●`. Before then the step reads `#N`.
- **The `here:` line says what this step produced, in numbers, and the next step and why.** It is
  the same next step as the ask that follows it, given in one line.
- **A door off the line** (`dev:launch`, `dev:launch-kill`, `dev:shots`, `dev:atlas`,
  `dev:comment-budget`, `dev:create`, `dev:rollback`) prints the strip only when a branch has a
  `dev state` file, marking where that work stands, with `here: <door> (off the line)`. Otherwise
  it prints nothing: a screenshot taken with no work in flight has no position on the flow.
- **Under `decide`/`skip` at every stop, or in the background,** the strip is still printed. It is
  the run's last output before the report path.
