"""Synthetic local Git history: no remote, checkout creation, push, or live API."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from dataclasses import replace

import pytest

from quill.core.github.merge_readiness import Check, Readiness
from quill.core.github.pr_repair_intent import prepare_local_repair, repair_intent_is_current
from quill.core.github.pull_request_watch import FailureOffer, PullWatchTarget

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="Git is not installed")


def _git(root, *args):
    return subprocess.run(
        ["git", "-c", "protocol.allow=never", *args],
        cwd=root,
        text=True,
        check=True,
        capture_output=True,
        env={
            **{k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")},
            "GIT_ALLOW_PROTOCOL": "",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
        },
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "source").resolve()
    root.mkdir()
    _git(root, "init")
    _git(root, "config", "user.name", "Synthetic")
    _git(root, "config", "user.email", "synthetic@example.invalid")
    # Configured identity only: remote data is never contacted.
    _git(root, "remote", "add", "origin", "https://github.com/example/project.git")
    path = root / "a.txt"
    path.write_text("accepted", encoding="utf-8")
    _git(root, "add", "a.txt")
    _git(root, "commit", "-m", "accepted head")
    head = _git(root, "rev-parse", "HEAD")
    path.write_text("later", encoding="utf-8")
    _git(root, "add", "a.txt")
    _git(root, "commit", "-m", "different checkout")
    current = _git(root, "rev-parse", "HEAD")
    path.write_text("uncommitted user work", encoding="utf-8")
    target = PullWatchTarget("synthetic-account", "example/project", 42)
    offer = FailureOffer(target, head, ("unit tests",), ("failed-id",))
    ready = Readiness(
        42,
        head,
        "main",
        checks=(Check("unit tests", "failed", True, "failed-id"),),
        check_head_matches=True,
        checks_complete=True,
        check_rollup_state="FAILURE",
    )
    return root, path, current, offer, ready


class ReadOnlyRunner:
    def __init__(self):
        self.commands = []

    def __call__(self, args, *, cwd, timeout_seconds, env, input=None):
        self.commands.append(tuple(args))
        assert args[:3] == ["git", "-c", "protocol.allow=never"]
        assert env["GIT_ALLOW_PROTOCOL"] == ""
        assert env["GIT_NO_LAZY_FETCH"] == env["GIT_NO_REPLACE_OBJECTS"] == "1"
        assert env["GIT_OPTIONAL_LOCKS"] == "0"
        assert "GIT_DIR" not in env and "GIT_CONFIG_COUNT" not in env
        verb = args[3]
        assert verb in {"rev-parse", "remote", "cat-file", "ls-tree", "branch", "worktree"}
        if verb == "remote":
            assert args[4] == "get-url"
        if verb == "worktree":
            assert args[4:] == ["list", "--porcelain"]
        if verb == "branch":
            assert args[4].startswith("--format=")
        return subprocess.run(
            args,
            cwd=cwd,
            timeout=timeout_seconds,
            env=env,
            input=input,
            text=True,
            capture_output=True,
            check=False,
        )


def _prepare(repo, runner, **kwargs):
    root, _, _, offer, ready = repo
    defaults = {
        "root": root,
        "destination": root.with_name("repair"),
        "explicitly_selected": True,
        "authorized": True,
    }
    defaults.update(kwargs)
    return prepare_local_repair(offer, offer.target, ready, runner, **defaults)


def test_exact_local_older_head_no_checkout_or_index_change(repo, monkeypatch):
    root, path, current, offer, ready = repo
    runner = ReadOnlyRunner()
    before = (root / ".git" / "index").read_bytes()
    # Inherited Git environment must not redirect inspection.
    monkeypatch.setenv("GIT_DIR", str(root / "not-the-repository"))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    intent = _prepare(repo, runner)
    assert intent.head == offer.head and intent.source_head == current
    assert not intent.can_execute and intent.destination == root.with_name("repair")
    assert not intent.destination.exists()
    assert path.read_text(encoding="utf-8") == "uncommitted user work"
    assert (root / ".git" / "index").read_bytes() == before
    assert repair_intent_is_current(
        intent,
        offer,
        offer.target,
        ready,
        runner,
        explicitly_selected=True,
        authorized=True,
    )
    assert runner.commands


def test_stale_target_failed_set_or_consent_refused_before_git(repo):
    root, _, _, offer, ready = repo
    runner = ReadOnlyRunner()
    target = offer.target
    pairs = (
        (replace(target, account="different"), ready, True, True),
        (target, replace(ready, head="a" * 40), True, True),
        (target, replace(ready, checks=(Check("other", "failed", True, "different"),)), True, True),
        (target, ready, False, True),
        (target, ready, True, False),
    )
    for selected, observed, opted_in, authorized in pairs:
        with pytest.raises(ValueError, match="exact watched"):
            prepare_local_repair(
                offer,
                selected,
                observed,
                runner,
                root=root,
                destination=root.with_name("repair"),
                explicitly_selected=opted_in,
                authorized=authorized,
            )
    assert not runner.commands


def test_ref_named_as_missing_oid_and_tag_are_not_the_accepted_commit(repo):
    root, _, current, offer, ready = repo
    runner = ReadOnlyRunner()
    missing = "f" * 40
    _git(root, "branch", missing, current)
    forged = replace(offer, head=missing)
    with pytest.raises(ValueError):
        prepare_local_repair(
            forged,
            forged.target,
            replace(ready, head=missing),
            runner,
            root=root,
            destination=root.with_name("repair"),
            explicitly_selected=True,
            authorized=True,
        )
    _git(root, "tag", "-a", "not-a-commit", "-m", "synthetic", current)
    tag = _git(root, "rev-parse", "not-a-commit")
    forged = replace(offer, head=tag)
    with pytest.raises(ValueError, match="not a local commit"):
        prepare_local_repair(
            forged,
            forged.target,
            replace(ready, head=tag),
            runner,
            root=root,
            destination=root.with_name("repair"),
            explicitly_selected=True,
            authorized=True,
        )


def test_destination_collision_ref_and_effective_remote_rechecked(repo):
    root, _, _, offer, ready = repo
    runner = ReadOnlyRunner()
    intent = _prepare(repo, runner)
    intent.destination.mkdir()
    assert not repair_intent_is_current(
        intent,
        offer,
        offer.target,
        ready,
        runner,
        explicitly_selected=True,
        authorized=True,
    )
    intent.destination.rmdir()
    with pytest.raises(ValueError, match="sibling"):
        _prepare(repo, runner, destination=root / "inside")
    _git(root, "branch", intent.branch, offer.head)
    with pytest.raises(ValueError, match="already exists"):
        _prepare(repo, runner)
    _git(root, "branch", "-D", intent.branch)
    # The raw remote string still names the repository; its actual expansion does not.
    _git(root, "config", "url.https://github.com/other/.insteadOf", "https://github.com/example/")
    with pytest.raises(ValueError, match="does not match"):
        _prepare(repo, runner)


def test_removed_blob_refuses_without_fetch(repo):
    root, _, _, offer, _ = repo
    blob = _git(root, "rev-parse", offer.head + ":a.txt")
    loose = root / ".git" / "objects" / blob[:2] / blob[2:]
    assert loose.is_file()
    loose.chmod(loose.stat().st_mode | stat.S_IWRITE)  # Git marks loose objects read-only.
    loose.unlink()  # synthetic repo only: prove missing object is not fetched.
    runner = ReadOnlyRunner()
    with pytest.raises(ValueError, match="not available locally"):
        _prepare(repo, runner)


def test_source_head_change_invalidates_reviewed_intent(repo):
    root, _, _, offer, ready = repo
    runner = ReadOnlyRunner()
    intent = _prepare(repo, runner)
    _git(root, "commit", "--allow-empty", "-m", "new synthetic head")
    assert not repair_intent_is_current(
        intent,
        offer,
        offer.target,
        ready,
        runner,
        explicitly_selected=True,
        authorized=True,
    )


def test_link_destination_is_refused(repo):
    root, _, _, _, _ = repo
    target = root.with_name("linked")
    try:
        target.symlink_to(root, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("This test host cannot create a symbolic link")
    with pytest.raises(ValueError, match="sibling"):
        _prepare(repo, ReadOnlyRunner(), destination=target)
