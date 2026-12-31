"""Tests for the podcast download queue: chunked/resumable transfer and the
two independent pause controls -- no real network calls."""

from __future__ import annotations

import threading
import time
import urllib.error
from pathlib import Path

import pytest

import quill.core.podcasts.download_queue as download_queue
from quill.core.podcasts import feed_auth
from quill.core.podcasts.download_queue import (
    DownloadError,
    PodcastDownloadQueue,
    _fetch_chunked,
)


class _FakeResponse:
    def __init__(
        self, chunks: list[bytes], *, status: int = 200, content_length: int | None = None
    ) -> None:
        self._chunks = list(chunks)
        self.status = status
        self.headers = {"Content-Length": str(content_length)} if content_length is not None else {}

    def read(self, _n: int = -1) -> bytes:
        if self._chunks:
            return self._chunks.pop(0)
        return b""

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_cancel_show_cancels_every_item_identity_but_preserves_other_subscriptions(
    tmp_path: Path,
) -> None:
    queue = PodcastDownloadQueue()
    try:
        queue.pause_all()
        for item_id, show_id in (
            ("episode", "one"),
            ("one:second", "one"),
            ("other:episode", "other"),
        ):
            queue.enqueue(
                item_id,
                show_id=show_id,
                episode_guid="episode",
                url="https://example.invalid/audio.mp3",
                destination=tmp_path / f"{show_id}-{item_id.replace(':', '-')}.mp3",
            )

        assert queue.cancel_show("one") == 2
        assert queue.get("episode").status == "cancelled"
        assert queue.get("one:second").status == "cancelled"
        assert queue.get("other:episode").status == "queued"
        assert queue.cancel_show("one") == 0
    finally:
        queue.shutdown()


# -- _fetch_chunked (pure-ish, one mocked egress site) ----------------------


def test_fetch_chunked_refuses_single_label_host(tmp_path: Path) -> None:
    with pytest.raises(download_queue.DownloadRefusedError):
        _fetch_chunked(
            "http://x/e.mp3",
            tmp_path / "e.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda _w, _t: None,
        )


def test_fetch_chunked_downloads_full_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse([b"hello ", b"world"], content_length=11),
    )
    dest = tmp_path / "ep.mp3"
    progress_calls: list[tuple[int, int]] = []
    status = _fetch_chunked(
        "https://x/e.mp3",
        dest,
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda w, t: progress_calls.append((w, t)),
    )
    assert status == "completed"
    assert dest.read_bytes() == b"hello world"
    assert progress_calls[-1] == (11, 11)


def test_fetch_chunked_cancel_event_preempts_before_any_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", lambda *a, **k: _FakeResponse([b"data"]))
    dest = tmp_path / "e.mp3"
    cancel_event = threading.Event()
    cancel_event.set()
    status = _fetch_chunked(
        "https://x/e.mp3",
        dest,
        pause_event=threading.Event(),
        cancel_event=cancel_event,
        on_progress=lambda _w, _t: None,
    )
    assert status == "cancelled"
    assert not dest.exists()  # nothing is ever written to the final name early
    assert dest.with_name("e.mp3.part").read_bytes() == b""


def test_fetch_chunked_pause_mid_transfer_stops_before_next_chunk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse([b"chunk1", b"chunk2"]),
    )
    dest = tmp_path / "e.mp3"
    pause_event = threading.Event()

    def on_progress(_written: int, _total: int) -> None:
        pause_event.set()  # simulate the user pausing right as the first chunk lands

    status = _fetch_chunked(
        "https://x/e.mp3",
        dest,
        pause_event=pause_event,
        cancel_event=threading.Event(),
        on_progress=on_progress,
    )
    assert status == "paused"
    assert not dest.exists()
    assert dest.with_name("e.mp3.part").read_bytes() == b"chunk1"


def test_fetch_chunked_resumes_from_partial_file_with_range_header(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    dest.with_name("e.mp3.part").write_bytes(b"chunk1")
    dest.with_name("e.mp3.part.meta").write_text('"etag-1"', encoding="utf-8")
    captured_headers: dict[str, str] = {}

    def fake_urlopen(request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        assert enclosure
        captured_headers.update(dict(request.headers))  # type: ignore[attr-defined]
        return _FakeResponse([b"chunk2"], status=206, content_length=6)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", fake_urlopen)
    status = _fetch_chunked(
        "https://x/e.mp3",
        dest,
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _w, _t: None,
    )
    assert status == "completed"
    assert dest.read_bytes() == b"chunk1chunk2"
    assert "Range" in captured_headers
    assert captured_headers["If-range"] == '"etag-1"'
    assert not dest.with_name("e.mp3.part").exists()


def test_fetch_chunked_raises_on_network_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def always_fail(*_a: object, **_k: object) -> None:
        raise OSError("connection refused")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", always_fail)
    with pytest.raises(DownloadError):
        _fetch_chunked(
            "https://x/e.mp3",
            tmp_path / "e.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda _w, _t: None,
        )


# -- PodcastDownloadQueue (integration: real worker thread, mocked egress) -


def test_enqueue_downloads_and_completes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse([b"hello world"], content_length=11),
    )
    completed = threading.Event()
    completed_items: list[object] = []
    queue = PodcastDownloadQueue(
        on_completed=lambda item: (completed_items.append(item), completed.set())
    )
    try:
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        assert completed.wait(timeout=5)
        assert dest.read_bytes() == b"hello world"
        item = queue.get("item1")
        assert item is not None and item.status == "completed"
    finally:
        queue.shutdown()


def test_pause_all_blocks_new_start_until_resume_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse([b"hello"], content_length=5),
    )
    completed = threading.Event()
    queue = PodcastDownloadQueue(on_completed=lambda _item: completed.set())
    try:
        queue.pause_all()
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        time.sleep(0.3)
        item = queue.get("item1")
        assert item is not None and item.status == "queued"  # never started

        queue.resume_all()
        assert completed.wait(timeout=5)
        item = queue.get("item1")
        assert item is not None and item.status == "completed"
    finally:
        queue.shutdown()


def test_pause_item_then_resume_item_completes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse([b"hello"], content_length=5),
    )
    completed = threading.Event()
    queue = PodcastDownloadQueue(on_completed=lambda _item: completed.set())
    try:
        queue.pause_all()  # keep the worker from racing the assertions below
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )

        assert queue.pause_item("item1") is True
        item = queue.get("item1")
        assert item is not None and item.status == "paused"

        assert queue.resume_item("item1") is True
        item = queue.get("item1")
        assert item is not None and item.status == "queued"

        queue.resume_all()
        assert completed.wait(timeout=5)
    finally:
        queue.shutdown()


def test_cancel_item_marks_cancelled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", lambda *a, **k: _FakeResponse([b"hello"]))
    queue = PodcastDownloadQueue()
    try:
        queue.pause_all()
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        assert queue.cancel_item("item1") is True
        item = queue.get("item1")
        assert item is not None and item.status == "cancelled"
    finally:
        queue.shutdown()


def test_pause_item_unknown_id_returns_false() -> None:
    queue = PodcastDownloadQueue()
    try:
        assert queue.pause_item("missing") is False
        assert queue.resume_item("missing") is False
        assert queue.cancel_item("missing") is False
    finally:
        queue.shutdown()


def test_active_count_reflects_downloading_items(tmp_path: Path) -> None:
    queue = PodcastDownloadQueue()
    try:
        assert queue.active_count() == 0
    finally:
        queue.shutdown()


# -- reconnect on a dropped connection ---------------------------------------


def test_reconnect_retries_and_completes_after_a_dropped_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = {"n": 0}

    def flaky_urlopen(*_a: object, **_k: object) -> _FakeResponse:
        calls["n"] += 1
        if calls["n"] == 1:
            raise download_queue.urllib.error.URLError("connection dropped")
        return _FakeResponse([b"hello world"], content_length=11)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", flaky_urlopen)
    completed = threading.Event()
    reconnects: list[tuple[int, int]] = []
    queue = PodcastDownloadQueue(
        on_completed=lambda _item: completed.set(),
        on_reconnect=lambda _item, attempt, max_attempts: reconnects.append((
            attempt,
            max_attempts,
        )),
        reconnect_wait_seconds=0.05,
    )
    try:
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        assert completed.wait(timeout=5)
        item = queue.get("item1")
        assert item is not None
        assert item.status == "completed"
        assert item.reconnect_attempts == 1
        assert reconnects == [(1, 5)]
        assert calls["n"] == 2
    finally:
        queue.shutdown()


def test_reconnect_disabled_fails_immediately_on_a_dropped_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def always_fails(*_a: object, **_k: object) -> _FakeResponse:
        raise download_queue.urllib.error.URLError("connection dropped")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", always_fails)
    failed = threading.Event()
    queue = PodcastDownloadQueue(
        on_status_changed=lambda item: failed.set() if item.status == "failed" else None,
        reconnect_enabled=False,
        reconnect_wait_seconds=0.05,
    )
    try:
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        assert failed.wait(timeout=5)
        item = queue.get("item1")
        assert item is not None
        assert item.status == "failed"
        assert item.reconnect_attempts == 0
    finally:
        queue.shutdown()


def test_reconnect_gives_up_after_max_attempts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def always_fails(*_a: object, **_k: object) -> _FakeResponse:
        raise download_queue.urllib.error.URLError("connection dropped")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", always_fails)
    failed = threading.Event()
    queue = PodcastDownloadQueue(
        on_status_changed=lambda item: failed.set() if item.status == "failed" else None,
        reconnect_max_attempts=2,
        reconnect_wait_seconds=0.02,
    )
    try:
        dest = tmp_path / "ep.mp3"
        queue.enqueue(
            "item1", show_id="s1", episode_guid="g1", url="https://x/e.mp3", destination=dest
        )
        assert failed.wait(timeout=5)
        item = queue.get("item1")
        assert item is not None
        assert item.status == "failed"
        assert item.reconnect_attempts == 2
    finally:
        queue.shutdown()


def test_set_reconnect_settings_updates_live() -> None:
    queue = PodcastDownloadQueue(reconnect_enabled=True, reconnect_max_attempts=5)
    try:
        queue.set_reconnect_settings(enabled=False, max_attempts=1, wait_seconds=2.0)
        assert queue._reconnect_enabled is False
        assert queue._reconnect_max_attempts == 1
        assert queue._reconnect_wait_seconds == 2.0
    finally:
        queue.shutdown()


def test_fetch_chunked_sends_auth_header_when_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, str] = {}

    def _fake_urlopen(request: object, **_k: object) -> _FakeResponse:
        captured["auth"] = dict(request.headers).get("Authorization", "MISSING")
        return _FakeResponse([b"ok"], content_length=2)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", _fake_urlopen)
    status = _fetch_chunked(
        "https://feeds.example.com/e.mp3",
        tmp_path / "e.mp3",
        auth_header="Basic abc123",
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _w, _t: None,
    )
    assert status == "completed"
    assert captured["auth"] == "Basic abc123"


def test_fetch_chunked_sends_no_auth_header_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, str] = {}

    def _fake_urlopen(request: object, **_k: object) -> _FakeResponse:
        captured["auth"] = dict(request.headers).get("Authorization", "MISSING")
        return _FakeResponse([], content_length=0)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", _fake_urlopen)
    _fetch_chunked(
        "https://feeds.example.com/e.mp3",
        tmp_path / "e.mp3",
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _w, _t: None,
    )
    assert captured["auth"] == "MISSING"


def test_enqueue_carries_auth_header_to_the_transfer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, str] = {}

    def _fake_urlopen(request: object, **_k: object) -> _FakeResponse:
        captured["auth"] = dict(request.headers).get("Authorization", "MISSING")
        return _FakeResponse([b"ok"], content_length=2)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", _fake_urlopen)
    queue = PodcastDownloadQueue()
    item = queue.enqueue(
        "i1",
        show_id="s1",
        episode_guid="g1",
        url="https://feeds.example.com/e.mp3",
        destination=tmp_path / "e.mp3",
        auth_header="Basic zzz",
    )
    deadline = time.time() + 5
    while item.status not in ("completed", "failed") and time.time() < deadline:
        time.sleep(0.02)
    queue.shutdown()
    assert item.status == "completed"
    assert captured["auth"] == "Basic zzz"


class _DiskFullResponse(_FakeResponse):
    pass


def test_a_full_disk_is_named_and_never_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Jessica Dail, 2026-11-18: a BrailleNote with a full disk heard
    "Download connection dropped; reconnecting" five times."""
    import errno as errno_module

    monkeypatch.setattr(
        feed_auth, "urlopen_auth_safe", lambda *a, **k: _FakeResponse([b"x" * 10, b"y"])
    )
    real_open = open

    class _FullHandle:
        def __init__(self, handle: object) -> None:
            self._handle = handle

        def write(self, _data: bytes) -> int:
            raise OSError(errno_module.ENOSPC, "No space left on device")

        def __enter__(self) -> _FullHandle:
            return self

        def __exit__(self, *args: object) -> None:
            self._handle.close()  # type: ignore[attr-defined]

    def fake_open(path: object, mode: str = "r", *a: object, **k: object) -> object:
        handle = real_open(path, mode, *a, **k)  # type: ignore[call-overload]
        return _FullHandle(handle) if "b" in mode and str(path).endswith(".mp3.part") else handle

    monkeypatch.setattr("builtins.open", fake_open)
    reconnects: list[int] = []
    failed = threading.Event()
    queue = PodcastDownloadQueue(
        on_status_changed=lambda item: failed.set() if item.status == "failed" else None,
        on_reconnect=lambda _i, attempt, _m: reconnects.append(attempt),
        reconnect_wait_seconds=0.05,
    )
    try:
        queue.enqueue(
            "item1",
            show_id="s1",
            episode_guid="g1",
            url="https://x/e.mp3",
            destination=tmp_path / "ep.mp3",
        )
        assert failed.wait(timeout=5)
        item = queue.get("item1")
        assert item is not None
        assert item.error_kind == "disk"
        assert "] The disk is full" in item.error_message
        assert "connection" not in item.error_message
        assert reconnects == []
    finally:
        queue.shutdown()


def test_a_refusal_is_named_and_never_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def not_found(*_a: object, **_k: object) -> _FakeResponse:
        raise download_queue.urllib.error.HTTPError("https://x/e.mp3", 404, "Not Found", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", not_found)
    with pytest.raises(
        download_queue.DownloadRefusedError,
        match=r"no longer on the publisher's server \(HTTP 404\)",
    ):
        _fetch_chunked(
            "https://x/e.mp3",
            tmp_path / "ep.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_a: None,
        )


def test_a_busy_server_is_still_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def busy(*_a: object, **_k: object) -> _FakeResponse:
        raise download_queue.urllib.error.HTTPError("https://x/e.mp3", 503, "Busy", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", busy)
    with pytest.raises(DownloadError) as caught:
        _fetch_chunked(
            "https://x/e.mp3",
            tmp_path / "ep.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_a: None,
        )
    assert caught.value.kind == "network"


def test_a_dropped_connection_is_logged_with_what_a_report_needs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def drop(*_a: object, **_k: object) -> _FakeResponse:
        raise download_queue.urllib.error.URLError("reset by peer")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", drop)
    with caplog.at_level("WARNING"), pytest.raises(DownloadError, match="dropped: reset by peer"):
        _fetch_chunked(
            "https://cdn.example.com/feed/e.mp3?token=SECRET",
            tmp_path / "ep.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_a: None,
        )
    logged = caplog.text
    assert "host=cdn.example.com" in logged and "free" in logged
    assert "SECRET" not in logged and "/feed/" not in logged


def test_progress_reaches_the_listener_a_few_times_a_second_not_once_a_chunk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Chris Nova, 2026-11-18: Cast stalled while an episode downloaded, because
    every 64 KB chunk was a report, and every report was work on the UI thread."""
    chunks = [b"x" * 10] * 200
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *a, **k: _FakeResponse(list(chunks), content_length=2000),
    )
    ticks = iter(range(10_000))
    reports: list[tuple[str, int]] = []
    completed = threading.Event()
    queue = PodcastDownloadQueue(
        on_status_changed=lambda item: reports.append((item.status, item.bytes_downloaded)),
        on_completed=lambda _item: completed.set(),
        clock=lambda: next(ticks) * 0.01,  # 200 chunks over about two seconds
    )
    try:
        queue.enqueue(
            "item1",
            show_id="s1",
            episode_guid="g1",
            url="https://x/e.mp3",
            destination=tmp_path / "ep.mp3",
        )
        assert completed.wait(timeout=5)
    finally:
        queue.shutdown()
    progress = [written for status, written in reports if status == "downloading" and written]
    assert len(progress) <= 8, progress  # was 200
    assert progress[-1] == 2000  # the last byte is always reported
    item = queue.get("item1")
    assert item is not None and item.bytes_downloaded == 2000


# -- family #3846: truncation, validator resume, 416 (#2421, #3019, #3679) --------


class _Cut(_FakeResponse):
    """Headers (and a validator) of a full episode, a body that ends early."""

    def __init__(self, chunks: list[bytes], *, length: int, etag: str = "") -> None:
        super().__init__(chunks, content_length=length)
        if etag:
            self.headers["ETag"] = etag


def _go(dest: Path, monkeypatch: pytest.MonkeyPatch, opener) -> str:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", opener)
    return _fetch_chunked(
        "https://x/e.mp3",
        dest,
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _w, _t: None,
    )


def test_a_connection_that_closes_early_is_not_a_finished_episode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#2421: 60 percent of the body used to be saved as 'completed'."""
    dest = tmp_path / "e.mp3"
    with pytest.raises(DownloadError):
        _go(dest, monkeypatch, lambda *a, **k: _Cut([b"abc"], length=10, etag='"v1"'))
    assert not dest.exists()
    part = dest.with_name("e.mp3.part")
    assert part.read_bytes() == b"abc"  # kept, so the reconnect resumes
    assert dest.with_name("e.mp3.part.meta").read_text(encoding="utf-8") == '"v1"'


def test_a_completed_download_replaces_an_older_episode_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    dest.write_bytes(b"old complete copy")
    seen: dict[str, str] = {}

    def opener(request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        assert enclosure
        seen.update(dict(request.headers))  # type: ignore[attr-defined]
        return _FakeResponse([b"new"], content_length=3)

    assert _go(dest, monkeypatch, opener) == "completed"
    assert dest.read_bytes() == b"new"
    assert "Range" not in seen  # a file at the final name is never a prefix (#3019)
    assert not dest.with_name("e.mp3.part").exists()
    assert not dest.with_name("e.mp3.part.meta").exists()


def test_a_partial_with_no_validator_restarts_instead_of_splicing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    dest.with_name("e.mp3.part").write_bytes(b"yesterday")
    seen: dict[str, str] = {}

    def opener(request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        assert enclosure
        seen.update(dict(request.headers))  # type: ignore[attr-defined]
        return _FakeResponse([b"today"], content_length=5)

    assert _go(dest, monkeypatch, opener) == "completed"
    assert "Range" not in seen
    assert dest.read_bytes() == b"today"


def test_a_changed_episode_answers_200_and_the_partial_is_not_appended(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#3019: If-Range makes the server resend a changed file whole."""
    dest = tmp_path / "e.mp3"
    dest.with_name("e.mp3.part").write_bytes(b"old-rendition")
    dest.with_name("e.mp3.part.meta").write_text('"old"', encoding="utf-8")
    seen: dict[str, str] = {}

    def opener(request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        assert enclosure
        seen.update(dict(request.headers))  # type: ignore[attr-defined]
        return _FakeResponse([b"new-rendition"], status=200, content_length=13)

    assert _go(dest, monkeypatch, opener) == "completed"
    assert seen["If-range"] == '"old"'
    assert dest.read_bytes() == b"new-rendition"


def _http_416(content_range: str | None) -> urllib.error.HTTPError:
    import email.message

    headers = email.message.Message()
    if content_range:
        headers["Content-Range"] = content_range
    return urllib.error.HTTPError("https://x/e.mp3", 416, "Range", headers, None)


def test_416_on_a_partial_that_is_the_whole_file_completes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#3679: a finished file re-enqueued used to be 'server refused (HTTP 416)'."""
    dest = tmp_path / "e.mp3"
    dest.with_name("e.mp3.part").write_bytes(b"whole")
    dest.with_name("e.mp3.part.meta").write_text('"v"', encoding="utf-8")

    def opener(*_a: object, **_k: object) -> None:
        raise _http_416("bytes */5")

    assert _go(dest, monkeypatch, opener) == "completed"
    assert dest.read_bytes() == b"whole"


def test_416_on_a_stale_partial_restarts_the_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    dest.with_name("e.mp3.part").write_bytes(b"x" * 50)
    dest.with_name("e.mp3.part.meta").write_text('"v"', encoding="utf-8")
    calls: list[bool] = []

    def opener(request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        assert enclosure
        ranged = "Range" in request.headers  # type: ignore[attr-defined]
        calls.append(ranged)
        if ranged:
            raise _http_416("bytes */20")
        return _FakeResponse([b"y" * 20], content_length=20)

    assert _go(dest, monkeypatch, opener) == "completed"
    assert calls == [True, False]
    assert dest.read_bytes() == b"y" * 20


def test_a_rename_that_fails_at_the_end_is_named_as_a_disk_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import errno

    from quill.core.podcasts import download_support

    def _full(_src: object, _dst: object) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(download_support.os, "replace", _full)
    dest = tmp_path / "e.mp3"
    with pytest.raises(download_queue.DownloadDiskError):
        _go(dest, monkeypatch, lambda *a, **k: _FakeResponse([b"abc"], content_length=3))


def test_download_front_changes_worker_order_without_resuming_paused(tmp_path, monkeypatch):
    monkeypatch.setattr(
        feed_auth,
        "urlopen_auth_safe",
        lambda *args, **kwargs: _FakeResponse([b"test"], content_length=4),
    )
    done = threading.Event()
    finished = []

    def completed(item):
        finished.append(item.item_id)
        if len(finished) == 3:
            done.set()

    queue = PodcastDownloadQueue(max_concurrent=1, on_completed=completed)
    try:
        queue.pause_all()
        for name in ("one", "hold", "two", "three"):
            queue.enqueue(
                name,
                show_id="show",
                episode_guid=name,
                url="https://x/audio",
                destination=tmp_path / f"{name}.mp3",
            )
        assert queue.pause_item("hold")
        assert queue.prioritize_waiting("hold", "front") is None
        assert queue.prioritize_waiting("one", "down") == (2, 3)
        assert queue.prioritize_waiting("one", "up") == (1, 3)
        assert queue.prioritize_waiting("three", "front") == (1, 3)
        assert [item.item_id for item in queue.waiting_items()] == ["three", "one", "two"]
        assert queue.all_paused and not finished
        queue.resume_all()
        assert done.wait(5)
        assert finished == ["three", "one", "two"]
        assert queue.get("hold").status == "paused"
    finally:
        queue.shutdown()


# -- resuming from a server with no strong validator (2026-12-31) -----------------


class _Server:
    """Holds one episode; answers ranges, and sends the headers it is given."""

    def __init__(self, body: bytes, **headers: str) -> None:
        self.body = body
        self.headers = {name.replace("_", "-"): value for name, value in headers.items()}
        self.asked: list[dict[str, str]] = []
        self.sent = 0

    def __call__(self, request: object, timeout: float, enclosure: bool) -> _FakeResponse:
        asked = dict(request.headers)  # type: ignore[attr-defined]
        self.asked.append(asked)
        start = int(asked.get("Range", "bytes=0-")[6:-1])
        data = self.body[start:]
        self.sent += len(data)
        status = 206 if "Range" in asked else 200
        reply = _Exact(data, status=status)
        reply.headers.update(self.headers)
        if status == 206:
            reply.headers["Content-Range"] = f"bytes {start}-{len(self.body) - 1}/{len(self.body)}"
        return reply


class _Exact(_FakeResponse):
    """Honours the size asked for, as a real response does."""

    def __init__(self, data: bytes, *, status: int) -> None:
        super().__init__([], status=status, content_length=len(data))
        self._data = data

    def read(self, size: int = -1) -> bytes:
        chunk, self._data = self._data[:size], self._data[size:]
        return chunk


EPISODE = bytes(range(256)) * 200


def _partial(dest: Path, kept: bytes, sidecar: str) -> None:
    dest.with_name("e.mp3.part").write_bytes(kept)
    dest.with_name("e.mp3.part.meta").write_text(sidecar, encoding="utf-8")


@pytest.mark.parametrize("etag", ["", 'W/"v1"'])
def test_a_download_with_no_strong_validator_resumes_where_it_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, etag: str
) -> None:
    dest = tmp_path / "e.mp3"
    cut = _Cut([EPISODE[:40000]], length=len(EPISODE), etag=etag)
    with pytest.raises(DownloadError):
        _go(dest, monkeypatch, lambda *a, **k: cut)
    server = _Server(EPISODE, **({"ETag": etag} if etag else {}))
    assert _go(dest, monkeypatch, server) == "completed"
    assert dest.read_bytes() == EPISODE
    assert "If-range" not in server.asked[0]  # a weak tag there means a full resend
    assert len(server.asked) == 1
    assert server.sent < len(EPISODE) - 20000


def test_a_weak_etag_gives_way_to_last_modified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    cut = _Cut([b"abc"], length=10, etag='W/"v1"')
    cut.headers["Last-Modified"] = "Tue, 01 Dec 2026 10:00:00 GMT"
    with pytest.raises(DownloadError):
        _go(dest, monkeypatch, lambda *a, **k: cut)
    meta = dest.with_name("e.mp3.part.meta")
    assert meta.read_text(encoding="utf-8") == "Tue, 01 Dec 2026 10:00:00 GMT"


@pytest.mark.parametrize(
    ("sidecar", "episode"),
    [
        (f"total={len(EPISODE)}\n", EPISODE[::-1]),  # same size, other bytes
        (f"total={len(EPISODE)}\n", EPISODE + b"advert"),  # another size
        (f'total={len(EPISODE)}\nW/"old"', EPISODE),  # another tag
    ],
)
def test_a_changed_episode_is_never_joined_to_the_old_partial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sidecar: str, episode: bytes
) -> None:
    dest = tmp_path / "e.mp3"
    _partial(dest, EPISODE[:40000], sidecar)
    server = _Server(episode, ETag='W/"new"')
    assert _go(dest, monkeypatch, server) == "completed"
    assert dest.read_bytes() == episode
    assert ["Range" in asked for asked in server.asked] == [True, False]


def test_an_old_sidecar_with_a_weak_etag_starts_over(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "e.mp3"
    _partial(dest, b"yesterday", 'W/"v1"')
    server = _Server(b"today")
    assert _go(dest, monkeypatch, server) == "completed"
    assert "Range" not in server.asked[0]
    assert dest.read_bytes() == b"today"
