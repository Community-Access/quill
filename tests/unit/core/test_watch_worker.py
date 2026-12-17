"""Tests for the watch worker that drains the queue (WATCH-3, WATCH-7)."""

from __future__ import annotations

from pathlib import Path

from quill.core.watch_actions import (
    MoveAction,
    OpenAction,
    UnavailableAction,
    WatchActionRegistry,
)
from quill.core.watch_profiles import POST_DELETE, POST_LEAVE, POST_MOVE, WatchProfile
from quill.core.watch_queue import STATE_DONE, STATE_FAILED, STATE_SKIPPED, WatchQueue
from quill.core.watch_worker import WatchWorker


def _registry(on_open=None) -> WatchActionRegistry:
    registry = WatchActionRegistry()
    registry.register(OpenAction(on_open=on_open or (lambda _p: None)))
    registry.register(MoveAction())
    return registry


def _worker(queue: WatchQueue, registry: WatchActionRegistry, profiles: dict[str, WatchProfile]):
    return WatchWorker(
        queue=queue,
        registry=registry,
        profile_lookup=profiles.get,
    )


def test_drain_open_action_marks_done(tmp_path: Path) -> None:
    opened: list[Path] = []
    queue = WatchQueue()
    registry = _registry(on_open=opened.append)
    profile = WatchProfile(profile_id="p1", action_id="open", post_action=POST_LEAVE).normalized()
    worker = _worker(queue, registry, {"p1": profile})

    source = tmp_path / "doc.txt"
    source.write_text("hi", encoding="utf-8")
    item = queue.enqueue(source, "p1", "open")
    assert item is not None

    assert worker.drain_once() is True
    assert queue.get(item.item_id).state == STATE_DONE
    assert opened == [source]
    assert source.exists()  # leave in place


def test_drain_missing_profile_is_skipped(tmp_path: Path) -> None:
    queue = WatchQueue()
    registry = _registry()
    worker = _worker(queue, registry, {})  # no profiles
    item = queue.enqueue(tmp_path / "a.txt", "ghost", "open")
    assert item is not None
    assert worker.drain_once() is True
    assert queue.get(item.item_id).state == STATE_SKIPPED


def test_drain_unavailable_action_is_skipped(tmp_path: Path) -> None:
    queue = WatchQueue()
    registry = WatchActionRegistry(feature_enabled=lambda _f: False)
    registry.register(
        UnavailableAction(
            action_id="glow", label="GLOW", required_feature_id="future.glow", reason="nope"
        )
    )
    profile = WatchProfile(profile_id="p1", action_id="glow").normalized()
    worker = _worker(queue, registry, {"p1": profile})
    item = queue.enqueue(tmp_path / "a.txt", "p1", "glow")
    assert item is not None
    assert worker.drain_once() is True
    assert queue.get(item.item_id).state == STATE_SKIPPED


def test_drain_failed_action_marks_failed_after_retries(tmp_path: Path) -> None:
    queue = WatchQueue(max_attempts=1)
    registry = WatchActionRegistry()
    # MoveAction with no destination fails validation -> failed outcome.
    registry.register(MoveAction())
    profile = WatchProfile(
        profile_id="p1", action_id="move", action_options={"destination": ""}
    ).normalized()
    worker = _worker(queue, registry, {"p1": profile})
    item = queue.enqueue(tmp_path / "a.txt", "p1", "move")
    assert item is not None
    worker.drain_once()
    assert queue.get(item.item_id).state == STATE_FAILED


def test_post_action_delete_removes_source(tmp_path: Path) -> None:
    queue = WatchQueue()
    registry = _registry()
    profile = WatchProfile(profile_id="p1", action_id="open", post_action=POST_DELETE).normalized()
    worker = _worker(queue, registry, {"p1": profile})
    source = tmp_path / "doc.txt"
    source.write_text("hi", encoding="utf-8")
    item = queue.enqueue(source, "p1", "open")
    assert item is not None
    worker.drain_once()
    assert queue.get(item.item_id).state == STATE_DONE
    assert not source.exists()


def test_post_action_move_relocates_source(tmp_path: Path) -> None:
    dest = tmp_path / "processed"
    dest.mkdir()
    queue = WatchQueue()
    registry = _registry()
    profile = WatchProfile(
        profile_id="p1",
        action_id="open",
        post_action=POST_MOVE,
        post_action_destination=str(dest),
    ).normalized()
    worker = _worker(queue, registry, {"p1": profile})
    source = tmp_path / "doc.txt"
    source.write_text("hi", encoding="utf-8")
    item = queue.enqueue(source, "p1", "open")
    assert item is not None
    worker.drain_once()
    done = queue.get(item.item_id)
    assert done.state == STATE_DONE
    assert not source.exists()
    assert (dest / "doc.txt").exists()
    assert done.result_path == str(dest / "doc.txt")


def test_drain_once_returns_false_when_empty() -> None:
    queue = WatchQueue()
    worker = _worker(queue, _registry(), {})
    assert worker.drain_once() is False


def test_move_action_then_leave_post_action(tmp_path: Path) -> None:
    # The action itself moves the file; post-action LEAVE must not error.
    out = tmp_path / "out"
    out.mkdir()
    queue = WatchQueue()
    registry = _registry()
    profile = WatchProfile(
        profile_id="p1",
        action_id="move",
        action_options={"destination": str(out)},
        post_action=POST_LEAVE,
    ).normalized()
    worker = _worker(queue, registry, {"p1": profile})
    source = tmp_path / "doc.txt"
    source.write_text("hi", encoding="utf-8")
    item = queue.enqueue(source, "p1", "move")
    assert item is not None
    worker.drain_once()
    assert queue.get(item.item_id).state == STATE_DONE
    assert (out / "doc.txt").exists()


def test_start_stop_lifecycle() -> None:
    queue = WatchQueue()
    worker = _worker(queue, _registry(), {})
    assert worker.start() is True
    assert worker.is_running is True
    assert worker.start() is False  # already running
    worker.stop()
    assert worker.is_running is False


class _SidecarAction:
    """Writes ``<stem>.summarize.md`` beside its source, as the AI watch action does."""

    action_id = "sidecar"
    label = "Sidecar"
    required_feature_id = ""
    requires_consent = False

    def __init__(self) -> None:
        self.runs: list[Path] = []

    def describe(self) -> str:
        return "writes a sidecar"

    def preview(self, item, options) -> str:
        return "writes a sidecar"

    def validate(self, options) -> list[str]:
        return []

    def run(self, item, options):
        from quill.core.watch_actions import WatchActionOutcome

        self.runs.append(item.source_path)
        target = item.source_path.with_name(f"{item.source_path.stem}.summarize.md")
        target.write_text("summary", encoding="utf-8")
        return WatchActionOutcome.done("written", result_path=target)


def test_output_written_into_the_watched_folder_is_not_queued_again(tmp_path: Path) -> None:
    """#3794: an AI/convert result beside its source must not become a new queue item."""
    from quill.core.watch_profiles import iter_matching_files

    action = _SidecarAction()
    registry = WatchActionRegistry()
    registry.register(action)
    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(tmp_path),
        suffixes=[".md", ".txt"],
        action_id="sidecar",
        post_action=POST_LEAVE,
        min_age_seconds=0,
    ).normalized()
    queue = WatchQueue()
    worker = _worker(queue, registry, {"p1": profile})

    source = tmp_path / "note.txt"
    source.write_text("body", encoding="utf-8")
    assert queue.enqueue(source, "p1", "sidecar") is not None
    assert worker.drain_once() is True

    output = tmp_path / "note.summarize.md"
    assert output.exists()
    # Neither the queue (already claimed) nor the folder scan offers it again.
    assert queue.enqueue(output, "p1", "sidecar") is None
    assert output not in list(iter_matching_files(profile, now=1e12))
    assert worker.drain_once() is False
    assert action.runs == [source]


def _poll(queue: WatchQueue, profile: WatchProfile) -> int:
    """One scan of *profile*'s folder, as the poller does; returns how many were queued."""
    from quill.core.watch_profiles import iter_matching_files

    return sum(
        1
        for path in iter_matching_files(profile, now=1e12)
        if queue.enqueue(path, profile.profile_id, profile.action_id) is not None
    )


def test_post_action_move_into_a_subfolder_is_not_processed_again(tmp_path: Path) -> None:
    """#3117 (a): Inbox watched with subfolders, processed files moved to Inbox\\Done."""
    inbox = tmp_path / "Inbox"
    done_dir = inbox / "Done"
    done_dir.mkdir(parents=True)
    runs: list[Path] = []
    store = tmp_path / "queue.json"
    queue = WatchQueue(storage_path=store)
    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(inbox),
        include_subfolders=True,
        suffixes=[".pdf"],
        action_id="open",
        post_action=POST_MOVE,
        post_action_destination=str(done_dir),
        min_age_seconds=0,
    ).normalized()
    worker = _worker(queue, _registry(on_open=runs.append), {"p1": profile})
    (inbox / "x.pdf").write_bytes(b"%PDF")

    assert _poll(queue, profile) == 1
    assert worker.drain_once() is True
    assert (done_dir / "x.pdf").exists()
    for _ in range(3):
        assert _poll(queue, profile) == 0
        assert worker.drain_once() is False
    # Nor after a restart.
    assert _poll(WatchQueue(storage_path=store), profile) == 0
    assert len(runs) == 1
    assert sorted(p.name for p in done_dir.iterdir()) == ["x.pdf"]


def test_post_action_move_target_is_claimed_even_if_scanned(tmp_path: Path) -> None:
    """#3117 (a): the moved file is recorded as QUILL's own, not a new arrival."""
    inbox = tmp_path / "Inbox"
    done_dir = inbox / "Done"
    done_dir.mkdir(parents=True)
    queue = WatchQueue()
    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(inbox),
        include_subfolders=True,
        suffixes=[".pdf"],
        action_id="open",
        post_action=POST_MOVE,
        post_action_destination=str(done_dir),
        min_age_seconds=0,
    ).normalized()
    worker = _worker(queue, _registry(), {"p1": profile})
    source = inbox / "x.pdf"
    source.write_bytes(b"%PDF")
    assert queue.enqueue(source, "p1", "open") is not None
    assert worker.drain_once() is True
    assert queue.enqueue(done_dir / "x.pdf", "p1", "open") is None


def test_copy_destination_inside_the_watched_folder_does_not_copy_forever(
    tmp_path: Path,
) -> None:
    """#3117 (b): a Copy whose destination is the watched folder itself."""
    from quill.core.watch_actions import CopyAction

    inbox = tmp_path / "Inbox"
    inbox.mkdir()
    registry = WatchActionRegistry()
    registry.register(CopyAction())
    store = tmp_path / "queue.json"
    queue = WatchQueue(storage_path=store)
    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(inbox),
        suffixes=[".txt"],
        action_id="copy",
        action_options={"destination": str(inbox)},
        post_action=POST_LEAVE,
        min_age_seconds=0,
    ).normalized()
    worker = _worker(queue, registry, {"p1": profile})
    (inbox / "a.txt").write_text("body", encoding="utf-8")

    assert _poll(queue, profile) == 1
    assert worker.drain_once() is True
    for _ in range(3):
        assert _poll(queue, profile) == 0
        assert worker.drain_once() is False
    assert _poll(WatchQueue(storage_path=store), profile) == 0
    assert sorted(p.name for p in inbox.iterdir()) == ["a (2).txt", "a.txt"]


def test_copy_destination_in_a_subfolder_is_never_scanned(tmp_path: Path) -> None:
    """#3117 (b): copies into a watched subfolder are QUILL's output, not new arrivals."""
    from quill.core.watch_profiles import iter_matching_files

    inbox = tmp_path / "Inbox"
    copies = inbox / "Copies"
    copies.mkdir(parents=True)
    (copies / "old.txt").write_text("x", encoding="utf-8")
    (inbox / "new.txt").write_text("x", encoding="utf-8")
    profile = WatchProfile(
        profile_id="p1",
        folder_path=str(inbox),
        include_subfolders=True,
        suffixes=[".txt"],
        action_id="copy",
        action_options={"destination": str(copies)},
        min_age_seconds=0,
    ).normalized()
    assert [p.name for p in iter_matching_files(profile, now=1e12)] == ["new.txt"]
