"""Offline integration tests: real local Git remotes, no board or GitHub writes."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("sync_skill", Path(__file__).resolve().parents[1] / "sync_skill.py")
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="stm32-skill-sync-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.remote = self.base / "upstream.git"
        self.writer = self.base / "writer"
        self.checkout = self.base / "checkout"
        self.git(self.base, "init", "--bare", "--initial-branch=main", str(self.remote))
        self.git(self.base, "clone", str(self.remote), str(self.writer))
        self.identity(self.writer)
        self.commit(self.writer, "SKILL.md", "baseline\n")
        self.git(self.writer, "push", "origin", "main")
        self.git(self.base, "clone", str(self.remote), str(self.checkout))
        self.identity(self.checkout)

    def git(self, repo, *args):
        env = os.environ.copy()
        # Ignore user signing/hooks in disposable test repositories.
        result = subprocess.run(
            ["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "-C", str(repo), *args],
            check=True, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
        )
        return result.stdout.strip()

    def identity(self, repo):
        self.git(repo, "config", "user.name", "Skill Sync Test")
        self.git(repo, "config", "user.email", "skill-test@example.invalid")
        self.git(repo, "config", "commit.gpgsign", "false")
        self.git(repo, "config", "core.hooksPath", "")

    def commit(self, repo, name, value):
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        self.git(repo, "add", name)
        self.git(repo, "commit", "-m", name)
        return self.git(repo, "rev-parse", "HEAD")

    def advance(self):
        revision = self.commit(self.writer, "SKILL.md", "upstream changed\n")
        self.git(self.writer, "push", "origin", "main")
        return revision

    def test_current_reports_verified_commit(self):
        result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertTrue(result["ok"] and result["latest"])
        self.assertFalse(result["changed"])
        self.assertEqual(result["local_commit"], result["remote_commit"])

    def test_check_does_not_change_checkout_then_apply_fast_forwards(self):
        before = self.git(self.checkout, "rev-parse", "HEAD")
        latest = self.advance()
        checked = sync.sync_repository(self.checkout, str(self.remote))
        self.assertEqual(checked["status"], "different")
        self.assertEqual(self.git(self.checkout, "rev-parse", "HEAD"), before)
        applied = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertTrue(applied["ok"] and applied["latest"] and applied["changed"])
        self.assertEqual(applied["local_commit"], latest)
        self.assertEqual((self.checkout / "SKILL.md").read_text(), "upstream changed\n")

    def test_dirty_and_untracked_files_are_preserved(self):
        self.advance()
        before = self.git(self.checkout, "rev-parse", "HEAD")
        for name in ("SKILL.md", "local-notes.txt"):
            path = self.checkout / name
            old = path.read_bytes() if path.exists() else None
            path.write_text("local work\n", encoding="utf-8")
            result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
            self.assertEqual(result["status"], "dirty")
            self.assertFalse(result["latest"])
            self.assertEqual(path.read_text(), "local work\n")
            self.assertEqual(self.git(self.checkout, "rev-parse", "HEAD"), before)
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)

    def test_diverged_and_ahead_commits_are_preserved(self):
        local = self.commit(self.checkout, "local.txt", "private work\n")
        result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertEqual(result["status"], "local_commits")
        self.advance()
        result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertEqual(result["status"], "local_commits")
        self.assertEqual(self.git(self.checkout, "rev-parse", "HEAD"), local)
        self.assertEqual((self.checkout / "local.txt").read_text(), "private work\n")

    def test_wrong_remote_and_other_branch_are_not_updated(self):
        result = sync.sync_repository(self.checkout, "https://github.com/other/repo.git", apply=True)
        self.assertEqual(result["status"], "wrong_remote")
        self.git(self.checkout, "checkout", "-b", "feature")
        result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertEqual(result["status"], "wrong_branch")
        self.git(self.checkout, "checkout", "--detach")
        result = sync.sync_repository(self.checkout, str(self.remote), apply=True)
        self.assertEqual(result["status"], "wrong_branch")

    def test_archive_and_nested_path_are_not_treated_as_skill_repo(self):
        plain = self.base / "archive"
        plain.mkdir()
        result = sync.sync_repository(plain, str(self.remote), apply=True)
        self.assertEqual(result["status"], "unmanaged")

    def test_unreachable_remote_is_not_reported_as_latest(self):
        missing = str(self.base / "not-there.git")
        self.git(self.checkout, "remote", "set-url", "origin", missing)
        result = sync.sync_repository(self.checkout, missing, apply=True)
        self.assertFalse(result["ok"] or result["latest"])
        self.assertEqual(result["status"], "git_error")

    def test_github_transport_identity(self):
        expected = sync._identity("https://github.com/TodayJin/STM32_DEV_SKILL.git")
        self.assertEqual(sync._identity("ssh://git@ssh.github.com:443/TodayJin/STM32_DEV_SKILL.git"), expected)
        self.assertEqual(sync._identity("git@github.com:TodayJin/STM32_DEV_SKILL.git"), expected)
        self.assertNotEqual(sync._identity("https://example.invalid/TodayJin/STM32_DEV_SKILL.git"), expected)

    def test_daylink_clone_provides_skill_and_relative_references(self):
        self.commit(self.writer, "skills/daylink-debugger/SKILL.md", "# DayLink\n")
        self.commit(self.writer, "docs/AI-GUIDE.md", "reference\n")
        self.commit(self.writer, "examples/rtt/README.md", "rtt example\n")
        self.git(self.writer, "push", "origin", "main")
        destination = self.base / "daylink-cache"
        stdout = io.StringIO()
        with patch.dict(sync.SOURCES, {"daylink": str(self.remote)}), contextlib.redirect_stdout(stdout):
            code = sync.main(["daylink", "--repo", str(destination), "--apply", "--json"])
        result = json.loads(stdout.getvalue())
        self.assertEqual(code, 0, result)
        self.assertTrue(result["latest"])
        self.assertTrue(result["changed"])
        self.assertEqual(result["status"], "installed")
        self.assertTrue(Path(result["skill"]).is_file())
        self.assertTrue((destination / "docs/AI-GUIDE.md").is_file())
        self.assertTrue((destination / "examples/rtt/README.md").is_file())

    def test_check_only_does_not_install_daylink(self):
        destination = self.base / "not-installed"
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = sync.main(["daylink", "--repo", str(destination), "--json"])
        result = json.loads(stdout.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "not_installed")
        self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
