"""Every autosave worker failure is counted and reported, not only OSError (#4708 Row 57)."""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui import main_frame_write_safety as module
from quill.ui.main_frame_write_safety import WriteSafetyMixin


class _Frame(WriteSafetyMixin):
    def __init__(self) -> None:
        self.session_id = "s"
        self.said: list[str] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)


@pytest.fixture
def frame(monkeypatch: pytest.MonkeyPatch) -> _Frame:
    monkeypatch.setattr(module, "call_ui_safely", lambda fn, *a, **k: fn(*a, **k))
    return _Frame()


def _run(frame: _Frame, monkeypatch: pytest.MonkeyPatch, error: Exception | None) -> None:
    def write(_snapshot: Any, _session: str) -> None:
        if error is not None:
            raise error

    monkeypatch.setattr(module, "autosave_document", write)
    frame._autosave_worker(object(), None, None)  # type: ignore[arg-type]


def test_an_unexpected_error_is_counted_and_reported_after_two(frame, monkeypatch) -> None:
    _run(frame, monkeypatch, ValueError("bad snapshot"))
    assert frame._autosave_failures == 1 and frame.said == []
    _run(frame, monkeypatch, ValueError("bad snapshot"))
    assert frame._autosave_failures == 2
    assert frame.said == [
        "Autosave paused -- ValueError: bad snapshot. Your work is not being snapshotted."
    ]


def test_a_failure_in_between_does_not_reset_the_count(frame, monkeypatch) -> None:
    _run(frame, monkeypatch, ValueError("x"))
    _run(frame, monkeypatch, None)  # a good tick resets it, as before
    assert frame._autosave_failures == 0
    _run(frame, monkeypatch, RuntimeError("y"))
    assert frame._autosave_failures == 1


def test_a_disk_error_keeps_its_wording(frame, monkeypatch) -> None:
    import errno

    boom = OSError(errno.ENOSPC, "No space left on device")
    _run(frame, monkeypatch, boom)
    _run(frame, monkeypatch, boom)
    assert "the disk is full" in frame.said[-1]
