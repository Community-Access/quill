"""Tests for the owner's feature-lock management tool (pure feed ops)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "manage_feature_locks", _ROOT / "scripts" / "manage_feature_locks.py"
)
assert _spec and _spec.loader
mfl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mfl)

from quill.core.updates import active_feature_locks, parse_update_manifest  # noqa: E402

_URL = "https://github.com/Community-Access/quill/releases/download/latest/x.exe"


def _base_feed() -> dict:
    feed = {"version": "0.9.0", "download_url": _URL, "published_at": "", "notes": ""}
    return mfl.resign(feed)


def test_base_feed_verifies() -> None:
    parse_update_manifest(json.dumps(_base_feed()))  # no advisories, valid signature


def test_add_lock_signs_and_resolves() -> None:
    feed = mfl.add_lock(_base_feed(), "core.glow", reason="crash", max_version="0.9.5")
    manifest = parse_update_manifest(json.dumps(feed))  # signature covers the advisory
    assert active_feature_locks(manifest, "0.9.0") == {"core.glow": "crash"}
    assert active_feature_locks(manifest, "0.9.9") == {}  # past max_version


def test_add_is_idempotent_per_feature() -> None:
    feed = mfl.add_lock(_base_feed(), "core.glow", reason="first")
    feed = mfl.add_lock(feed, "core.glow", reason="second")  # replaces, not duplicates
    assert len(mfl.list_locks(feed)) == 1
    assert mfl.list_locks(feed)[0]["reason"] == "second"


def test_remove_lock_restores_backward_compatible_shape() -> None:
    feed = mfl.add_lock(_base_feed(), "core.glow", reason="crash")
    feed = mfl.remove_lock(feed, "core.glow")
    assert "advisories" not in feed  # no-advisory feed keeps the old signed shape
    parse_update_manifest(json.dumps(feed))  # still verifies


def test_render_locks_is_speakable() -> None:
    assert "No features" in mfl.render_locks(_base_feed())
    feed = mfl.add_lock(_base_feed(), "core.glow", reason="crash", max_version="0.9.5")
    text = mfl.render_locks(feed)
    assert "core.glow" in text and "crash" in text


def test_save_feed_round_trip(tmp_path) -> None:
    path = tmp_path / "feed.json"
    feed = mfl.add_lock(_base_feed(), "core.ai.x", reason="bug")
    mfl.save_feed(path, feed)  # raises if it doesn't verify
    reloaded = mfl.load_feed(path)
    assert mfl.list_locks(reloaded)[0]["feature_id"] == "core.ai.x"


# -- #4704 Row 39: publish commits the feed alone; a bad feed is never written --


class _Runs:
    def __init__(self, staged: str = "") -> None:
        self.calls: list[list[str]] = []
        self.staged = staged

    def __call__(self, args, **_kw):
        from types import SimpleNamespace

        self.calls.append(list(args))
        if args[:3] == ["git", "diff", "--cached"]:
            return SimpleNamespace(returncode=0, stdout=self.staged)
        return SimpleNamespace(returncode=0, stdout="")


def test_publish_refuses_when_other_files_are_staged(tmp_path) -> None:
    feed_path = tmp_path / "feed.json"
    mfl.save_feed(feed_path, _base_feed())
    runs = _Runs(staged="quill/secret_work.py\n")
    assert mfl.publish(feed_path, "msg", run=runs) == 3
    assert not any(call[:2] == ["git", "commit"] for call in runs.calls)


def test_publish_commits_only_the_feed_path(tmp_path) -> None:
    feed_path = tmp_path / "feed.json"
    mfl.save_feed(feed_path, _base_feed())
    runs = _Runs()
    assert mfl.publish(feed_path, "msg", run=runs) == 0
    commit = next(call for call in runs.calls if call[:2] == ["git", "commit"])
    assert commit[-2:] == ["--", str(feed_path)]
    assert runs.calls[-1] == ["git", "push"]


def test_a_feed_that_does_not_verify_is_never_written(tmp_path) -> None:
    feed_path = tmp_path / "feed.json"
    mfl.save_feed(feed_path, _base_feed())
    before = feed_path.read_text(encoding="utf-8")
    broken = dict(_base_feed(), signature="forged")
    with pytest.raises(ValueError):
        mfl.save_feed(feed_path, broken)
    assert feed_path.read_text(encoding="utf-8") == before
