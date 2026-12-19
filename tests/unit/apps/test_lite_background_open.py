"""Large and networked files open off the UI thread (qc.md F-05).

``DocumentFrame.load`` read, decoded and safety-scanned on the UI thread, so a
large file, a slow network folder or a damaged RTF froze the window with
nothing said. Opening is now prepare (any thread, wx-free) then commit (UI
thread, only if still wanted). These cover:

* the prepare half on real files: plain decoding keeps encoding and line
  endings, rich text comes back sanitised, the size/network policy;
* the window half on a stand-in frame with the shipped mixin methods: busy is
  said once and the document is read-only while empty-and-loading; a result
  for an older generation, a closed window or a shutting-down app is dropped;
  failure offers Try Again, or closes the empty window;
* one run through the real ``TaskManager`` and a real wx event loop, which is
  the boundary the whole change exists for.
"""

from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.apps import lite_window_open as open_mod
from quill.apps.lite_window_open import DocumentBackgroundOpenMixin
from quill.core.lite import open_prepare
from tests.wx_session import shared_wx_app

# -- prepare: the half that may run anywhere --------------------------------------- #


def test_plain_prepare_keeps_the_encoding_and_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_bytes("caf\xe9\r\nsecond line\r\n".encode("cp1252"))
    prepared = open_prepare.prepare(path, open_prepare.PLAIN)
    assert prepared.mode == open_prepare.PLAIN
    assert "caf\xe9" in prepared.text
    assert prepared.encoding == "cp1252"
    assert prepared.newline == "\r\n"


def test_rich_prepare_returns_sanitised_rtf_and_what_it_removed(tmp_path: Path) -> None:
    path = tmp_path / "doc.rtf"
    path.write_text(
        r"{\rtf1\ansi Hello {\object\objemb {\*\objdata 0102}} world}", encoding="utf-8"
    )
    prepared = open_prepare.prepare(path, open_prepare.RICH)
    assert prepared.mode == open_prepare.RICH
    assert b"Hello" in prepared.rtf
    assert b"objdata" not in prepared.rtf
    assert prepared.blocked  # the embedded object was named


def test_an_unreadable_file_raises_oserror_for_the_caller_to_report(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        open_prepare.prepare(tmp_path / "missing.txt", open_prepare.PLAIN)


def test_the_policy_reads_large_and_networked_files_in_the_background(tmp_path: Path) -> None:
    small = tmp_path / "small.txt"
    small.write_text("short", encoding="utf-8")
    big = tmp_path / "big.txt"
    big.write_bytes(b"x" * open_prepare.BACKGROUND_THRESHOLD_BYTES)
    assert open_prepare.prepare_in_background(small) is False
    assert open_prepare.prepare_in_background(big) is True
    assert open_prepare.prepare_in_background(Path(r"\\server\share\notes.txt")) is True
    assert open_prepare.prepare_in_background(tmp_path / "missing.txt") is False


# -- the window half ----------------------------------------------------------------- #


class _Control:
    def __init__(self) -> None:
        self.editable = True
        self.focused = 0

    def SetEditable(self, on: bool) -> None:  # noqa: N802 - wx API shape
        self.editable = on

    def SetFocus(self) -> None:  # noqa: N802
        self.focused += 1


class _FakeTasks:
    def __init__(self) -> None:
        self.submitted: list[dict[str, Any]] = []

    def submit(self, name: str, func: Any, **kwargs: Any) -> None:
        self.submitted.append({"name": name, "func": func, **kwargs})


class _Frame(DocumentBackgroundOpenMixin):
    """A stand-in carrying exactly what the mixin touches."""

    def __init__(self, tasks: _FakeTasks) -> None:
        self.app = SimpleNamespace(
            shutting_down=False, task_manager=tasks, refresh_all_menus=lambda: None
        )
        self.control = _Control()
        self.number = 2
        self.path: Path | None = None
        self.modified = False
        self.titles: list[str] = []
        self.status: list[str] = []
        self.spoken: list[str] = []
        self.committed: list[tuple[Path, Any]] = []
        self.failures: list[str] = []
        self.closed = 0
        self.deleted = False

    # what the real frame provides
    def SetTitle(self, title: str) -> None:  # noqa: N802
        self.titles.append(title)

    def _set_status_message(self, message: str) -> None:
        self.status.append(message)

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _check_mode_available(self, mode: str) -> None:
        pass

    def _commit_load(self, path: Path, prepared: Any) -> bool:
        self.committed.append((path, prepared))
        self.path = path
        return True

    def _update_title(self) -> None:
        pass

    def _report_failure(self, caption: str, message: str) -> None:
        self.failures.append(message)

    def _cue(self, _event: str) -> None:
        pass

    def Close(self) -> None:  # noqa: N802
        self.closed += 1

    def IsBeingDeleted(self) -> bool:  # noqa: N802
        return self.deleted


@pytest.fixture
def frame() -> _Frame:
    return _Frame(_FakeTasks())


def test_starting_says_busy_once_and_locks_the_empty_document(frame: _Frame) -> None:
    frame.begin_background_load(Path("C:/big.txt"))
    assert frame.spoken == ["Opening big.txt"]
    assert frame.status == ["Opening big.txt"]
    assert frame.titles == ["2: Opening big.txt... - QUILL Lite"]
    assert frame.control.editable is False
    assert frame.opening_path == Path("C:/big.txt")
    submitted = frame.app.task_manager.submitted
    assert len(submitted) == 1 and submitted[0]["name"] == "lite-open"
    assert submitted[0]["ui_lifetime"].is_alive


def test_a_result_for_the_current_open_is_committed_and_focused(frame: _Frame) -> None:
    frame.begin_background_load(Path("C:/big.txt"))
    task = frame.app.task_manager.submitted[0]
    task["on_success"]("op", "prepared")
    assert frame.committed == [(Path("C:/big.txt"), "prepared")]
    assert frame.control.editable is True
    assert frame.control.focused == 1
    assert frame.opening_path is None
    assert frame.status[-1] == ""


def test_a_result_for_an_older_open_is_dropped(frame: _Frame) -> None:
    frame.begin_background_load(Path("C:/first.txt"))
    first = frame.app.task_manager.submitted[0]
    frame.begin_background_load(Path("C:/second.txt"))
    assert first["ui_lifetime"].is_alive is False  # the old token is invalidated
    first["on_success"]("op", "stale")
    assert frame.committed == []


def test_closing_the_window_is_cancel(frame: _Frame) -> None:
    frame.begin_background_load(Path("C:/big.txt"))
    task = frame.app.task_manager.submitted[0]
    frame.cancel_background_load()
    assert task["ui_lifetime"].is_alive is False
    task["on_success"]("op", "late")  # even delivered directly, it is dropped
    assert frame.committed == []
    assert frame.opening_path is None


def test_nothing_lands_in_a_window_being_destroyed_or_an_app_shutting_down(frame: _Frame) -> None:
    frame.begin_background_load(Path("C:/big.txt"))
    task = frame.app.task_manager.submitted[0]
    frame.deleted = True
    task["on_success"]("op", "late")
    frame.deleted = False
    frame.app.shutting_down = True
    task["on_success"]("op", "late")
    assert frame.committed == []


def _answer(monkeypatch: pytest.MonkeyPatch, chosen: bool) -> list[tuple[str, dict[str, Any]]]:
    """Answer the FUX-16 failure box; what it was asked, for the assertions."""
    import quill.ui.next_step_box as box

    asked: list[tuple[str, dict[str, Any]]] = []

    def show(_parent: Any, message: str, _caption: str, **kwargs: Any) -> bool:
        asked.append((message, kwargs))
        return chosen

    monkeypatch.setattr(box, "show_next_step", show)
    return asked


def test_failure_offers_retry_with_the_error_behind_details(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _answer(monkeypatch, True)
    frame.begin_background_load(Path("C:/big.txt"))
    frame.app.task_manager.submitted[0]["on_failure"]("op", OSError("device not ready"))
    message, kwargs = asked[0]
    assert message.startswith("Could not open big.txt.")
    assert "Nothing was opened." in message
    assert "device not ready" not in message  # FUX-16: no raw text in the sentence
    assert "device not ready" in kwargs["details"]
    assert kwargs["next_label"] == "&Retry"
    assert len(frame.app.task_manager.submitted) == 2  # retried
    assert frame.control.editable is False  # locked again for the retry
    assert frame.closed == 0


def test_a_file_that_is_gone_offers_choose_another_file(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _answer(monkeypatch, True)
    opened: list[int] = []
    frame.cmd_open = lambda: opened.append(1)  # type: ignore[attr-defined]
    frame.modified = True
    frame.begin_background_load(Path("C:/big.txt"))
    frame.app.task_manager.submitted[0]["on_failure"]("op", FileNotFoundError(2, "gone"))
    assert asked[0][1]["next_label"] == "Choose Another &File..."
    assert "not there any more" in asked[0][0]
    assert opened == [1]
    assert len(frame.app.task_manager.submitted) == 1  # not retried


def test_declining_closes_the_empty_window(frame: _Frame, monkeypatch: pytest.MonkeyPatch) -> None:
    _answer(monkeypatch, False)
    frame.begin_background_load(Path("C:/big.txt"))
    frame.app.task_manager.submitted[0]["on_failure"]("op", OSError("gone"))
    assert frame.closed == 1
    assert frame.control.editable is True


def test_declining_keeps_a_window_that_holds_something(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    _answer(monkeypatch, False)
    frame.modified = True
    frame.begin_background_load(Path("C:/big.txt"))
    frame.app.task_manager.submitted[0]["on_failure"]("op", OSError("gone"))
    assert frame.closed == 0


def test_the_app_creates_one_task_manager_on_first_use() -> None:
    app = SimpleNamespace()
    first = open_mod.app_task_manager(app)
    assert open_mod.app_task_manager(app) is first
    first.shutdown(wait=False, cancel_pending=True)


# -- the real boundary: a worker thread, then the wx event loop ------------------------ #


def test_a_real_background_open_reads_on_a_worker_and_commits_on_the_ui_thread(
    tmp_path: Path,
) -> None:
    pytest.importorskip("wx")
    import threading

    from quill.stability.task_manager import TaskManager

    app = shared_wx_app()
    path = tmp_path / "big.txt"
    path.write_text("hello from a large file\n", encoding="utf-8")
    tasks = TaskManager(max_workers=1)
    frame = _Frame(tasks)  # type: ignore[arg-type]
    commit_threads: list[str] = []
    original = frame._commit_load

    def recording_commit(p: Path, prepared: Any) -> bool:
        commit_threads.append(threading.current_thread().name)
        return original(p, prepared)

    frame._commit_load = recording_commit  # type: ignore[method-assign]
    try:
        frame.begin_background_load(path)
        deadline = time.monotonic() + 10
        while not frame.committed and time.monotonic() < deadline:
            app.Yield(True)
            time.sleep(0.01)
        assert frame.committed, "the prepared document never reached the window"
        committed_path, prepared = frame.committed[0]
        assert committed_path == path
        assert prepared.text.startswith("hello from a large file")
        assert commit_threads == [threading.main_thread().name]
    finally:
        tasks.shutdown(wait=True)
        app.Destroy()


# -- the app routes only large or networked files to the background -------------------- #


def _app_host(tmp_path: Path) -> Any:
    from quill.apps.lite import QuillLiteApp as LiteApp

    opened: list[Any] = []

    class _NewFrame:
        def begin_background_load(self, path: Path) -> None:
            opened.append(("background", path))

    host = SimpleNamespace(
        frames=[],
        new_window=lambda mode: _NewFrame(),
        _offer_to_create=lambda _p: True,
        _confirm_large_file=lambda _p: True,
        opened=opened,
    )
    host._frame_for = lambda path: LiteApp._frame_for(host, path)
    host.open_path = lambda path, reuse=None: LiteApp.open_path(host, path, reuse)
    return host


def test_a_large_file_opens_in_a_new_window_in_the_background(tmp_path: Path) -> None:
    big = tmp_path / "big.txt"
    big.write_bytes(b"x" * open_prepare.BACKGROUND_THRESHOLD_BYTES)
    host = _app_host(tmp_path)
    assert host.open_path(big) is True
    assert host.opened == [("background", big)]


def test_a_file_still_opening_is_not_opened_twice(tmp_path: Path) -> None:
    big = tmp_path / "big.txt"
    big.write_bytes(b"x")
    focused: list[Any] = []
    host = _app_host(tmp_path)
    loading = SimpleNamespace(path=None, opening_path=big)
    host.frames = [loading]
    host.focus_frame = focused.append
    assert host.open_path(big) is True
    assert focused == [loading]
    assert host.opened == []


# -- #4715 E1-2 / E1-3: outcome after commit; one entry per open; Retry keeps context -- #


def _outcomes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict[str, Any]]]:
    import quill.ui.outcome_report as report

    kept: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(report, "keep_outcome", lambda _op, text, **kw: kept.append((text, kw)))
    return kept


def test_e1_2_a_refused_commit_is_not_recorded_as_opened(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    kept = _outcomes(monkeypatch)
    frame._commit_load = lambda _path, _prepared: False  # type: ignore[method-assign]
    frame.begin_background_load(Path("C:/locked.pdf"))
    frame.app.task_manager.submitted[0]["on_success"]("op", "prepared")
    assert [text for text, _kw in kept] == ["Did not open locked.pdf."]


def test_e1_2_a_committed_open_is_recorded_after_the_commit(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    kept = _outcomes(monkeypatch)
    frame.begin_background_load(Path("C:/big.txt"))
    frame.app.task_manager.submitted[0]["on_success"]("op", "prepared")
    assert [text for text, _kw in kept] == ["Opened big.txt."]


def test_e1_3_a_second_open_ends_the_first_activity_entry(frame: _Frame) -> None:
    from quill.core import activity

    frame.begin_background_load(Path("C:/first.txt"))
    first = frame._open_progress.operation_id
    frame.begin_background_load(Path("C:/second.txt"))
    running = {p.operation_id for p in activity.LOG.active()}
    assert first not in running
    assert frame._open_progress.operation_id in running
    frame.cancel_background_load()


def test_e1_3_retry_keeps_the_password_and_ocr_context(
    frame: _Frame, monkeypatch: pytest.MonkeyPatch
) -> None:
    _answer(monkeypatch, True)
    calls: list[dict[str, Any]] = []
    original = frame.begin_background_load

    def spy(path: Path, **kwargs: Any) -> None:
        calls.append(kwargs)
        original(path, **kwargs)

    frame.begin_background_load = spy  # type: ignore[method-assign]
    ocr = SimpleNamespace(page_count=3)
    frame.begin_background_load(Path("C:/scan.pdf"), password="pw", ocr_of=ocr)
    frame.app.task_manager.submitted[0]["on_failure"]("op", OSError("device not ready"))
    assert calls[-1] == {"password": "pw", "ocr_of": ocr}
