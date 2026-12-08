#!/usr/bin/env python3
"""Deterministic half of the dev family: phase state and environment checks.

Optional by design — every door falls back to its prose algorithm when this is
absent. Stdlib only, so it runs wherever python3 does.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

STATE_DIR = ".dev"
BASE_CANDIDATES = ("staging", "develop", "main", "master")
MAX_PHASE = 16


# ---------------------------------------------------------------- git helpers

def run(args: List[str], cwd: Optional[str] = None) -> Tuple[int, str]:
    """Run a command, returning (exit code, stripped stdout); stderr is discarded."""
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    except (OSError, ValueError):
        return 1, ""
    return p.returncode, p.stdout.strip()


def repo_root(cwd: Optional[str] = None) -> Optional[str]:
    code, out = run(["git", "rev-parse", "--show-toplevel"], cwd)
    return out if code == 0 and out else None


def main_root(cwd: Optional[str] = None) -> Optional[str]:
    """The project folder, even from a linked worktree: the parent of the shared git dir."""
    code, out = run(["git", "rev-parse", "--git-common-dir"], cwd)
    if code != 0 or not out:
        return None
    return os.path.dirname(os.path.abspath(os.path.join(cwd or os.getcwd(), out)))


def current_branch(cwd: Optional[str] = None) -> Optional[str]:
    code, out = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd)
    return out if code == 0 and out else None


def head_sha(cwd: Optional[str] = None) -> Optional[str]:
    code, out = run(["git", "rev-parse", "HEAD"], cwd)
    return out if code == 0 and out else None


def remote_slug(cwd: Optional[str] = None) -> Optional[str]:
    """Parse owner/repo from origin, handling both SSH and HTTPS remote forms."""
    code, url = run(["git", "remote", "get-url", "origin"], cwd)
    if code != 0 or not url:
        return None
    m = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m else None


def resolve_base(cwd: Optional[str] = None) -> Optional[str]:
    """First of staging/develop/main/master that exists on origin; a runbook overrides this."""
    code, out = run(["git", "branch", "-r", "--format=%(refname:short)"], cwd)
    if code != 0:
        return None
    remote = {l.strip().split("/", 1)[1] for l in out.splitlines() if "/" in l}
    for name in BASE_CANDIDATES:
        if name in remote:
            return name
    return current_branch(cwd)


# --------------------------------------------------------------------- state

def slugify(branch: str) -> str:
    """Branch names carry slashes; a filename must not, or it silently nests directories."""
    return re.sub(r"[^A-Za-z0-9._-]", "-", branch)


def state_path(root: str, branch: str) -> str:
    return os.path.join(root, STATE_DIR, slugify(branch) + ".json")


def ensure_dev_dir(root: str) -> str:
    """Create .dev/ with its own `*` ignore — inside our folder, so the repo's .gitignore is never touched."""
    d = os.path.join(root, STATE_DIR)
    os.makedirs(d, exist_ok=True)
    ignore = os.path.join(d, ".gitignore")
    if not os.path.exists(ignore):
        with open(ignore, "w", encoding="utf-8") as fh:
            fh.write("# written by dev — everything here is generated or machine-local\n*\n")
    return d


def load_state(root: str, branch: str) -> Optional[Dict]:
    path = state_path(root, branch)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def save_state(root: str, branch: str, data: Dict) -> str:
    path = state_path(root, branch)
    ensure_dev_dir(root)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return path


BACKLOG_DIR = os.path.join("docs", "backlog")


def link_backlog_branch(main: str, entry: str, branch: Optional[str]) -> Optional[str]:
    """Write `branch:` into a docs/backlog/ entry's header, or say why it cannot be; None means linked.

    The link was a Phase 3 rule in prose, and a resumed run read "the branch exists" as "the link is
    written" — they are different files. So the checkpoint writes it, or fails on a different branch.
    """
    if os.path.basename(entry) != entry or entry in ("", ".", ".."):
        return "--local %r is not a backlog entry id" % entry
    path = os.path.join(main, BACKLOG_DIR, entry + ".md")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            lines = fh.read().split("\n")
    except OSError:
        return "no backlog entry %s" % os.path.relpath(path, main)
    if branch is None:
        return None  # detached: nothing is cut yet, so there is nothing to link
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if not lines or lines[0].strip() != "---" or end is None:
        return "%s has no header to record branch: in" % os.path.relpath(path, main)
    at = next((i for i in range(1, end) if lines[i].strip().startswith("branch:")), None)
    if at is not None:
        named = lines[at].split(":", 1)[1].strip().strip("`")
        if named == branch:
            return None
        if named:
            return "%s names branch %r, but this checkpoint is on %r" % (
                os.path.relpath(path, main), named, branch)
        lines[at] = "branch: " + branch
    else:
        issue = next((i for i in range(1, end) if lines[i].strip().startswith("issue:")), None)
        lines.insert(issue + 1 if issue is not None else end, "branch: " + branch)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return None


def phase_group(phase: int) -> str:
    """Coarse axis shown on a board card: phases 1-8 plan, 9-10 code, 11-13 validate."""
    if phase <= 8:
        return "planning"
    if phase <= 10:
        return "coding"
    if phase <= 13:
        return "validation"
    return "review"


def now() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ commands

def cmd_checkpoint(args) -> int:
    root = repo_root()
    branch = current_branch()
    if not root or not branch:
        print("not a git repository", file=sys.stderr)
        return 2
    if not 0 <= args.phase <= MAX_PHASE:
        print("phase must be 0-%d" % MAX_PHASE, file=sys.stderr)
        return 2
    detached = branch == "HEAD"
    # Keyed by the issue when there is one: a feature's branch is cut only after Phase 5, and a task run starts on
    # a detached worktree, so a branch key had nowhere to put phases 1-8 — and Dev Desk reads a card by its issue.
    if args.issue is not None and args.local:
        print("pass --issue or --local, not both", file=sys.stderr)
        return 2
    if args.issue is None and not args.local and detached:
        print("detached HEAD: pass --issue N (or --local ID) so the state has a key", file=sys.stderr)
        return 2
    if args.issue is not None:
        key = "issue-%d" % args.issue
    elif args.local:
        key = "local-" + slugify(args.local)
    else:
        key = branch

    if args.local:
        # A backlog entry lives in the project folder, not the task's worktree — so does its progress, and the
        # entry's branch: line is checked here rather than trusted to Phase 3's prose.
        main = main_root() or root
        problem = link_backlog_branch(main, args.local, None if detached else branch)
        if problem:
            print(problem, file=sys.stderr)
            return 1
        found = load_state(main, key) or load_state(root, key)  # progress an older run left in the worktree
        root = main
    else:
        found = load_state(root, key)

    data = found or {
        "repo": remote_slug(),
        "branch": None if detached else branch,
        "base": resolve_base(),
        "tier": None,
        "phase": None,
        "phases_completed": [],
        "attempts": [],
    }
    if args.issue is not None or args.local:
        if args.issue is not None:
            data["issue"] = args.issue
        else:
            data["local"] = args.local
        if not detached:
            data["branch"] = branch
    data["phase"] = args.phase
    data["phase_group"] = phase_group(args.phase)
    data["head_sha"] = head_sha()
    data["updated_at"] = now()
    if args.tier:
        data["tier"] = args.tier
    if args.phase not in data["phases_completed"]:
        data["phases_completed"] = sorted(set(data["phases_completed"]) | {args.phase})
    if args.attempt:
        data["attempts"].append({
            "phase": args.phase,
            "approach": args.attempt,
            "outcome": args.outcome or "unknown",
            "at": data["updated_at"],
        })

    path = save_state(root, key, data)
    print("%s  phase %d (%s)" % (os.path.relpath(path, root), args.phase, data["phase_group"]))
    return 0


def cmd_read(args) -> int:
    root = repo_root()
    branch = args.branch or current_branch()
    if not root or not branch:
        print("not a git repository", file=sys.stderr)
        return 2
    data = load_state(root, branch)
    if data is None:
        print("no state for %s" % branch, file=sys.stderr)
        return 1
    print(json.dumps(data, indent=2, sort_keys=True))
    return 0


def cmd_verify(args) -> int:
    """Advisory state is only useful if it can be caught lying; git is the authority."""
    root = repo_root()
    branch = current_branch()
    if not root or not branch:
        print("not a git repository", file=sys.stderr)
        return 2
    data = load_state(root, branch)
    if data is None:
        print("MISSING  no state file for %s" % branch)
        return 1

    problems = []
    if data.get("branch") != branch:
        problems.append("branch: state says %r, git says %r" % (data.get("branch"), branch))
    live = head_sha()
    if data.get("head_sha") != live:
        problems.append("head_sha: state says %s, git says %s"
                        % (str(data.get("head_sha"))[:12], str(live)[:12]))
    if problems:
        for p in problems:
            print("STALE    " + p)
        return 1
    print("OK       %s at phase %s (%s)" % (branch, data.get("phase"), data.get("phase_group")))
    return 0


# ---------------------------------------------------------------------- board

# P0 was missing, so a P0 ranked with the unlabelled — after every P3 (found 2026-09-19, ADR 0046).
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
UNPRIORITISED = 4
NO_SLICE = 9999

# A parent-child claim is a CHECKLIST line and nothing else. A bare `#N` grep also matches prose
# ("see the Roadmap issue #R"), which reported one epic as 1/5 when the truth was 0/4 — and a
# progress bar that is wrong is worse than none, because it is the number you plan from.
TASK_LINE = re.compile(r"^[ \t]*[-*][ \t]*\[([ xX])\][ \t]*#(\d+)", re.MULTILINE)
SLICE_RE = re.compile(r"\bslice[ \t]+(\d+)\b", re.IGNORECASE)
# A pull request speaks for an issue the same two ways Dev Desk reads it (BoardBuilder.branch and
# closedIssues): its head branch is named for the issue, or its body closes the issue in words.
CLOSING_RE = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)\b", re.IGNORECASE)


def branch_matches(name: str, number: int) -> bool:
    """`gh-12-thing`, `12-thing`, `12`, or `anything/12-thing` — never `gh-120-thing`."""
    return bool(re.match(r"^(gh-)?%d(-|$)" % number, name)) or ("/%d-" % number) in name


def closed_issues(body: str) -> List[int]:
    """The issues a pull request's body says it closes. Prose about #N is not a claim on N."""
    return [int(n) for n in CLOSING_RE.findall(body or "")]


def pull_request_for(number: int, pull_requests: List[Dict]) -> Optional[Dict]:
    """The open pull request that speaks for this issue. The head branch wins over the body, because a
    branch named for the issue is the work itself; a closing line is a claim about it. A fork's branch
    name is not ours to read, so cross-repository pull requests are matched by their body alone."""
    for pr in pull_requests:
        if not pr.get("isCrossRepository") and branch_matches(pr.get("headRefName", ""), number):
            return pr
    for pr in pull_requests:
        if number in closed_issues(pr.get("body", "")):
            return pr
    return None


def parse_epic_children(body: str) -> List[Tuple[int, bool]]:
    """Children are the task-list lines; every other #N in the body is prose."""
    if not body:
        return []
    return [(int(n), c.lower() == "x") for c, n in TASK_LINE.findall(body)]


def epic_progress(children: List[Tuple[int, bool]]) -> Tuple[int, int]:
    """Progress counts closed over ALL children — 3/4 reads nothing like '1 open'."""
    return sum(1 for _, done in children if done), len(children)


def label_names(issue: Dict) -> List[str]:
    return [l.get("name", "") if isinstance(l, dict) else str(l) for l in issue.get("labels", [])]


def priority_rank(issue: Dict) -> int:
    """Unlabelled sorts AFTER P3: unprioritised is not urgent, and promoting it silently would
    make the label meaningless."""
    for name in label_names(issue):
        if name in PRIORITY_ORDER:
            return PRIORITY_ORDER[name]
    return UNPRIORITISED


def slice_rank(issue: Dict) -> int:
    """Slice numbering is a dependency statement, so N+1 never precedes N."""
    m = SLICE_RE.search(issue.get("title", "") or "")
    return int(m.group(1)) if m else NO_SLICE


def is_startable(issue: Dict, open_children: int) -> bool:
    """An epic parent with open children is already decomposed; offer a child instead."""
    if "epic" in label_names(issue) and open_children > 0:
        return False
    return True


def order_next(issues: List[Dict]) -> List[Dict]:
    """Priority, then slice, then the thing ignored longest."""
    return sorted(issues, key=lambda i: (priority_rank(i), slice_rank(i),
                                         i.get("updatedAt", ""), i.get("number", 0)))


def classify(issue: Dict, facts: Dict, active_milestone: Optional[str] = None) -> str:
    """Column for one open issue. Git-derived wherever git can see it."""
    if "epic-leftover" in label_names(issue):
        return "deferred"
    pr = facts.get("pr")
    if pr and pr.get("state") == "OPEN":
        # A draft is still being written. Dev Desk puts it In progress for the same reason: converting a
        # pull request back to a draft is how you take work OUT of review, and the two boards agree.
        if pr.get("isDraft"):
            return "in_progress"
        if pr.get("reviewDecision") in ("REVIEW_REQUIRED", "CHANGES_REQUESTED", "APPROVED"):
            return "human_review"
        return "pr_created"
    if facts.get("unmerged", 0) > 0:
        return "in_progress"
    milestone = issue.get("milestone") or {}
    name = milestone.get("title") if isinstance(milestone, dict) else milestone
    if active_milestone and name == active_milestone:
        return "queue"
    return "backlog"


def build_board(issues: List[Dict], facts: Dict[int, Dict],
                active_milestone: Optional[str] = None) -> Dict:
    """Pure: issues + per-issue git facts in, columns out. All I/O happens in the caller."""
    columns: Dict[str, List[Dict]] = {
        "queue": [], "in_progress": [], "pr_created": [], "human_review": [],
        "backlog": [], "deferred": [],
    }
    epics = []
    for issue in issues:
        n = issue.get("number")
        f = facts.get(n, {})
        col = classify(issue, f, active_milestone)
        row = {"number": n, "title": issue.get("title", ""),
               "priority": priority_rank(issue), "column": col}
        if f.get("phase_group"):
            row["phase"] = f["phase_group"]
            row["phase_advisory"] = True
        if "epic" in label_names(issue):
            children = parse_epic_children(issue.get("body", ""))
            done, total = epic_progress(children)
            open_children = total - done
            row["epic"] = {"done": done, "total": total,
                           "startable": is_startable(issue, open_children)}
            epics.append(row)
            if not row["epic"]["startable"] and col == "backlog":
                continue  # shown as progress, never offered as work
        columns[col].append(row)

    columns["backlog"] = order_next(columns["backlog"])
    return {"columns": columns, "epics": epics,
            "counts": {k: len(v) for k, v in columns.items()}}


def _gh_json(args: List[str]) -> Optional[object]:
    code, out = run(["gh"] + args)
    if code != 0 or not out:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


def _open_milestones() -> Optional[List[Dict]]:
    return _gh_json(["api", "repos/%s/milestones?state=open" % (remote_slug() or "/"),
                     "--jq", "[.[] | {title, due_on, created_at}]"])


def plan_order(root: str) -> List[str]:
    """Dev Desk's Plan order, `.devdesk/plan.json` (ADR 0046). Missing or unreadable reads as no order — and so
    does Settings › Work set to follow the nearest due date (`.devdesk/work.json`), which ignores the order."""
    try:
        with open(os.path.join(root, ".devdesk", "work.json"), encoding="utf-8") as fh:
            if json.load(fh).get("nextUpFollows") == "dueDate":
                return []
    except (OSError, ValueError, AttributeError):
        pass
    try:
        with open(os.path.join(root, ".devdesk", "plan.json"), encoding="utf-8") as fh:
            titles = json.load(fh).get("titles", [])
        return [t for t in titles if isinstance(t, str)]
    except (OSError, ValueError, AttributeError):
        return []


def resolve_active_milestone(milestones: List[Dict], order: Optional[List[str]] = None) -> Tuple[Optional[str], str]:
    """The top open milestone of Dev Desk's Plan order (ADR 0046); without one, dev:roadmap's rule: the open milestone
    due soonest, else the oldest open. A tie is never broken silently."""
    if not milestones:
        return None, "no open milestone; dev:roadmap sets one"
    open_titles = {m["title"] for m in milestones}
    for title in order or []:
        if title in open_titles:
            return title, "top of Plan (.devdesk/plan.json)"
    dated = sorted((m for m in milestones if m.get("due_on")), key=lambda m: m["due_on"])
    if dated:
        if len(dated) > 1 and dated[0]["due_on"][:10] == dated[1]["due_on"][:10]:
            return None, ("%s and %s are due the same day — pass --milestone"
                          % (dated[0]["title"], dated[1]["title"]))
        return dated[0]["title"], "nearest due date (%s)" % dated[0]["due_on"][:10]
    oldest = min(milestones, key=lambda m: m.get("created_at") or "")
    return oldest["title"], "oldest open milestone; none has a due date"


def cmd_board(args) -> int:
    root = repo_root()
    if not root:
        print("not a git repository", file=sys.stderr)
        return 2
    issues = _gh_json(["issue", "list", "--state", "open", "--limit", str(args.limit),
                       "--json", "number,title,labels,updatedAt,milestone,body"])
    if issues is None:
        # An auth failure and an empty tracker must never render the same.
        print("could not read issues — is gh authenticated for this repo?", file=sys.stderr)
        return 2

    if args.milestone:
        milestone, why = args.milestone, "given with --milestone"
    else:
        found = _open_milestones()
        # A failed milestone read is not "no milestone" — the same rule as the issue read above.
        milestone, why = (resolve_active_milestone(found, plan_order(root)) if found is not None
                          else (None, "could not read milestones — pass --milestone"))

    # The board's PR_CREATED and HUMAN_REVIEW columns were dead for as long as they have existed: nothing
    # ever put a `pr` in an issue's facts, so `classify`'s pull-request branch could not be reached and an
    # issue with an open pull request rendered as In progress — while Dev Desk, reading the same repo,
    # said Review. One `gh pr list` is what the two boards were missing (2026-09-20).
    pull_requests = _gh_json(["pr", "list", "--state", "open", "--limit", "100", "--json",
                              "number,headRefName,isCrossRepository,reviewDecision,isDraft,state,body"])
    # A failed read is not "no pull requests" — the same rule the issue and milestone reads follow.
    pr_unavailable = pull_requests is None
    if pr_unavailable:
        pull_requests = []

    base = origin_ref(resolve_base())
    facts: Dict[int, Dict] = {}
    code, out = run(["git", "branch", "--format=%(refname:short)"])
    branches = out.splitlines() if code == 0 else []
    for issue in issues:
        n = issue["number"]
        match = next((b for b in branches if branch_matches(b, n)), None)
        f: Dict = {}
        pr = pull_request_for(n, pull_requests)
        if pr:
            f["pr"] = pr
        if match and base:
            c, cnt = run(["git", "rev-list", "--count", "%s..%s" % (base, match)])
            # A branch existing proves nothing; only unmerged commits do.
            f["unmerged"] = int(cnt) if c == 0 and cnt.isdigit() else 0
            st = load_state(root, match)
            if st:
                f["phase_group"] = st.get("phase_group")
        facts[n] = f

    board = build_board(issues, facts, milestone)
    board["active_milestone"], board["active_why"] = milestone, why
    if pr_unavailable:
        board["pull_requests"] = "unavailable"
    if args.json:
        print(json.dumps(board, indent=2, sort_keys=True))
        return 0

    slug = remote_slug() or os.path.basename(root)
    # A partial count reported as the total is a number someone would plan from.
    truncated = " (TRUNCATED at --limit; the real total is higher)" if len(issues) >= args.limit else ""
    print("## %s — %d open%s" % (slug, len(issues), truncated))
    print("QUEUE = milestone %s — %s" % (milestone, why) if milestone
          else "QUEUE is empty — %s" % why)
    if pr_unavailable:
        # Said on the board itself: an empty PR OPEN column that means "could not look" reads exactly
        # like one that means "nothing is in review", and they are opposite answers.
        print("could not read pull requests — PR OPEN and HUMAN REVIEW are unknown, not empty")
    for col in ("queue", "in_progress", "pr_created", "human_review", "backlog", "deferred"):
        rows = board["columns"][col]
        if not rows:
            continue
        print("\n%s (%d)" % (col.upper().replace("_", " "), len(rows)))
        for r in rows[: args.top if col == "backlog" else len(rows)]:
            ph = "  [%s]" % r["phase"] if r.get("phase") else ""
            print("  #%-5s %s%s" % (r["number"], r["title"][:64], ph))
    for e in board["epics"]:
        ep = e["epic"]
        mark = "" if ep["startable"] else "  (children open — start a child)"
        print("\nepic #%s %s  %d/%d%s" % (e["number"], e["title"][:48],
                                          ep["done"], ep["total"], mark))
    return 0


# ------------------------------------------------- GitHub Projects v2 adapter

# The board MIRRORS; it never decides. Columns are computed from git and gh, then pushed here.
# Project status is never read back as truth — a stored value that can disagree with git is exactly
# the class of bug the precedence rule exists to prevent.
STATUS_CANDIDATES = {
    "backlog": ["backlog", "todo", "to do", "no status"],
    # deliberately NOT "todo": that is backlog's option, and silently merging two columns
    # into one loses the queue/backlog distinction the milestone design exists for.
    # Unmapped is reported; a silent merge is not.
    "queue": ["queue", "queued", "ready", "next", "up next"],
    "in_progress": ["in progress", "in-progress", "doing", "wip"],
    "pr_created": ["in review", "review", "pr open"],
    "human_review": ["in review", "review", "needs review"],
    "done": ["done", "closed", "shipped"],
    "deferred": ["blocked", "deferred", "on hold", "icebox"],
}


def find_status_field(fields: List[Dict]) -> Optional[Dict]:
    """The single-select field a Project uses for columns; GitHub names it Status by default."""
    for f in fields:
        if f.get("type") == "ProjectV2SingleSelectField" and f.get("name", "").lower() == "status":
            return f
    for f in fields:
        if f.get("type") == "ProjectV2SingleSelectField":
            return f
    return None


def match_option(column: str, options: List[Dict]) -> Optional[Dict]:
    """Map one of our columns onto a Status option by name. Never invents an option."""
    by_name = {o.get("name", "").strip().lower(): o for o in options}
    for candidate in STATUS_CANDIDATES.get(column, []):
        if candidate in by_name:
            return by_name[candidate]
    return None


def plan_project_sync(board: Dict, items: List[Dict], options: List[Dict]) -> Dict:
    """Pure: computed board + current project items in, the edits needed out.

    Returns `edits` (item id → option), `unmapped` (columns with no matching option), and
    `absent` (issues on the board that are not items in the project).
    """
    want: Dict[int, str] = {}
    for column, rows in board.get("columns", {}).items():
        for row in rows:
            want[row["number"]] = column

    by_number = {}
    for it in items:
        content = it.get("content") or {}
        n = content.get("number")
        if n is not None:
            by_number[n] = it

    edits, unmapped, absent = [], set(), []
    for number, column in sorted(want.items()):
        item = by_number.get(number)
        if item is None:
            absent.append(number)
            continue
        option = match_option(column, options)
        if option is None:
            unmapped.add(column)
            continue
        if (item.get("status") or "").strip().lower() != option["name"].strip().lower():
            edits.append({"number": number, "item_id": item.get("id"),
                          "from": item.get("status") or "(none)",
                          "to": option["name"], "option_id": option.get("id")})
    return {"edits": edits, "unmapped": sorted(unmapped), "absent": absent}


def cmd_project(args) -> int:
    root = repo_root()
    if not root:
        print("not a git repository", file=sys.stderr)
        return 2
    slug = remote_slug()
    owner = slug.split("/")[0] if slug else None
    if not owner:
        print("no origin remote — cannot resolve the project owner", file=sys.stderr)
        return 2

    projects = _gh_json(["project", "list", "--owner", owner, "--format", "json"])
    if projects is None:
        # The scope is the usual cause and the message must say so, not read as "no projects".
        print("could not list projects for %s.\n"
              "If this is a scope problem: gh auth refresh -s project\n"
              "The board works without a project — this adapter is optional." % owner,
              file=sys.stderr)
        return 2
    plist = projects.get("projects", projects if isinstance(projects, list) else [])
    if not plist:
        print("%s has no Projects v2 boards. Nothing to mirror to." % owner)
        return 0
    if args.number is None:
        for p in plist:
            print("  #%-4s %-40s %s items" % (p.get("number"), p.get("title", "")[:40],
                                              p.get("items", {}).get("totalCount", "?")))
        print("\npick one with --number N")
        return 0

    fields = _gh_json(["project", "field-list", str(args.number), "--owner", owner,
                       "--format", "json"]) or {}
    status = find_status_field(fields.get("fields", []))
    if status is None:
        print("project #%s has no single-select Status field to mirror into" % args.number,
              file=sys.stderr)
        return 2
    items = _gh_json(["project", "item-list", str(args.number), "--owner", owner,
                      "--format", "json"]) or {}

    board = build_board(_gh_json(["issue", "list", "--state", "open", "--limit", "200", "--json",
                                  "number,title,labels,updatedAt,milestone,body"]) or [], {},
                        args.milestone)
    plan = plan_project_sync(board, items.get("items", []), status.get("options", []))

    for e in plan["edits"]:
        print("  #%-5s %-14s → %s" % (e["number"], e["from"], e["to"]))
    for c in plan["unmapped"]:
        print("  column %r has no matching Status option — not guessing one" % c, file=sys.stderr)
    if plan["absent"]:
        print("  not in the project: %s" % ", ".join("#%d" % n for n in plan["absent"]))
    if not plan["edits"]:
        print("  project already matches the computed board")
        return 0
    if not args.apply:
        print("\n(dry run — add --apply to write %d change(s) to the project)" % len(plan["edits"]))
        return 0

    pid = next((p.get("id") for p in plist if str(p.get("number")) == str(args.number)), None)
    failed = 0
    for e in plan["edits"]:
        code, _ = run(["gh", "project", "item-edit", "--id", e["item_id"], "--project-id", pid,
                       "--field-id", status.get("id"),
                       "--single-select-option-id", e["option_id"]])
        if code != 0:
            print("  FAILED #%s" % e["number"], file=sys.stderr)
            failed += 1
    print("  wrote %d, failed %d" % (len(plan["edits"]) - failed, failed))
    return 1 if failed else 0


# ------------------------------------------------------------------ dispatch

# Only invocations verified against an installed CLI belong here. A guessed flag produces a command
# that fails in CI at the least convenient moment, so an unknown agent is refused, never improvised.
AGENTS = {
    "claude": ["claude", "-p"],        # verified 2026-09-10, Claude Code 2.1.267
    "codex": ["codex", "exec"],        # verified 2026-09-10
}
UNSUPPORTED = {
    # Not an install problem, and recording it as one invited re-enabling this the moment a shim was fixed:
    # agy is installed and on PATH here. Antigravity's own FAQ names third-party software accessing it as a
    # Terms violation and grounds for suspension, which no install can change. Launch it, never drive it.
    "antigravity": "its terms forbid third-party tools accessing it; open it yourself instead",
    # Not an invocation problem either, and the old reason said it was: `gemini -p` is documented in
    # 0.60.0's own --help and runs, reaching the auth layer, which is as far as a bad invocation could
    # get. Google cut every individual tier — free, AI Pro, AI Ultra — off this client on 2026-06-18,
    # so a freshly completed OAuth is still refused (IneligibleTierError, UNSUPPORTED_CLIENT) and
    # pointed at Antigravity, the row above. Only a paid API key or a Code Assist Standard/Enterprise
    # licence signs in, and neither is a subscription this family may assume. Verified 2026-09-16.
    "gemini": "Google ended individual-tier access 2026-06-18; only a paid API key or Code Assist licence signs in",
}


# install.sh writes one copy of the family per agent, and an agent can only read its own root.
# Claude Code's is the hidden symlink both installs maintain (ADR 0054): a PLUGIN install creates
# no per-CLI link, so ~/.claude/skills/dev is absent and every prompt built from it named a path
# that did not exist.
ROOTS = {
    "claude": "~/.claude/.dev-root",
    "codex": "~/.codex/skills/dev",
}
# The per-CLI link a symlink install still writes, for a machine installed before 0054.
FALLBACKS = {"claude": "~/.claude/skills/dev"}


def skill_root(agent: Optional[str] = None) -> str:
    """Where the family is installed for this agent, not where it was cloned — see SKILL.md.

    Named agent wins: pointing Codex at ~/.claude/skills/dev asks it to read a door it may not have,
    and reports "not installed" on a machine where its own copy is sitting there. With no agent, the
    first installed root wins, so doctor and the door list still work with either CLI alone.
    """
    if agent in ROOTS:
        named = os.path.expanduser(ROOTS[agent])
        if os.path.isdir(named):
            return named
        fallback = os.path.expanduser(FALLBACKS.get(agent, ""))
        return fallback if fallback and os.path.isdir(fallback) else named
    for path in ROOTS.values():
        expanded = os.path.expanduser(path)
        if os.path.isdir(expanded):
            return expanded
    return os.path.expanduser(ROOTS["claude"])


def resolve_door(root: str, door: Optional[str]) -> Optional[str]:
    """`dev` is the root SKILL.md; anything else is a member door."""
    path = os.path.join(root, "SKILL.md") if door in (None, "dev") \
        else os.path.join(root, "skills", door, "SKILL.md")
    return path if os.path.isfile(path) else None


def list_doors(root: str) -> List[str]:
    """A door is a directory holding a SKILL.md — .DS_Store is not a door."""
    skills = os.path.join(root, "skills")
    if not os.path.isdir(skills):
        return []
    return sorted(d for d in os.listdir(skills)
                  if os.path.isfile(os.path.join(skills, d, "SKILL.md")))


def available_agents() -> List[str]:
    """`shutil.which`, not `command -v`: that is a shell builtin, and /usr/bin/command exists on
    macOS but not on the Linux runner CI uses — so the subprocess form works here and fails there."""
    return [name for name in AGENTS if shutil.which(name)]


def build_prompt(door_path: str, door: str, args: List[str]) -> str:
    extra = (" Arguments: " + " ".join(args)) if args else ""
    return ("Read %s and execute it exactly as written, following every phase and gate it "
            "defines.%s" % (door_path, extra))


def build_command(agent: str, prompt: str) -> List[str]:
    return AGENTS[agent] + [prompt]


def origin_ref(base: Optional[str], cwd: Optional[str] = None) -> Optional[str]:
    """origin/<base> when the remote has it, so a local copy that lags never counts merged work as unmerged."""
    if not base:
        return base
    code, _ = run(["git", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/%s" % base], cwd)
    return "refs/remotes/origin/%s" % base if code == 0 else base


def cmd_run(args) -> int:
    # The agent is resolved first because it decides which root to read: the door path goes into the
    # prompt, and the agent is the one that has to be able to open it.
    agent = args.agent
    if agent in UNSUPPORTED:
        print("%s is not supported: %s" % (agent, UNSUPPORTED[agent]), file=sys.stderr)
        return 2
    if agent is None:
        found = available_agents()
        if not found:
            print("no supported agent CLI on PATH (%s)" % ", ".join(sorted(AGENTS)), file=sys.stderr)
            return 2
        agent = found[0]

    root = skill_root(agent)
    if not os.path.isdir(root):
        print("skill root not found at %s — run install.sh" % root, file=sys.stderr)
        return 2
    door_path = resolve_door(root, args.door)
    if not door_path:
        print("no such door: %s\navailable: dev, %s" % (args.door, ", ".join(list_doors(root))),
              file=sys.stderr)
        return 2

    cmd = build_command(agent, build_prompt(door_path, args.door or "dev", args.args))
    printable = " ".join(cmd[:-1] + ['"%s"' % cmd[-1]])
    if not args.execute:
        # Dry run is the DEFAULT: this spawns an agent that can write to the repo, and a command
        # printed for review is useful, while one run by surprise is not.
        print(printable)
        print("\n(dry run — add --execute to actually dispatch)")
        return 0
    print("dispatching: %s" % printable, file=sys.stderr)
    try:
        return subprocess.run(cmd).returncode
    except OSError as e:
        print("could not start %s: %s" % (agent, e), file=sys.stderr)
        return 2


def _gitignore_covers_state(root: str) -> bool:
    code, _ = run(["git", "check-ignore", "-q", os.path.join(STATE_DIR, "x.json")], root)
    return code == 0


def cmd_doctor(args) -> int:
    """Report environment readiness; never repairs another repo on its own initiative."""
    rows = []
    root = repo_root()
    rows.append(("git repo", bool(root), root or "not inside a git repository"))

    if root:
        rows.append(("origin", bool(remote_slug()), remote_slug() or "no origin remote"))
        rows.append(("base branch", bool(resolve_base()), resolve_base() or "unresolved"))
        ignored = _gitignore_covers_state(root)
        rows.append((".dev/ ignored", ignored,
                     "yes" if ignored else "NOT ignored — add '%s/' to .gitignore" % STATE_DIR))

    code, out = run(["gh", "auth", "status"])
    rows.append(("gh auth", code == 0, "authenticated" if code == 0 else "gh missing or logged out"))

    ok_py = sys.version_info >= (3, 8)
    rows.append(("python", ok_py, sys.version.split()[0]))

    # Per agent, because install.sh writes one copy each and a run reads the root of the agent it
    # dispatches to. Failing only when NO agent has it: one CLI installed is a whole setup, not half of one.
    installed = [name for name, path in ROOTS.items() if os.path.isdir(os.path.expanduser(path))]
    rows.append(("skill root", bool(installed),
                 ", ".join("%s at %s" % (n, os.path.expanduser(ROOTS[n])) for n in installed)
                 if installed else "no agent has it — run install.sh"))

    failed = 0
    for name, ok, detail in rows:
        if not ok:
            failed += 1
        print("%-15s %-4s %s" % (name, "ok" if ok else "WARN", detail))

    # Optional capabilities are REPORTED, never counted as failures — the family works without
    # every one of them, and a doctor that fails on an unused extra is a doctor people stop running.
    missing = [name for name in ROOTS if name not in installed]
    if installed and missing:
        print("%-15s %-4s %s" % ("skill root", "--",
                                 "%s has no copy — `dev run --agent %s` cannot read a door"
                                 % (", ".join(missing), missing[0])))

    owner = (remote_slug() or "/").split("/")[0]
    has_projects = owner and run(["gh", "project", "list", "--owner", owner,
                                  "--format", "json"])[0] == 0
    print("%-15s %-4s %s" % ("projects v2", "--",
                             "available — `dev project` can mirror the board" if has_projects
                             else "not available (optional; needs `gh auth refresh -s project`)"))
    return 1 if failed else 0


# ---------------------------------------------------------------- diagram check

DIAGRAM_DIR = os.path.join("docs", "atlas")
DIAGRAM_DIRS = (DIAGRAM_DIR, os.path.join("docs", "diagrams"))   # docs/diagrams: where dev:diagram put them before ADR 0066
DIAGRAM_SKIP = {"subgraph", "end", "classDef", "class", "style", "linkStyle", "click", "direction"}


def _diagram_skip(line: str) -> bool:
    """A Mermaid line that declares no box: a group, a style, a comment."""
    words = line.split()
    return not words or words[0] in DIAGRAM_SKIP or words[0].startswith("%%")
_DIAGRAM_NODE = re.compile(r"(?<![\w-])([A-Za-z_]\w*(?:-\w+)*)\s*(?:[\[\(\{]|>(?=[^\]]*\]))")
_DIAGRAM_LABEL = re.compile(r'\|[^|]*\||"[^"]*"|\[[^\]]*\]|\([^)]*\)|\{[^}]*\}|(?<=\w)>[^\]]*\]')
DIAGRAM_SRC = re.compile(r"^(?P<path>[^:]+?)(?::(?P<a>\d+)(?:-(?P<b>\d+))?)?$")


def diagram_parse(text: str) -> Tuple[List[str], Dict[str, List[str]], bool]:
    """A diagram file's declared node ids, its Evidence rows, and whether it says `evidence: none`."""
    nodes: List[str] = []
    in_block = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_block = (not in_block) and line.strip()[3:].strip() == "mermaid"
            continue
        if not in_block or _diagram_skip(line):
            continue
        # Blank the labels first, so a word inside one is never read as a node.
        for n in _DIAGRAM_NODE.findall(_DIAGRAM_LABEL.sub(lambda m: m.group(0)[0] + m.group(0)[-1], line)):
            if n not in ("graph", "flowchart") and n not in nodes:
                nodes.append(n)
    evidence: Dict[str, List[str]] = {}
    section = None
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if section != "evidence" or not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`").strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not cells[0] or set(cells[0]) <= set("-: ") or cells[0].lower() == "node":
            continue
        evidence[cells[0]] = [x.strip().strip("`").strip() for x in cells[1].split(",") if x.strip()]
    no_evidence = re.search(r"^evidence:\s*none\s*$", text, re.M) is not None
    return nodes, evidence, no_evidence


def diagram_problems(path: str, root: str) -> List[str]:
    """What is wrong with one diagram file, checked against the files in `root` as they are now."""
    with open(path, encoding="utf-8") as fh:
        nodes, evidence, no_evidence = diagram_parse(fh.read())
    if not nodes:
        return ["no ```mermaid block with declared nodes (write each as `id[Label]`)"]
    if no_evidence:
        return []
    out = []
    for n in nodes:
        if n not in evidence:
            out.append("node `%s` has no Evidence row" % n)
    for n, sources in evidence.items():
        if n not in nodes:
            out.append("Evidence row `%s` is not a node in the diagram" % n)
        if not sources:
            out.append("node `%s` cites nothing" % n)
        for src in sources:
            m = DIAGRAM_SRC.match(src)
            rel = m.group("path") if m else src
            full = os.path.join(root, rel)
            if not os.path.exists(full):
                out.append("node `%s`: %s does not exist" % (n, rel))
                continue
            if m and m.group("a"):
                a = int(m.group("a"))
                b = int(m.group("b") or a)
                if os.path.isdir(full):
                    out.append("node `%s`: %s is a folder, a line range needs a file" % (n, rel))
                    continue
                with open(full, encoding="utf-8", errors="replace") as fh:
                    total = sum(1 for _ in fh)
                if a < 1 or b < a or b > total:
                    out.append("node `%s`: %s has %d lines, cited %d-%d" % (n, rel, total, a, b))
    return out


VIEWER = "diagram-viewer.html"


def _inline_md(text: str) -> str:
    out = html_escape(text)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)


def _md_to_html(md: str) -> str:
    """Enough Markdown for a diagram's notes: headings, paragraphs, lists, tables, code spans."""
    out: List[str] = []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        if lines[0].startswith("#"):
            level = min(len(lines[0]) - len(lines[0].lstrip("#")) + 1, 4)
            out.append("<h%d>%s</h%d>" % (level, _inline_md(lines[0].lstrip("#").strip()), level))
            lines = lines[1:]
            if not lines:
                continue
        if all(l.lstrip().startswith(("- ", "* ")) for l in lines):
            out.append("<ul>" + "".join("<li>%s</li>" % _inline_md(l.lstrip()[2:]) for l in lines) + "</ul>")
        elif all(l.strip().startswith("|") for l in lines):
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines
                    if not set(l.strip().strip("|")) <= set("-:| ")]
            head, body = rows[0], rows[1:]
            out.append("<table><tr>%s</tr>%s</table>" % (
                "".join("<th>%s</th>" % _inline_md(c) for c in head),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _inline_md(c) for c in r) for r in body)))
        else:
            out.append("<p>%s</p>" % _inline_md(" ".join(l.strip() for l in lines)))
    return "\n".join(out)


def html_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


SNIPPET_LINES = 80
DIAGRAM_BOX = re.compile(r'(?<![\w-])([A-Za-z_]\w*(?:-\w+)*)\s*(\[\(|\(\[|\(\(|\[\[|\{\{|\[|\(|\{|>)("[^"]*"|[^\]\)\}"]*)[\]\)\}]+')
# One link between boxes: `-->`, `---`, `-.->`, `==>`, or text in the middle (`-- reads -->`), then an optional |label|.
DIAGRAM_LINK = re.compile(r'\s*(?:--\s+([^|>]+?)\s+-->|-\.\s+([^|>]+?)\s+\.->|==\s+([^|>]+?)\s+==>'
                          r'|<?(?:-{2,}|={2,}|-\.+-)[>ox]?)\s*(?:\|([^|]*)\|)?\s*')


def diagram_graph(source: str) -> Dict[str, object]:
    """The Mermaid block as data: boxes (title, what it does, kind, group), links in the order written, groups."""
    nodes: Dict[str, Dict[str, str]] = {}
    order: List[str] = []
    edges: List[Dict[str, str]] = []
    groups: List[Dict[str, object]] = []
    stack: List[Dict[str, object]] = []

    def box(m) -> str:
        nid, opener, label = m.group(1), m.group(2), m.group(3).strip().strip('"')
        if nodes.get(nid, {}).get("bare"):   # used bare in a link first, declared later: the declaration wins
            del nodes[nid]
            order.remove(nid)
        if nid not in nodes:
            # The shape says what a box is: a cylinder stores, a rounded box runs, a diamond decides.
            kind = ("store" if opener == "[(" else "decide" if opener.startswith("{")
                    else "run" if opener.startswith("(") or opener == "[[" else "plain")
            parts = [x.strip() for x in re.split(r"<br\s*/?>", label) if x.strip()] or [nid]
            nodes[nid] = {"id": nid, "title": parts[0], "sub": " · ".join(parts[1:]), "kind": kind,
                          "group": stack[-1]["id"] if stack else ""}
            order.append(nid)
            if stack:
                stack[-1]["nodes"].append(nid)
        return nid

    for raw in source.splitlines():
        line = raw.strip()
        words = line.split()
        if not words or words[0].startswith("%%") or words[0] in ("flowchart", "graph"):
            continue
        if words[0] == "subgraph":
            m = re.match(r'subgraph\s+([\w-]+)?\s*(?:\[(.*)\]|"(.*)")?\s*$', line)
            gid = (m.group(1) if m and m.group(1) else "g%d" % len(groups))
            label = ((m.group(2) or m.group(3)) if m else None) or gid
            g = {"id": gid, "label": label.strip().strip('"'), "nodes": []}  # type: Dict[str, object]
            groups.append(g)
            stack.append(g)
            continue
        if words[0] == "end":
            if stack:
                stack.pop()
            continue
        if _diagram_skip(line):
            continue
        line = re.sub(r":::[\w-]+", "", line).rstrip(";").strip()   # a class suffix and a closing `;` are not boxes
        pieces = re.split(r"(\|[^|]*\|)", line)   # an edge label |...| is text, never a box
        flat = "".join(pc if pc.startswith("|") else DIAGRAM_BOX.sub(box, pc) for pc in pieces)
        parts = DIAGRAM_LINK.split(flat)
        # split() gives: ids, then 4 captured label slots, then ids, ...
        ends = [[x.strip() for x in parts[i].split("&") if x.strip()] for i in range(0, len(parts), 5)]
        labels = [next((x for x in parts[i + 1:i + 5] if x), "") for i in range(0, len(parts) - 1, 5)]
        for i, label in enumerate(labels):
            for a in ends[i]:
                for b in ends[i + 1]:
                    for nid in (a, b):
                        if nid not in nodes and re.match(r"^[A-Za-z_][\w-]*$", nid):
                            nodes[nid] = {"id": nid, "title": nid, "sub": "", "kind": "plain",
                                          "group": stack[-1]["id"] if stack else "", "bare": "1"}
                            order.append(nid)
                    if a in nodes and b in nodes:
                        edges.append({"from": a, "to": b, "label": label.strip().strip('"')})
    return {"nodes": [nodes[n] for n in order], "edges": edges, "groups": groups}


def _diagram_drift(root: str, sha: str, paths: List[str]) -> List[str]:
    """Commits after the drawing that touched these paths, newest first: what may have moved under the box."""
    if not re.match(r"^[0-9a-fA-F]{4,40}$", sha or "") or not paths or not repo_root(root):
        return []   # a drawn-at that is not a sha is never handed to git, where `-x` would read as an option
    code, out = run(["git", "log", "--format=%h %s", "%s..HEAD" % sha, "--"] + paths, root)
    return out.splitlines()[:20] if code == 0 and out else []


def diagram_open_prs(slug: str) -> List[Dict[str, object]]:
    """Open pull requests and the files each one changes, read with gh; empty when gh is missing or offline."""
    pulls = _gh_json(["api", "repos/%s/pulls?state=open&per_page=30" % slug]) or []
    out = []
    for pr in pulls if isinstance(pulls, list) else []:
        files = _gh_json(["api", "repos/%s/pulls/%d/files?per_page=100" % (slug, pr["number"])]) or []
        out.append({"number": pr["number"], "title": pr.get("title", ""), "url": pr.get("html_url", ""),
                    "files": [f["filename"] for f in files if isinstance(f, dict) and "filename" in f]})
    return out


def diagram_render(path: str, root: str, slug: Optional[str] = None,
                   prs: Optional[List[Dict[str, object]]] = None) -> str:
    """One self-contained HTML page for a diagram file: the map, its story, each box's code and sources, its cycle."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    nodes, evidence, _ = diagram_parse(text)
    front = {}
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                front[k.strip()] = v.strip()
    body = text[m.end():] if m else text
    title_m = re.search(r"^# (.+)$", body, re.M)
    title = title_m.group(1).strip() if title_m else os.path.splitext(os.path.basename(path))[0]
    block = re.search(r"```mermaid\n(.*?)```", body, re.S)
    source = block.group(1) if block else ""
    after = body[block.end():] if block else body
    notes = after.split("\n## Evidence", 1)[0]
    graph = diagram_graph(source)
    sha = front.get("drawn-at") or head_sha(root) or ""

    def link(src: str) -> Dict[str, object]:
        sm = DIAGRAM_SRC.match(src)
        rel = sm.group("path") if sm else src
        full = os.path.join(root, rel)
        item = {"text": src, "path": rel, "url": ""}  # type: Dict[str, object]
        here = os.path.realpath(root)
        if not os.path.realpath(full).startswith(here + os.sep) and os.path.realpath(full) != here:
            item["missing"] = True   # outside the repo: never read into a page that may be shared
            return item
        if slug and sha:
            url = "https://github.com/%s/%s/%s/%s" % (slug, "tree" if os.path.isdir(full) else "blob", sha, rel)
            if sm and sm.group("a"):
                url += "#L%s" % sm.group("a") + ("-L%s" % sm.group("b") if sm.group("b") else "")
            item["url"] = url
        if os.path.isdir(full):
            names = sorted(n + ("/" if os.path.isdir(os.path.join(full, n)) else "") for n in os.listdir(full) if not n.startswith("."))
            item["entries"] = names[:40] + (["… %d more" % (len(names) - 40)] if len(names) > 40 else [])
        elif os.path.isfile(full):
            with open(full, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
            a = int(sm.group("a")) if sm and sm.group("a") else 1
            b = int(sm.group("b") or a) if sm and sm.group("a") else len(lines)
            b = min(b, len(lines))
            shown = lines[a - 1:min(b, a - 1 + SNIPPET_LINES)]
            item.update({"from": a, "code": shown, "more": max(0, b - a + 1 - len(shown)), "total": len(lines)})
        else:
            item["missing"] = True
        return item

    problems = diagram_problems(path, root)
    ev = {n: [link(x) for x in srcs] for n, srcs in evidence.items()}
    cycle = {}  # type: Dict[str, Dict[str, object]]
    for n in nodes:
        paths = [str(x["path"]) for x in ev.get(n, [])]
        touched = [{"number": pr["number"], "title": pr["title"], "url": pr["url"]} for pr in (prs or [])
                   if any(f == p or f.startswith(p.rstrip("/") + "/") for f in pr["files"] for p in paths)]
        inside = [str(x["path"]) for x in ev.get(n, []) if not x.get("missing")]
        cycle[n] = {"drift": _diagram_drift(root, sha, inside),
                    "prs": touched, "stale": [p for p in problems if p.startswith("node `%s`" % n)]}
    data = {
        "name": os.path.splitext(os.path.basename(path))[0],
        "title": title, "kind": front.get("kind", ""), "sha": sha[:10], "slug": slug or "",
        "nodes": graph["nodes"], "edges": graph["edges"], "groups": graph["groups"],
        "evidence": ev, "problems": problems, "cycle": cycle,
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, VIEWER), encoding="utf-8") as fh:
        page = fh.read()
    # Inside <script>, so nothing in the data may read as markup; one pass, so no value is filled in twice.
    payload = json.dumps(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    values = {"TITLE": html_escape(title), "NOTES": _md_to_html(notes), "DATA": payload}
    return re.sub(r"__(TITLE|NOTES|DATA)__", lambda m: values[m.group(1)], page)


def cmd_diagram_render(args) -> int:
    root = repo_root() or os.getcwd()
    out = args.out or os.path.splitext(args.file)[0] + ".html"
    slug = remote_slug(root)
    prs = diagram_open_prs(slug) if slug and not args.offline else []
    page = diagram_render(args.file, root, slug, prs)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(out)
    return 0


def cmd_diagram(args) -> int:
    root = repo_root() or os.getcwd()
    files = args.files
    if not files:
        files = [os.path.join(root, d, f) for d in DIAGRAM_DIRS if os.path.isdir(os.path.join(root, d))
                 for f in sorted(os.listdir(os.path.join(root, d))) if f.endswith(".md")]
    if not files:
        print("no maps in %s" % " or ".join(DIAGRAM_DIRS))
        return 0
    failed = 0
    for f in files:
        problems = diagram_problems(f, root)
        name = os.path.relpath(f, root)
        if problems:
            failed += 1
            print("STALE %s" % name)
            for p in problems:
                print("      %s" % p)
        else:
            print("ok    %s" % name)
    return 1 if failed else 0


def _add_atlas(sub, name: str) -> None:
    ar = sub.add_parser(name, help="check that every box of a docs/atlas map cites a file that exists, or render a map"
                        if name == "atlas" else "the old name of atlas, kept so older calls still work")
    asub = ar.add_subparsers(dest="action", required=True)
    ac = asub.add_parser("check", help="check docs/atlas/*.md, or the files given")
    ac.add_argument("files", nargs="*")
    ac.set_defaults(func=cmd_diagram)
    ar_r = asub.add_parser("render", help="write one self-contained HTML page for a diagram")
    ar_r.add_argument("file")
    ar_r.add_argument("--out", help="where the page goes; default: beside the .md, as .html")
    ar_r.add_argument("--offline", action="store_true", help="do not ask GitHub which open PRs touch each box")
    ar_r.set_defaults(func=cmd_diagram_render)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dev", description="dev family deterministic helpers")
    sub = p.add_subparsers(dest="group", required=True)

    state = sub.add_parser("state", help="phase state for the current branch")
    ssub = state.add_subparsers(dest="action", required=True)

    cp = ssub.add_parser("checkpoint", help="record the phase just completed")
    cp.add_argument("--phase", type=int, required=True)
    cp.add_argument("--tier", choices=["light", "standard", "deep"])
    cp.add_argument("--attempt", help="what was tried, recorded in attempts[]")
    cp.add_argument("--outcome", choices=["success", "failure"])
    cp.add_argument("--issue", type=int, help="the task's issue number; keys the state as .dev/issue-N.json")
    cp.add_argument("--local", help="a docs/backlog/ entry's id, for a task with no issue; keys .dev/local-ID.json")
    cp.set_defaults(func=cmd_checkpoint)

    rd = ssub.add_parser("read", help="print the state file as JSON")
    rd.add_argument("--branch")
    rd.set_defaults(func=cmd_read)

    vf = ssub.add_parser("verify", help="fail if state disagrees with git")
    vf.set_defaults(func=cmd_verify)

    bd = sub.add_parser("board", help="classify open issues into columns")
    bd.add_argument("--json", action="store_true")
    bd.add_argument("--limit", type=int, default=200)
    bd.add_argument("--top", type=int, default=3, help="backlog rows to show")
    bd.add_argument("--milestone", help="the active milestone; its members are the queue. "
                    "Default: dev:roadmap's rule")
    bd.set_defaults(func=cmd_board)

    rn = sub.add_parser("run", help="dispatch a door to an agent CLI (dry run by default)")
    rn.add_argument("door", nargs="?", help="door name, or 'dev' for the full pipeline")
    rn.add_argument("args", nargs="*", help="arguments passed to the door")
    rn.add_argument("--agent", choices=sorted(list(AGENTS) + list(UNSUPPORTED)))
    rn.add_argument("--execute", action="store_true", help="actually dispatch")
    rn.set_defaults(func=cmd_run)

    pj = sub.add_parser("project", help="mirror the computed board into a GitHub Project v2")
    pj.add_argument("--number", type=int, help="project number; omit to list")
    pj.add_argument("--milestone", help="the active milestone; its members are the queue")
    pj.add_argument("--apply", action="store_true", help="actually write; default is a dry run")
    pj.set_defaults(func=cmd_project)

    for name in ("atlas", "diagram"):   # `diagram`: the name before ADR 0066, kept so old calls still work
        _add_atlas(sub, name)

    dr = sub.add_parser("doctor", help="check the environment this family needs")
    dr.set_defaults(func=cmd_doctor)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
