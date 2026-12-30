"""The branch cleanup deletes a routine's old branch only when main holds everything on it."""

import os
import subprocess
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "cleanup_routine_branches.sh"
ROUTINE, SHADOW = "ccs-news-routine@co2crc.com.au", "ccs-news-shadow@co2crc.com.au"


class Repo:
    def __init__(self, tmp):
        self.tmp, self.work, self.remote = tmp, tmp / "work", tmp / "remote.git"
        (tmp / "bin").mkdir()
        self.pull_requests("")
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", str(self.work)], check=True)
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        self.git("remote", "add", "origin", str(self.remote))
        self.commit({"README.md": "start"}, ROUTINE)
        self.git("push", "-q", "origin", "main")

    def pull_requests(self, discussed, code=0):
        """A stand-in for gh that prints the branches with a discussed pull request."""
        gh = self.tmp / "bin" / "gh"
        gh.write_text(f"#!/bin/bash\nprintf '%s' '{discussed}'\nexit {code}\n")
        gh.chmod(0o755)

    def git(self, *args, days=0, who=ROUTINE):
        when = f"{int(time.time() - days * 86400)} +0000"
        env = {**os.environ, "GIT_AUTHOR_NAME": "x", "GIT_COMMITTER_NAME": "x", "GIT_AUTHOR_EMAIL": who, "GIT_COMMITTER_EMAIL": who,
               "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
        return subprocess.run(["git", *args], cwd=self.work, env=env, check=True, capture_output=True, text=True).stdout

    def commit(self, files, who, days=0):
        for name, text in files.items():
            path = self.work / name
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(exist_ok=True)
                path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x", days=days, who=who)

    def branch(self, name, files, who=ROUTINE, days=5):
        self.git("switch", "-q", "-c", name, "main")
        self.commit(files, who, days)
        self.git("push", "-q", "origin", name)
        self.git("switch", "-q", "main")

    def on_main(self, files):
        self.commit(files, ROUTINE)
        self.git("push", "-q", "origin", "main")

    def run(self, **env):
        path = f'{self.tmp / "bin"}{os.pathsep}{os.environ["PATH"]}'
        done = subprocess.run(["bash", str(SCRIPT)], cwd=self.work, env={**os.environ, "PATH": path, **env}, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout

    def left(self):
        out = subprocess.run(["git", "for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads"], cwd=self.remote, capture_output=True, text=True, check=True)
        return set(out.stdout.split()) - {"main"}


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def test_only_copied_routine_branches_go(repo):
    repo.branch("claude/copied", {"audit/a.json": "one"})
    repo.branch("claude/shadow", {"audit/b.json": "two"}, who=SHADOW)
    repo.branch("claude/recent", {"audit/a.json": "one"}, days=1)
    repo.branch("claude/different", {"audit/a.json": "another version"})
    repo.branch("claude/person", {"audit/a.json": "one"}, who="someone@example.com")
    repo.branch("claude/removes", {"README.md": None})
    repo.branch("feature/other", {"audit/a.json": "one"})
    repo.on_main({"audit/a.json": "one", "audit/b.json": "two"})
    repo.on_main({"audit/a.json": "edited later"})  # the copied version is still in main's history
    assert repo.run().endswith("2 deleted, 4 kept.\n")
    assert repo.left() == {"claude/recent", "claude/different", "claude/person", "claude/removes", "feature/other"}


def test_a_persons_commit_below_a_routine_commit_keeps_the_branch(repo):
    repo.branch("claude/mixed", {"audit/a.json": "one"}, who="someone@example.com")
    repo.git("switch", "-q", "claude/mixed")
    repo.commit({"audit/b.json": "two"}, ROUTINE, days=5)
    repo.git("push", "-q", "origin", "claude/mixed")
    repo.git("switch", "-q", "main")
    repo.on_main({"audit/a.json": "one", "audit/b.json": "two"})
    repo.run()
    assert repo.left() == {"claude/mixed"}


def test_a_discussed_pull_request_or_an_unreadable_list_keeps_the_branch(repo):
    repo.branch("claude/copied", {"audit/a.json": "one"})
    repo.on_main({"audit/a.json": "one"})
    repo.pull_requests("claude/copied\n")
    repo.run()
    assert repo.left() == {"claude/copied"}
    repo.pull_requests("", code=1)
    assert "No branch was deleted" in repo.run()
    assert repo.left() == {"claude/copied"}


def test_a_dry_run_deletes_nothing(repo):
    repo.branch("claude/copied", {"audit/a.json": "one"})
    repo.on_main({"audit/a.json": "one"})
    assert "would delete claude/copied" in repo.run(DRY_RUN="1")
    assert repo.left() == {"claude/copied"}


def test_the_workflow_runs_it_after_delivery_and_cannot_block_it():
    text = (SCRIPT.parent.parent / ".github" / "workflows" / "reconcile-routine-branch.yml").read_text(encoding="utf-8")
    job = text[text.index("\n  cleanup:"):]
    assert "needs: reconcile" in job and "continue-on-error: true" in job and "scripts/cleanup_routine_branches.sh" in job
    assert "pull-requests: read" in text
