"""#4694 row 38: the Scribe channel has a finite frame cap and a deadline junk cannot hold."""

from __future__ import annotations

import sys
import types
from typing import Any

import pytest

from quill.core.scribe import channel as channel_module
from quill.core.scribe.channel import DocumentChannel


class _JunkSocket:
    """Answers every recv at once with something that is not a channel frame."""

    def __init__(self, clock: list[float]) -> None:
        self._clock = clock
        self.recvs = 0

    def send(self, _message: str) -> None:
        return None

    def recv(self, timeout: float | None = None) -> str:
        self.recvs += 1
        self._clock[0] += 0.01
        if self.recvs > 10_000:  # the bug: this loop never ended
            raise AssertionError("the deadline never ended the junk loop")
        return "not json" if self.recvs % 2 else '["only", "three", "parts"]'

    def close(self) -> None:
        return None


def test_junk_frames_cannot_hold_next_event_past_its_deadline() -> None:
    now = [0.0]
    socket = _JunkSocket(now)
    channel = DocumentChannel(socket, "doc1", clock=lambda: now[0])  # type: ignore[arg-type]

    assert channel.next_event(timeout=1.0) is None
    assert socket.recvs < 200


def test_the_websocket_is_opened_with_a_finite_message_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def _connect(url: str, **kwargs: Any) -> object:
        seen.update(kwargs)
        return object()

    client = types.ModuleType("websockets.sync.client")
    client.connect = _connect  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "websockets.sync.client", client)
    channel_module.create_connection("wss://scribe.test/socket/websocket")

    assert seen["max_size"] == channel_module.MAX_FRAME_BYTES
    assert 0 < seen["max_size"] <= 16 * 1024 * 1024


# -- #4694 row 39: a DAISY zip unpacks completely or not at all -------------------


def _daisy_zip(path: Any) -> Any:
    import zipfile

    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("book/speechgen.ncx", "<ncx/>")
        archive.writestr("book/part1.mp3", b"ID3" + b"\0" * 32)
    return path


def test_a_disk_error_mid_unpack_leaves_no_folder_to_reuse(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.safe_paths as safe_paths
    from quill.core.scribe.results import daisy_entry

    saved = _daisy_zip(tmp_path / "book.zip")
    real = safe_paths.safe_extract_zip

    def _disk_full(archive: Any, dest: Any, *a: Any, **k: Any) -> None:
        (dest / "book").mkdir(parents=True)
        (dest / "book" / "speechgen.ncx").write_text("<ncx/>", encoding="utf-8")
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(safe_paths, "safe_extract_zip", _disk_full)
    assert daisy_entry(saved) is None
    assert not (tmp_path / "book").exists(), "a half-unpacked book must not be left"
    assert not (tmp_path / "book.partial").exists()

    monkeypatch.setattr(safe_paths, "safe_extract_zip", real)
    assert daisy_entry(saved) == tmp_path / "book" / "book" / "speechgen.ncx"
    assert (tmp_path / "book" / "book" / "part1.mp3").is_file()
