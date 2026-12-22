from __future__ import annotations

from concurrent.futures import Future
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import get_ident
from time import monotonic, sleep

import pytest
from PIL import Image

pytest.importorskip("wx")

from quill.apps import scan_session_library
from quill.apps.scan_session_library import open_library_session
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import write_session
from tests.wx_session import patch_call_after


class Editor:
    def __init__(self):
        self.editable = True

    def SetEditable(self, editable):
        self.editable = editable


class PageList:
    def __init__(self):
        self.items = ["Existing page"]
        self.enabled = True

    def HasFocus(self):
        return False

    def Disable(self):
        self.enabled = False

    def Enable(self):
        self.enabled = True

    def SetItems(self, items):
        self.items = items


class Host:
    def __init__(self, tmp_path, *, allow_open=True):
        self.busy = False
        self.closed = False
        self.unsaved = True
        self.editor = Editor()
        self.page_list = PageList()
        self.old_page = ScanPage(tmp_path / "old.png", corrected="existing work")
        self.pages = [self.old_page]
        self.current = self.old_page
        self.storage = TemporaryDirectory(prefix="quill-scan-library-host-")
        self.move_history = (lambda: None,)
        self.allow_open = allow_open
        self.confirmations = 0
        self.messages = []
        self.selected = None

    def confirm_discard(self):
        self.confirmations += 1
        return self.allow_open

    def say(self, message):
        self.messages.append(message)

    def worker(self, task, callback):
        future = Future()
        try:
            future.set_result(task())
        except Exception as error:  # noqa: BLE001 - mimic Scan's Future callback
            future.set_exception(error)
        callback(future)

    def select_page(self, index):
        self.selected = index
        self.current = self.pages[index]

    def finish(self, message):
        self.busy = False
        self.messages.append(message)


def saved_session(path: Path, tmp_path: Path) -> None:
    image = tmp_path / "session-page.png"
    Image.new("RGB", (4, 3), "white").save(image)
    write_session(path, [ScanPage(image, corrected="saved corrected text")], 0)


def test_open_uses_host_confirmation_and_keeps_current_session_when_cancelled(tmp_path):
    session = tmp_path / "selected.qscan"
    saved_session(session, tmp_path)
    host = Host(tmp_path, allow_open=False)
    old_storage = host.storage

    assert not open_library_session(host, session)

    assert host.confirmations == 1
    assert host.pages == [host.old_page]
    assert host.storage is old_storage
    assert host.unsaved
    assert host.messages == []
    host.storage.cleanup()


def test_search_command_opens_only_when_not_busy(monkeypatch):
    from quill.apps import scan_sessions

    calls = []
    messages = []
    host = type("Host", (), {"busy": False, "say": messages.append})()
    monkeypatch.setattr(scan_sessions, "open_session_library", calls.append)
    scan_sessions.ScanSessions.search_session_library(host)
    assert calls == [host]
    host.busy = True
    scan_sessions.ScanSessions.search_session_library(host)
    assert calls == [host]
    assert "Finish the current operation" in messages[-1]


def test_open_replaces_only_after_validated_read_completes(tmp_path):
    session = tmp_path / "selected.qscan"
    saved_session(session, tmp_path)
    host = Host(tmp_path)
    old_storage = host.storage

    assert open_library_session(host, session)

    assert host.confirmations == 1
    assert len(host.pages) == 1
    assert host.pages[0].corrected == "saved corrected text"
    assert host.pages[0].image.is_file()
    assert host.storage is not old_storage
    assert host.unsaved is False
    assert host.selected == 0
    assert not old_storage.name or not Path(old_storage.name).exists()
    host.storage.cleanup()


def test_failed_read_leaves_current_pages_and_storage_intact(tmp_path):
    session = tmp_path / "broken.qscan"
    session.write_bytes(b"invalid")
    host = Host(tmp_path)
    old_storage = host.storage

    assert open_library_session(host, session)

    assert host.pages == [host.old_page]
    assert host.storage is old_storage
    assert host.unsaved
    assert not host.busy
    assert host.page_list.enabled
    assert host.editor.editable
    assert "current session was not changed" in host.messages[-1]
    host.storage.cleanup()


def test_dialog_search_runs_off_the_wx_thread(wx_session_app, monkeypatch, tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    saved_session(folder / "found.qscan", tmp_path)
    (folder / "broken.qscan").write_bytes(b"not a session")
    caller_thread = get_ident()
    search_threads = []
    callbacks = Queue()
    original_search = scan_session_library.search_sessions

    def record_thread(*args, **kwargs):
        search_threads.append(get_ident())
        return original_search(*args, **kwargs)

    monkeypatch.setattr(scan_session_library, "search_sessions", record_thread)
    patch_call_after(
        monkeypatch,
        lambda callback, *args: callbacks.put((callback, args)),
    )
    dialog = scan_session_library.SessionLibraryDialog(
        None, on_open=lambda _path: False, folder=folder
    )
    try:
        dialog.query_text.SetValue("corrected")
        dialog._start_search()
        deadline = monotonic() + 5
        while callbacks.empty() and monotonic() < deadline:
            sleep(0.01)
        assert not callbacks.empty(), "the background search should complete"
        callback, args = callbacks.get_nowait()
        callback(*args)
        assert search_threads and search_threads[0] != caller_thread
        assert dialog.results.GetItemCount() == 2
        assert dialog.results.GetItemText(0) == "found.qscan"
        assert dialog.results.GetItem(0, 1).GetText() == "1"
        assert dialog.results.GetItem(0, 2).GetText() == "saved corrected text"
        assert dialog.results.GetItemText(1) == "broken.qscan"
        assert dialog.results.GetItem(1, 1).GetText() == "—"
        assert dialog.results.GetItem(1, 2).GetText().startswith("Error:")
    finally:
        dialog._closing = True
        dialog._pool.shutdown(wait=True, cancel_futures=True)
        dialog.Destroy()
