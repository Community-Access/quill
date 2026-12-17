"""Screen-reader death: flush first, then explain (16-assessment.md item 10)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import quill.core.autosave as autosave_module
from quill.ui.main_frame_sr_watchdog import SrWatchdogMixin


class _Frame(SrWatchdogMixin):
    def __init__(self) -> None:
        self.session_id = "session-1"
        self.editor = SimpleNamespace(GetValue=lambda: "latest text")
        self.document = _Doc("stale text")
        self._document_tabs = [
            SimpleNamespace(document=self.document),
            SimpleNamespace(document=_Doc("other tab")),
        ]
        self.announced: list[str] = []
        self.notifications: list[tuple[str, str]] = []

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _record_notification(self, message: str, category: str = "info") -> None:
        self.notifications.append((message, category))


class _Doc:
    def __init__(self, text: str) -> None:
        self.text = text

    def set_text(self, value: str) -> None:
        self.text = value


def test_death_flushes_every_tab_then_announces(monkeypatch: pytest.MonkeyPatch) -> None:
    saved: list[str] = []
    monkeypatch.setattr(
        autosave_module,
        "autosave_document",
        lambda document, session_id, max_snapshots=10: saved.append(document.text),
    )
    frame = _Frame()

    frame._on_screen_reader_died("JAWS")  # noqa: SLF001

    # The active editor's very latest keystrokes were synced before snapshotting.
    assert saved == ["latest text", "other tab"]
    assert len(frame.announced) == 1
    message = frame.announced[0]
    assert "JAWS appears to have stopped" in message
    assert "2 documents" in message
    assert "keeps running" in message
    assert frame.notifications and frame.notifications[0][1] == "warning"


def test_one_failing_tab_does_not_stop_the_rest(monkeypatch: pytest.MonkeyPatch) -> None:
    saved: list[str] = []

    def flaky(document, session_id, max_snapshots=10):  # noqa: ANN001, ANN202
        if document.text == "latest text":
            raise OSError("disk full")
        saved.append(document.text)

    monkeypatch.setattr(autosave_module, "autosave_document", flaky)
    frame = _Frame()

    frame._on_screen_reader_died("")  # noqa: SLF001

    assert saved == ["other tab"]
    assert "1 document" in frame.announced[0]
    assert "Your screen reader appears to have stopped" in frame.announced[0]


# -- #3835 row 22: only a frame that is gone stops the cadence ---------------


class _Call:
    def __init__(self) -> None:
        self.stopped = False

    def Stop(self) -> None:  # noqa: N802 - wx API name
        self.stopped = True


class _FakeWx:
    def __init__(self) -> None:
        self.scheduled: list[_Call] = []

    def CallLater(self, _ms: int, _fn) -> _Call:  # noqa: N802, ANN001 - wx API name
        call = _Call()
        self.scheduled.append(call)
        return call


class _WxFrame:
    """Stands in for the wx.Frame: falsy once destroyed, as wx's dead objects are."""

    def __init__(self) -> None:
        self.alive = True
        self.being_deleted = False

    def __bool__(self) -> bool:
        return self.alive

    def IsBeingDeleted(self) -> bool:  # noqa: N802 - wx API name
        return self.being_deleted


def _ticking_frame(check) -> _Frame:  # noqa: ANN001
    frame = _Frame()
    frame._wx = _FakeWx()  # noqa: SLF001
    frame.frame = _WxFrame()
    frame._sr_watchdog = SimpleNamespace(check=check)  # noqa: SLF001
    return frame


def _raise_runtime_error() -> object:
    raise RuntimeError("probe hiccup")


def test_runtime_error_on_a_live_frame_keeps_watching() -> None:
    frame = _ticking_frame(_raise_runtime_error)

    frame._on_sr_watchdog_tick()  # noqa: SLF001

    assert len(frame._wx.scheduled) == 1  # noqa: SLF001


def test_destroyed_frame_stops_the_cadence() -> None:
    frame = _ticking_frame(_raise_runtime_error)
    frame.frame.alive = False

    frame._on_sr_watchdog_tick()  # noqa: SLF001

    assert frame._wx.scheduled == []  # noqa: SLF001


def test_frame_being_deleted_stops_the_cadence() -> None:
    frame = _ticking_frame(lambda: SimpleNamespace(kind="none", reader_name=""))
    frame.frame.being_deleted = True

    frame._on_sr_watchdog_tick()  # noqa: SLF001

    assert frame._wx.scheduled == []  # noqa: SLF001


def test_stop_cancels_the_pending_check_and_later_ticks() -> None:
    frame = _ticking_frame(lambda: SimpleNamespace(kind="none", reader_name=""))
    frame._schedule_sr_watchdog_check()  # noqa: SLF001
    pending = frame._wx.scheduled[0]  # noqa: SLF001

    frame._stop_sr_watchdog()  # noqa: SLF001
    frame._stop_sr_watchdog()  # noqa: SLF001 - twice is harmless
    frame._on_sr_watchdog_tick()  # noqa: SLF001

    assert pending.stopped
    assert len(frame._wx.scheduled) == 1  # noqa: SLF001 - nothing new scheduled


def test_main_frame_close_stops_the_watchdog() -> None:
    import inspect

    from quill.ui.main_frame import MainFrame

    assert "self._stop_sr_watchdog" in inspect.getsource(MainFrame._on_close)
