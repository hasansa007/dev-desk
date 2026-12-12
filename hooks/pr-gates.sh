#!/usr/bin/env bash
# Phases 12 / 14 / 16 — PR body sections, every merge, remote deletions, pushes onto protected refs.
# PreToolUse: Bash
set -uo pipefail

HOOKDIR="$HOME/.claude/hooks"
# A fresh machine has no ~/.claude/hooks: without this, every log line printed "No such file" into
# the reason the model reads (2026-12-12). Logging must never be what a hook says.
mkdir -p "$HOOKDIR" 2>/dev/null
log(){ printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" pr-gates "$1" "${2:-}" 2>/dev/null >>"$HOOKDIR/fired.log"; }
deny(){ log deny "$1"; printf '%s\n' "$2" >&2; exit 2; }
# An ask is HELD, not emitted: one command can hold a merge AND a push onto main, and the deny must
# win. Everything that denies exits at once; the first ask held is emitted at the end.
ASK_REASON=""
ask(){ log ask "$1"; [ -n "$ASK_REASON" ] || ASK_REASON=$2; }
emit_ask(){ [ -n "$ASK_REASON" ] && jq -nc --arg r "$ASK_REASON" \
  '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"ask",permissionDecisionReason:$r}}'; exit 0; }
PROTECTED='main|master|staging|pre-prod'

IN=$(cat)
CMD=$(jq -r '.tool_input.command // ""' <<<"$IN")
CWD=$(jq -r '.cwd // ""' <<<"$IN")
ROOT=$(git -C "$CWD" rev-parse --show-toplevel 2>/dev/null) || ROOT=$CWD
[ -f "$ROOT/.claude/hooks-off" ] && { log bypass "$ROOT"; exit 0; }
# The dev-desk repo is not gated by the pipeline it defines (its CLAUDE.md, 2026-09-13): it commits
# and pushes straight to main. Matched the way branch-guard matches it — by path when this copy sits
# in the repo, and by plugin identity when it sits in a plugin cache, which is where a plugin install
# puts it (2026-09-20: the first push after one was installed was denied).
SELF=$(cd "$(dirname "$(readlink -f "$0" 2>/dev/null || echo "$0")")/.." && pwd -P)
# The exemption covers the PIPELINE's gates only. Merges and remote deletions stay the developer's
# call in every repo, this one included (2026-12-12: "merges, product decisions and deletions stay mine").
IS_SELF=no
[ "$(cd "$ROOT" && pwd -P)" = "$SELF" ] && IS_SELF=yes
SELF_PLUGIN=$(jq -r '.name // empty' "$SELF/.claude-plugin/plugin.json" 2>/dev/null)
ROOT_PLUGIN=$(jq -r '.name // empty' "$ROOT/.claude-plugin/plugin.json" 2>/dev/null)
[ -n "$SELF_PLUGIN" ] && [ "$SELF_PLUGIN" = "$ROOT_PLUGIN" ] && IS_SELF=yes
[ "$IS_SELF" = yes ] && log self "$ROOT"

# ── Every merge — the developer's call, not only the one into prod ────────────
# `gh pr merge` and its API form: `gh api -X PUT …/pulls/N/merge` merged with no hook firing at all
# (2026-12-12), and a merge into staging passed silently. The prod merge keeps its release questions.
MERGE=""; MERGE_N=""
if grep -qE '(^|[;&|])[[:space:]]*gh[[:space:]]+pr[[:space:]]+merge\b' <<<"$CMD"; then
  MERGE=pr; MERGE_N=$(grep -oE 'gh[[:space:]]+pr[[:space:]]+merge[[:space:]]+[0-9]+' <<<"$CMD" | grep -oE '[0-9]+$')
elif grep -qE 'gh[[:space:]]+api\b' <<<"$CMD" && grep -qE '(-X[[:space:]]*|--method[[:space:]=]+)PUT\b' <<<"$CMD" \
     && grep -qE 'pulls/[0-9]+/(merge|ccr/auto_merge)\b' <<<"$CMD"; then
  MERGE=api; MERGE_N=$(grep -oE 'pulls/[0-9]+/' <<<"$CMD" | head -1 | grep -oE '[0-9]+')
fi
if [ -n "$MERGE" ]; then
  BASE=$(cd "$ROOT" 2>/dev/null && gh pr view $MERGE_N --json baseRefName -q .baseRefName 2>/dev/null)
  # Prod is not always called main. Treat the repo's DEFAULT branch as prod too.
  DEF=$(cd "$ROOT" 2>/dev/null && gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null)
  IS_PROD=no
  case "$BASE" in main|master) IS_PROD=yes ;; esac
  [ -n "$BASE" ] && [ "$BASE" = "$DEF" ] && IS_PROD=yes
  DEL=""
  grep -qE '(^|[[:space:]])(-d|--delete-branch)([[:space:]=]|$)' <<<"$CMD" \
    && DEL=" It also DELETES the PR's branch (--delete-branch)."

  if [ -z "$BASE" ]; then
    ask merge-unknown "Phase 16 - could not read this PR's base branch. Confirm it is not the prod promotion, and that you want it merged.$DEL"
  elif [ "$IS_PROD" = yes ]; then
    ask merge-prod "Phase 16 - this merges into '$BASE', which AUTO-DEPLOYS PROD. Secrets pre-flight run (skills/prod/prod-secrets.md)? Migrations already applied? Pre prod verified? This approves the RELEASE, not the work.$DEL"
  else
    ask merge "Phase 14 - merge into '$BASE'. Merging is the developer's call: review clean, and you want it in?$DEL"
  fi
fi

# ── Remote deletions — the developer's call ───────────────────────────────────
# A branch or tag deleted on the remote has no undo in the session that deleted it.
PUSH=$(grep -oE '(^|[;&|])[[:space:]]*git([[:space:]]+-C[[:space:]]+[^[:space:];&|]+)?[[:space:]]+push([[:space:]][^;&|]*)?' <<<"$CMD" | head -1)
PARGS=$(sed -E 's/^.*[[:space:]]push//' <<<"$PUSH")
if [ -n "$PUSH" ] && grep -qE '(^|[[:space:]])(-d|--delete|--prune|--mirror)([[:space:]=]|$)|(^|[[:space:]])\+?:[^[:space:]]+' <<<"$PARGS"; then
  ask push-delete "This push DELETES on the remote:$PUSH
Deletions are the developer's call - confirm the branch or tag can go."
fi
if grep -qE 'gh[[:space:]]+api\b' <<<"$CMD" && grep -qE '(-X[[:space:]]*|--method[[:space:]=]+)DELETE\b' <<<"$CMD" \
   && grep -qE 'git/refs/' <<<"$CMD"; then
  ask api-delete "This API call DELETES a ref on the remote. Deletions are the developer's call - confirm."
fi

[ "$IS_SELF" = yes ] && emit_ask

# ── Phases 12 + 14 — the PR body must carry ## PIPELINE and ## DOCS ───────────
if grep -qE '(^|[;&|])[[:space:]]*gh[[:space:]]+pr[[:space:]]+create\b' <<<"$CMD"; then
  # A promotion PR (pre prod -> prod) carries already-reviewed commits rather than one branch's
  # work, so the sections belong on the feature PRs it is made of, not on it. Mirrors
  # pr-gates.yml's `if: github.head_ref != 'staging'`, which this hook otherwise supersedes.
  HEAD_BR=$(grep -oE -- '--head[= ][^[:space:]]+' <<<"$CMD" | sed -E 's/^--head[= ]//' | tr -d "\"'")
  [ -n "$HEAD_BR" ] || HEAD_BR=$(git -C "$ROOT" branch --show-current 2>/dev/null)
  case "$HEAD_BR" in
    staging|pre-prod) log pass promotion-pr; HEAD_BR=skip ;;
    *) HEAD_BR=check ;;
  esac
fi
if [ "${HEAD_BR:-}" = "check" ]; then
  BF=$(grep -oE -- '--body-file[= ][^[:space:]]+' <<<"$CMD" | head -1 \
       | sed -E 's/^--body-file[= ]//' | tr -d "\"'")
  if [ -n "$BF" ]; then BODY=$(cat "${BF/#\~/$HOME}" 2>/dev/null) || BODY=""
  else BODY=$CMD; fi

  miss=()
  grep -qE '^## PIPELINE([[:space:]]|$)' <<<"$BODY" || miss+=("## PIPELINE")
  grep -qE '^## DOCS([[:space:]]|$)'     <<<"$BODY" || miss+=("## DOCS")
  if [ ${#miss[@]} -ne 0 ]; then
    deny create "PR body is missing: ${miss[*]}

## PIPELINE          (Phase 14)
Tier:    Light | Standard | Deep
Ran:     <phase numbers>
Skipped: <phase (reason)>   - a reason per phase, never a bare list
Gates:   <what each gate CAUGHT; \"clean\" is a result>

## DOCS              (Phase 12)
<ADRs/docs updated in THIS branch>   - or -
none needed - checked: no price/limit change, no decision-with-alternative,
no env/migration, no new module/flow, no deferred work, no doc made stale

override: touch \"$ROOT/.claude/hooks-off\"   (logged)"
  fi
  # Phase state, WHEN PRESENT, must agree with git. A PR carrying a false phase record is worse
  # than one carrying none, and this is the last moment being wrong costs anything.
  # Fires only on STALE: no .dev/ and no dev.py are the prose-fallback path, which must stay
  # silent or the CLI has stopped being optional. MISSING is not stale — it is unused.
  # The install root, never a skills-dir path: a PLUGIN install never creates `~/.claude/skills/dev`,
  # and this check is designed to stay silent when dev.py is absent — so the wrong path does not fail,
  # it just stops checking. `.dev-root` is what context-load keeps pointed at whichever copy is live.
  DEVPY="$HOME/.claude/.dev-root/scripts/dev.py"
  if [ -f "$DEVPY" ] && [ -d "$ROOT/.dev" ]; then
    SV=$(cd "$ROOT" && python3 "$DEVPY" state verify 2>&1)
    case "$SV" in
      STALE*) ask state-stale "Phase 14 - .dev/ phase state disagrees with git:

$SV

Git is authoritative; the state file is advisory. Re-checkpoint (dev state checkpoint --phase N)
or delete the stale file before opening a PR that reports a phase it cannot support." ;;
      *) log pass "state:${SV%% *}" ;;
    esac
  fi
  log pass create
fi

# ── Phases 12-14 — do not reach a protected ref by push ───────────────────────
if [ -n "$PUSH" ]; then
  # Where the push runs: `git -C <dir> push` targets <dir>, not the session's folder.
  PDIR=$(grep -oE -- '-C[[:space:]]+[^[:space:];&|]+' <<<"$PUSH" | head -1 | awk '{print $2}')
  PROOT=$ROOT; [ -n "$PDIR" ] && PROOT=$(git -C "${PDIR/#\~/$HOME}" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")
  POS=(); for a in $PARGS; do case "$a" in -*) ;; *) POS+=("$a") ;; esac; done
  # A bare `git push`, `git push origin` or `git push origin HEAD` pushes the CURRENT branch; reading
  # only the words let a push from main through whenever main was not spelled out (2026-12-12).
  IMPLICIT=no
  [ ${#POS[@]} -le 1 ] && IMPLICIT=yes
  [ ${#POS[@]} -eq 2 ] && [ "${POS[1]}" = HEAD ] && IMPLICIT=yes
  CUR=""; [ "$IMPLICIT" = yes ] && CUR=$(git -C "$PROOT" branch --show-current 2>/dev/null)

  if grep -qE 'origin/(main|master):(staging|pre-prod)' <<<"$PUSH"; then
    ask push-catchup "Documented catch-up (pipeline.md, Phase 16 - 'When the promotion merge auto-deploys') - fast-forwards pre prod to prod. Confirm."
  elif grep -qE "[[:space:]](origin[[:space:]]+)?\+?($PROTECTED)([[:space:]]|\$)|:($PROTECTED)([[:space:]]|\$)" <<<"$PUSH" \
       || { [ -n "$CUR" ] && grep -qxE "$PROTECTED" <<<"$CUR"; }; then
    deny push "git push straight onto a protected ref (${CUR:-named in the command}) bypasses Phases 12-14.
Open a PR instead - the docs and review gates live there.

override: touch \"$PROOT/.claude/hooks-off\"   (logged)"
  else
    log pass push
  fi
fi
emit_ask
