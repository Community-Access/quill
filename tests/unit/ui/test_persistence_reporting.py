"""Open Folder after a failed save (finding #3822, tracker #3842).

The action is pressed in the Activity window, on the UI thread. Checking the
disk and launching File Explorer can each take as long as a disconnected
network share takes to time out, so both must happen on a task-manager worker,
with the outcome marshalled back through ``wx.CallAfter`` -- and a failure
must be said as a failure, never as "Opened the folder".
"""

from __future__ import annotations

import pathlib
import threading
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core import file_manager  # noqa: E402
from quill.ui import off_thread  # noqa: E402
from quill.ui import persistence_reporting as pr  # noqa: E402


class _ThreadManager:
    """A task manager whose workers are plain threads and whose callbacks are direct."""

    def __init__(self) -> None:
        self.threads: list[threading.Thread] = []

    def submit(self, name: str, func: Any, *, on_success: Any = None, on_failure: Any = None):
        def body() -> None:
            try:
                result = func(cancellation_token=None, operation_id=name, progress_callback=None)
            except BaseException as error:  # noqa: BLE001 - handed to on_failure
                if on_failure is not None:
                    on_failure(name, error)
            else:
                if on_success is not None:
                    on_success(name, result)

        thread = threading.Thread(target=body, daemon=True)
        self.threads.append(thread)
        thread.start()

    def join(self) -> None:
        for thread in self.threads:
            thread.join(5)
            assert not thread.is_alive(), "worker did not finish"


@pytest.fixture
def manager(monkeypatch: pytest.MonkeyPatch) -> _ThreadManager:
    fake = _ThreadManager()
    monkeypatch.setattr(off_thread, "_manager", fake)
    return fake


@pytest.fixture
def ui_queue(wx_call_after) -> list[Any]:
    """Everything marshalled to the UI thread, run only when the test says so."""
    queue: list[Any] = []
    wx_call_after(lambda fn, *a, **k: queue.append(lambda: fn(*a, **k)))
    return queue


def _drain(queue: list[Any]) -> None:
    while queue:
        queue.pop(0)()


@pytest.fixture
def launched(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """Record every reveal (path, thread) instead of starting Explorer."""
    calls: list[tuple[str, int]] = []

    def reveal(path: Any, **_kw: Any) -> None:
        calls.append((str(path), threading.get_ident()))

    monkeypatch.setattr(file_manager, "reveal_in_file_manager", reveal)

    def popen(argv: Any, *_a: Any, **_k: Any) -> None:  # the pre-fix route
        calls.append((str(argv[-1]).split(",", 1)[-1], threading.get_ident()))

    import subprocess

    monkeypatch.setattr(subprocess, "Popen", popen)
    return calls


def test_slow_disk_does_not_hold_the_ui_thread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manager, ui_queue, launched
) -> None:
    """A share that takes forever to answer must not freeze the Activity window."""
    target = tmp_path / "settings.json"
    target.write_text("{}", encoding="utf-8")
    release = threading.Event()
    real_exists = pathlib.Path.exists

    def slow_exists(self: Path, *a: Any, **k: Any) -> bool:
        if str(self).startswith(str(tmp_path)):
            release.wait(10)
        return real_exists(self, *a, **k)

    monkeypatch.setattr(pathlib.Path, "exists", slow_exists)
    said: list[str] = []
    action = pr.open_folder_action(target, announce=said.append)

    returned: list[str] = []
    caller = threading.Thread(target=lambda: returned.append(action()), daemon=True)
    caller.start()
    caller.join(2)
    try:
        assert not caller.is_alive(), "Open Folder waited on the disk on the calling thread"
        assert returned and "Opened" not in returned[0], returned
    finally:
        release.set()
    caller.join(5)
    manager.join()
    assert launched and launched[0][1] != caller.ident, "Explorer launched on the UI thread"
    _drain(ui_queue)
    assert said == []  # Explorer's own window is the success; the reader says it


def test_launch_failure_is_reported_as_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manager, ui_queue
) -> None:
    target = tmp_path / "settings.json"
    target.write_text("{}", encoding="utf-8")

    def broken(path: Any, **_kw: Any) -> None:
        raise OSError("Could not run 'explorer': access is denied")

    monkeypatch.setattr(file_manager, "reveal_in_file_manager", broken)
    said: list[str] = []
    immediate = pr.open_folder_action(target, announce=said.append)()
    manager.join()
    assert said == []  # nothing is said from the worker thread itself
    _drain(ui_queue)
    assert "Opened" not in immediate
    assert len(said) == 1
    assert said[0].startswith("Could not open the folder holding settings.json")
    assert "access is denied" in said[0]


def test_unreachable_path_is_reported_as_failure(
    monkeypatch: pytest.MonkeyPatch, manager, ui_queue, launched
) -> None:
    """A disconnected share: nothing along the path exists, so nothing is launched."""
    real_exists = pathlib.Path.exists

    def offline(self: Path, *a: Any, **k: Any) -> bool:
        if "offline-server" in str(self):
            return False
        return real_exists(self, *a, **k)

    monkeypatch.setattr(pathlib.Path, "exists", offline)
    target = Path(r"\\offline-server\share\QUILL\settings.json")
    said: list[str] = []
    pr.open_folder_action(target, announce=said.append)()
    manager.join()
    _drain(ui_queue)
    assert launched == []
    assert len(said) == 1 and said[0].startswith("Could not open the folder holding settings.json")
    assert "cannot be reached" in said[0]


def test_existence_check_error_counts_as_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manager, ui_queue, launched
) -> None:
    """An OSError while probing (a share refusing access) moves up, never crashes."""
    folder = tmp_path / "gone"
    target = folder / "settings.json"
    real_exists = pathlib.Path.exists

    def picky(self: Path, *a: Any, **k: Any) -> bool:
        if self in (target, folder):
            raise PermissionError("access denied")
        return real_exists(self, *a, **k)

    monkeypatch.setattr(pathlib.Path, "exists", picky)
    said: list[str] = []
    pr.open_folder_action(target, announce=said.append)()
    manager.join()
    _drain(ui_queue)
    assert [p for p, _ in launched] == [str(tmp_path)]


def test_missing_file_opens_its_folder_quietly(tmp_path: Path, manager, ui_queue, launched) -> None:
    """A save that failed before the file existed: the folder is there, say nothing more."""
    target = tmp_path / "settings.json"
    said: list[str] = []
    pr.open_folder_action(target, announce=said.append)()
    manager.join()
    _drain(ui_queue)
    assert [p for p, _ in launched] == [str(tmp_path)]
    assert said == []


def test_missing_folder_falls_back_to_nearest_parent(
    tmp_path: Path, manager, ui_queue, launched
) -> None:
    target = tmp_path / "gone" / "deeper" / "settings.json"
    said: list[str] = []
    immediate = pr.open_folder_action(target, announce=said.append)()
    manager.join()
    _drain(ui_queue)
    assert [p for p, _ in launched] == [str(tmp_path)]
    assert "Opened" not in immediate
    assert len(said) == 1
    assert "no longer exists" in said[0] and str(tmp_path) in said[0]


def test_reporter_wires_the_hosts_announcer(tmp_path: Path, manager, ui_queue, launched) -> None:
    """The failed-save result's Open Folder speaks through the host's own _announce."""
    from quill.core import activity
    from quill.core.persistence_outcome import WriteOutcome
    from quill.ui import activity_window

    class _Host:
        def __init__(self) -> None:
            self.said: list[str] = []

        def _announce(self, message: str) -> None:
            self.said.append(message)

    host = _Host()
    reporter = pr.PersistenceReporter(host, speak=False)
    activity.LOG.clear()
    try:
        reporter.handle(
            WriteOutcome(
                path=tmp_path / "nowhere" / "x" / "settings.json",
                what="settings",
                ok=False,
                reason="disk_full",
            )
        )
        result = activity.LOG.recent()[0]
        said = activity_window.run_action(result, activity.OPEN_FOLDER.id)
        assert "Opened" not in said
        manager.join()
        _drain(ui_queue)
        assert any("no longer exists" in line for line in host.said), host.said
    finally:
        activity.LOG.clear()
