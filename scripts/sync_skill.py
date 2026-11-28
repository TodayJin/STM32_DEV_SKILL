#!/usr/bin/env python3
"""Check/update stm32-dev or fetch the current DayLink skill; standard library only.

No board access. Updates only clean default-branch checkouts by fast-forward.
"""

import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
import uuid


SOURCES = {
    "self": "https://github.com/TodayJin/STM32_DEV_SKILL.git",
    "daylink": "https://github.com/TodayJin/DAY-LINK.git",
}
DAYLINK_PATHS = [
    "/*.md", "/skills/daylink-debugger/", "/docs/*.md",
    "/examples/rtt/", "/host/README.md",
]


class SyncError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _git(repo, *args, timeout=45):
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "Never"
    env.setdefault("GIT_SSH_COMMAND", "ssh -oBatchMode=yes -oConnectTimeout=10")
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True,
            text=True, encoding="utf-8", errors="replace", env=env, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SyncError("unavailable", "Git unavailable or timed out; latest revision unverified.") from exc
    if result.returncode:
        # Credentials may be embedded in an existing remote URL; do not echo them.
        detail = re.sub(r"(https?://)[^\s/@]+@", r"\1[redacted]@", result.stderr.strip())
        raise SyncError("git_error", detail or "Git command failed.")
    return result.stdout.strip()


def _identity(url):
    """Canonicalize the GitHub HTTPS/SCP/SSH forms used by these two repositories."""
    if url.startswith("git@") and ":" in url and "://" not in url:
        host, path = url[4:].split(":", 1)
    elif "://" in url:
        parsed = urlsplit(url)
        host, path = parsed.hostname or "", parsed.path
    else:
        # Used by local-repository integration tests; not exposed as a CLI source.
        return str(Path(url).resolve())
    host = host.lower()
    if host == "ssh.github.com":
        host = "github.com"
    path = path.strip("/").removesuffix(".git")
    return "%s/%s" % (host, path.lower())


def _clean(repo):
    return not _git(repo, "status", "--porcelain", "--untracked-files=normal")


def _same_checkout(repo, branch, revision):
    return (_git(repo, "branch", "--show-current") == branch
            and _git(repo, "rev-parse", "HEAD") == revision and _clean(repo))


def sync_repository(repo, expected_url, apply=False):
    """Return a verifiable result, preserving local edits and published history."""
    repo = Path(repo).resolve()
    result = {"repo": str(repo), "ok": False, "latest": False, "changed": False}
    fetch_ref = None
    try:
        if not (repo / ".git").exists():
            raise SyncError("unmanaged", "No Git metadata at this skill root; cannot verify/update an archive in place.")
        root = Path(_git(repo, "rev-parse", "--show-toplevel")).resolve()
        if root != repo:
            raise SyncError("wrong_root", "Refusing to update a containing/unrelated repository.")
        remote = _git(repo, "remote", "get-url", "origin")
        if _identity(remote) != _identity(expected_url):
            raise SyncError("wrong_remote", "origin does not match the expected skill repository.")
        result["local_commit"] = _git(repo, "rev-parse", "HEAD")
        branch = _git(repo, "branch", "--show-current")
        listing = _git(repo, "ls-remote", "--symref", "origin", "HEAD", timeout=25)
        default = re.search(r"^ref: refs/heads/(\S+)\s+HEAD$", listing, re.M)
        revision = re.search(r"^([0-9a-f]{40,64})\s+HEAD$", listing, re.M)
        if not default or not revision:
            raise SyncError("unavailable", "Remote default branch/revision could not be verified.")
        result.update(branch=branch, remote_branch=default[1], remote_commit=revision[1])
        if not _clean(repo):
            raise SyncError("dirty", "Local edits/untracked files present; preserve them before updating.")
        if branch != default[1]:
            raise SyncError("wrong_branch", "Checkout is detached or not on the remote default branch; no automatic switch.")
        if not _same_checkout(repo, branch, result["local_commit"]):
            raise SyncError("changed_during_check", "Checkout changed during the check; retry after reviewing it.")
        if result["local_commit"] == revision[1]:
            result.update(ok=True, latest=True, status="up_to_date")
            return result
        if not apply:
            result.update(ok=True, status="different", message="Revisions differ; --apply checks ancestry before any update.")
            return result
        # FETCH_HEAD is shared with unrelated fetches in this repository.
        fetch_ref = "refs/stm32-dev-sync/" + uuid.uuid4().hex
        _git(repo, "fetch", "--no-tags", "--no-write-fetch-head", "origin",
             "refs/heads/%s:%s" % (default[1], fetch_ref))
        fetched = _git(repo, "rev-parse", fetch_ref)
        result["remote_commit"] = fetched
        # The remote may advance between ls-remote and fetch; use the fetched revision.
        if not _same_checkout(repo, branch, result["local_commit"]):
            raise SyncError("changed_during_check", "Checkout changed during the check; retry after reviewing it.")
        counts = _git(repo, "rev-list", "--left-right", "--count", "HEAD..." + fetched).split()
        ahead, behind = map(int, counts)
        result.update(ahead=ahead, behind=behind)
        if ahead:
            raise SyncError("local_commits", "Local commits are ahead/diverged; no reset, rebase or forced update performed.")
        if not _same_checkout(repo, branch, result["local_commit"]):
            raise SyncError("changed_during_check", "Checkout changed before update; retry after reviewing it.")
        if behind:
            _git(repo, "merge", "--ff-only", "--no-overwrite-ignore", fetched)
            result["changed"] = True
        result["local_commit"] = _git(repo, "rev-parse", "HEAD")
        result["branch"] = _git(repo, "branch", "--show-current")
        if result["branch"] != branch or result["local_commit"] != fetched or not _clean(repo):
            raise SyncError("verification_failed", "Checkout does not match the fetched clean revision.")
        result.update(ok=True, latest=True, status="updated" if behind else "up_to_date")
    except SyncError as exc:
        result.update(status=exc.status, message=str(exc))
        if result.get("local_commit"):
            with contextlib.suppress(SyncError):
                result["local_commit"] = _git(repo, "rev-parse", "HEAD")
                result["branch"] = _git(repo, "branch", "--show-current")
    finally:
        if fetch_ref:
            with contextlib.suppress(SyncError):
                _git(repo, "update-ref", "-d", fetch_ref)
    return result


def _install_daylink(repo, url):
    """Publish a complete cache only after clone and sparse checkout succeed."""
    repo.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".daylink-install-", dir=repo.parent) as temporary:
        staging_root = Path(temporary).resolve()
        if staging_root.parent != repo.parent:
            raise SyncError("wrong_root", "Staging directory escaped the requested cache parent.")
        staged = staging_root / "checkout"
        _git(staging_root, "clone", "--filter=blob:none", "--sparse", url, str(staged), timeout=55)
        _git(staged, "sparse-checkout", "set", "--no-cone", *DAYLINK_PATHS)
        if not (staged / "skills/daylink-debugger/SKILL.md").is_file():
            raise SyncError("missing_skill", "Upstream checkout lacks the DayLink skill entrypoint.")
        if repo.exists():
            raise SyncError("changed_during_check", "Cache destination appeared during installation; it was preserved.")
        # Both paths are within the explicitly requested cache parent.
        staged.rename(repo)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("--repo", type=Path, help="Existing skill root, or DayLink cache directory to create")
    parser.add_argument("--apply", action="store_true", help="Clone DayLink if missing; fast-forward clean checkouts")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.source == "daylink" and args.repo is None:
        parser.error("daylink requires --repo <cache-directory>")
    repo = (args.repo or Path(__file__).resolve().parents[1]).resolve()
    result = None
    cloned = False
    if not shutil.which("git"):
        result = {"ok": False, "latest": False, "changed": False, "status": "missing_git"}
    elif args.source == "daylink" and not repo.exists():
        if not args.apply:
            result = {"ok": True, "latest": False, "changed": False, "status": "not_installed", "repo": str(repo)}
        else:
            try:
                _install_daylink(repo, SOURCES[args.source])
                cloned = True
            except (SyncError, OSError) as exc:
                result = {"ok": False, "latest": False, "changed": False,
                          "status": getattr(exc, "status", "unavailable"), "message": str(exc)}
    if result is None:
        result = sync_repository(repo, SOURCES[args.source], args.apply)
        if cloned:
            result["changed"] = True
            if result["ok"]:
                result["status"] = "installed"
    if args.source == "daylink" and result.get("latest"):
        skill = repo / "skills" / "daylink-debugger" / "SKILL.md"
        if skill.is_file():
            result["skill"] = str(skill)
        else:
            result.update(ok=False, latest=False, status="missing_skill",
                          message="Current checkout lacks skills/daylink-debugger/SKILL.md; check sparse checkout settings.")
    result["source"] = args.source
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for key, value in result.items():
            print("%s: %s" % (key, value))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
