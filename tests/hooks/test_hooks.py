"""The hooks' verdicts, run against a throwaway repo with a stubbed `gh`."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

HOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hooks")


def sh(*args, cwd=None, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


@unittest.skipUnless(shutil.which("jq") and shutil.which("git"), "needs jq and git")
class HookVerdicts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")  # no ~/.claude/hooks: a fresh machine
        os.makedirs(self.home)
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        bindir = os.path.join(self.tmp, "bin")
        os.makedirs(bindir)
        # gh stub: the PR's base comes from $GH_BASE, the default branch is main.
        with open(os.path.join(bindir, "gh"), "w") as f:
            f.write('#!/usr/bin/env bash\n'
                    'case "$*" in *baseRefName*) echo "${GH_BASE:-}";; *defaultBranchRef*) echo main;; esac\n')
        os.chmod(os.path.join(bindir, "gh"), 0o755)
        self.env = dict(os.environ, HOME=self.home, PATH=bindir + os.pathsep + os.environ["PATH"],
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@t")
        sh("git", "init", "-q", "-b", "main", cwd=self.repo, env=self.env)
        sh("git", "commit", "-q", "--allow-empty", "-m", "init", cwd=self.repo, env=self.env)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def on(self, branch):
        sh("git", "switch", "-q", "-c", branch, cwd=self.repo, env=self.env)

    def run_hook(self, hook, payload, base=""):
        env = dict(self.env, GH_BASE=base)
        payload.setdefault("cwd", self.repo)
        p = subprocess.run([os.path.join(HOOKS, hook)], input=json.dumps(payload),
                           env=env, capture_output=True, text=True)
        decision = "allow"
        if p.returncode == 2:
            decision = "deny"
        elif p.stdout.strip():
            decision = json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
        return decision, p

    def bash(self, cmd, base=""):
        return self.run_hook("pr-gates.sh", {"tool_name": "Bash", "tool_input": {"command": cmd}}, base)

    def edit(self):
        return self.run_hook("branch-guard.sh", {"tool_name": "Edit",
                                                 "tool_input": {"file_path": os.path.join(self.repo, "a.txt")}})

    # branch-guard
    def test_write_on_main_is_denied_without_log_noise(self):
        d, p = self.edit()
        self.assertEqual(d, "deny")
        self.assertNotIn("No such file", p.stderr)

    def test_write_on_pre_prod_is_denied(self):
        self.on("pre-prod")
        self.assertEqual(self.edit()[0], "deny")

    def test_write_on_a_feature_branch_passes(self):
        self.on("gh-1-x")
        self.assertEqual(self.edit()[0], "allow")

    # pushes
    def test_bare_push_on_main_is_denied(self):
        for cmd in ("git push", "git push origin", "git push -u origin HEAD"):
            self.assertEqual(self.bash(cmd)[0], "deny", cmd)

    def test_named_push_to_main_is_denied(self):
        self.on("gh-1-x")
        self.assertEqual(self.bash("git push origin HEAD:main")[0], "deny")

    def test_feature_push_passes(self):
        self.on("gh-1-x")
        for cmd in ("git push", "git push -u origin HEAD", "git push -u origin gh-1-x"):
            self.assertEqual(self.bash(cmd)[0], "allow", cmd)

    def test_remote_delete_asks(self):
        self.on("gh-1-x")
        for cmd in ("git push origin --delete old", "git push origin :old", "git push -d origin old",
                    "gh api -X DELETE repos/o/r/git/refs/heads/old"):
            self.assertEqual(self.bash(cmd)[0], "ask", cmd)

    # merges
    def test_every_merge_asks(self):
        self.on("gh-1-x")
        self.assertEqual(self.bash("gh pr merge 5 --squash", base="staging")[0], "ask")
        d, p = self.bash("gh pr merge 5 --squash --delete-branch", base="staging")
        self.assertIn("DELETES", p.stdout)
        d, p = self.bash("gh pr merge 5", base="main")
        self.assertIn("AUTO-DEPLOYS PROD", p.stdout)

    def test_api_merge_asks(self):
        self.on("gh-1-x")
        self.assertEqual(self.bash("gh api -X PUT repos/o/r/pulls/5/merge", base="staging")[0], "ask")
        self.assertEqual(self.bash("gh api repos/o/r/pulls/5/merge")[0], "allow")  # a GET only reads

    def test_pr_body_gate_still_holds(self):
        self.on("gh-1-x")
        self.assertEqual(self.bash('gh pr create --title t --body "no sections"')[0], "deny")
        body = "Summary\n## PIPELINE\nTier: Light\n## DOCS\nnone needed"
        self.assertEqual(self.bash("gh pr create --title t --body '%s'" % body)[0], "allow")

    def test_deny_beats_a_held_ask(self):
        self.assertEqual(self.bash("gh pr merge 5 && git push origin main", base="staging")[0], "deny")


if __name__ == "__main__":
    unittest.main()
