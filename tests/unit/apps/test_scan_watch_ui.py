"""Focused tests for Scan's staging-only watcher UI."""

from __future__ import annotations

import queue
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx
from PIL import Image

from quill.apps import scan_watch_ui as ui
from quill.io.scanning.watched_folders import (
    CURRENT_SESSION,
    MANUAL_DELIVERY_PAUSED,
    SEPARATE_DOCUMENT,
    WatchedFolders,
)
from tests.wx_session import patch_call_after


@pytest.fixture(autouse=True)
def immediate_call_after(monkeypatch, request):
    if request.node.name == "test_callback_runs_after_modal_returns_and_does_not_acknowledge":
        return
    patch_call_after(monkeypatch)


@pytest.fixture
def worker(monkeypatch, tmp_path):
    results = queue.Queue()
    instance = ui._WatchWorker(tmp_path / "data", results.put)
    yield instance, results
    instance.close()
    instance.thread.join(timeout=5)


def result(results):
    return results.get(timeout=10)


def wait_until(predicate):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.02)
    pytest.fail("timed out waiting for watcher")


def auto_ready(tmp_path, *, paused=False):
    folder = tmp_path / "source"
    output = tmp_path / "output"
    folder.mkdir()
    output.mkdir()
    source = folder / "page.png"
    Image.new("RGB", (10, 10), "white").save(source)
    with WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, auto_output=output, process_existing=True)
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        assert backend.stage_once()
        item = backend.items("ready")[0]
        if paused:
            backend.pause()
    return source, output, item


def test_automatic_delivery_saves_and_acknowledges_off_gui_thread(monkeypatch, tmp_path):
    source, output, item = auto_ready(tmp_path)
    original = source.read_bytes()
    results = queue.Queue()
    delivery = ui.deliver_separate_document
    thread_ids = []

    def checked_delivery(*args):
        thread_ids.append(threading.get_ident())
        return delivery(*args)

    monkeypatch.setattr(ui, "deliver_separate_document", checked_delivery)
    worker = ui._WatchWorker(tmp_path / "data", results.put)
    try:
        assert not result(results)["error"]
        response = result(results)
        assert response["command"] == "automatic_delivery" and not response["error"]
        assert response["snapshot"]["items"][0].state == "acknowledged"
        assert (output / f"scan-{item.item_id}.qscan").is_file()
        assert source.read_bytes() == original
        assert thread_ids and all(ident != threading.get_ident() for ident in thread_ids)
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_automatic_current_session_delivery_is_sent_to_gui(monkeypatch, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    Image.new("RGB", (10, 10), "white").save(source / "page.png")
    data = tmp_path / "data"
    with WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(
            source,
            mode=CURRENT_SESSION,
            auto_current=True,
            process_existing=True,
        )
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        assert backend.stage_once()
    results = queue.Queue()
    worker = ui._WatchWorker(data, results.put)
    try:
        assert result(results)["command"] == "start"
        automatic = result(results)
        assert automatic["command"] == "automatic_delivery"
        assert automatic["delivery_item"].mode == CURRENT_SESSION
        assert not automatic["error"]
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_separate_delivery_remains_manual_by_default(monkeypatch, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    Image.new("RGB", (10, 10), "white").save(source / "page.png")
    data = tmp_path / "data"
    with WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(source, process_existing=True)
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        assert backend.stage_once()
    results = queue.Queue()
    worker = ui._WatchWorker(data, results.put)
    try:
        result(results)
        time.sleep(1.2)
        assert results.empty()
        worker.submit("refresh")
        snapshot = result(results)["snapshot"]
        assert snapshot["items"][0].state == "ready"
        assert not snapshot["items"][0].message
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_automatic_delivery_failure_requires_explicit_retry(monkeypatch, tmp_path):
    _, output, item = auto_ready(tmp_path)
    output.rmdir()
    results = queue.Queue()
    worker = ui._WatchWorker(tmp_path / "data", results.put)
    try:
        result(results)
        failure = result(results)
        assert "Automatic delivery failed" in failure["error"]
        assert failure["snapshot"]["items"][0].state == "ready"
        output.mkdir()
        time.sleep(1.2)
        assert results.empty()
        worker.submit("retry_delivery", item.item_id)
        assert not result(results)["error"]
        success = result(results)
        assert success["snapshot"]["items"][0].state == "acknowledged"
        assert (output / f"scan-{item.item_id}.qscan").is_file()
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_automatic_collision_is_preserved_and_failure_persists(monkeypatch, tmp_path):
    _, output, item = auto_ready(tmp_path)
    target = output / f"scan-{item.item_id}.qscan"
    target.write_bytes(b"existing document")
    results = queue.Queue()
    worker = ui._WatchWorker(tmp_path / "data", results.put)
    try:
        result(results)
        assert "Automatic delivery failed" in result(results)["error"]
        assert target.read_bytes() == b"existing document"
    finally:
        worker.close()
        worker.thread.join(timeout=5)
    with WatchedFolders(tmp_path / "data") as backend:
        assert backend.items("ready")[0].message.startswith("Automatic delivery failed:")
        assert not backend.items("acknowledged")


def test_automatic_retry_confirms_published_document_after_ack_failure(monkeypatch, tmp_path):
    _, output, item = auto_ready(tmp_path)
    acknowledge = WatchedFolders.acknowledge
    fail = [True]

    def interrupted(backend, item_id):
        if fail:
            fail.pop()
            raise OSError("acknowledgement interrupted")
        return acknowledge(backend, item_id)

    monkeypatch.setattr(WatchedFolders, "acknowledge", interrupted)
    results = queue.Queue()
    worker = ui._WatchWorker(tmp_path / "data", results.put)
    try:
        result(results)
        assert "acknowledgement interrupted" in result(results)["error"]
        target = output / f"scan-{item.item_id}.qscan"
        original = target.read_bytes()
        worker.submit("retry_delivery", item.item_id)
        assert not result(results)["error"]
        assert result(results)["snapshot"]["items"][0].state == "acknowledged"
        assert target.read_bytes() == original
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_manual_request_blocks_automatic_delivery_until_explicit_retry(monkeypatch, tmp_path):
    _, output, item = auto_ready(tmp_path, paused=True)
    results = queue.Queue()
    worker = ui._WatchWorker(tmp_path / "data", results.put)
    try:
        result(results)
        worker.submit("prepare_delivery", item.item_id, object())
        prepared = result(results)
        assert not prepared["error"]
        assert prepared["snapshot"]["items"][0].message == MANUAL_DELIVERY_PAUSED
        worker.submit("resume")
        assert not result(results)["error"]
        time.sleep(1.2)
        assert results.empty()
        assert not list(output.glob("*.qscan"))
        worker.submit("retry_delivery", item.item_id)
        assert not result(results)["error"]
        assert result(results)["snapshot"]["items"][0].state == "acknowledged"
    finally:
        worker.close()
        worker.thread.join(timeout=5)


def test_real_backend_adds_multiple_profiles_without_delivery(worker, tmp_path):
    watch, results = worker
    assert not result(results)["error"]
    first = tmp_path / "local"
    second = tmp_path / "synced"
    first.mkdir()
    second.mkdir()
    source = first / "page.pdf"
    source.write_bytes(b"source bytes")
    watch.submit(
        "add",
        first,
        {
            "mode": CURRENT_SESSION,
            "process_existing": True,
            "include_subfolders": True,
        },
    )
    added = result(results)
    assert not added["error"]
    assert "existing and new" in added["snapshot"]["profiles"][0]
    assert "including subfolders" in added["snapshot"]["profiles"][0]
    watch.submit(
        "add",
        second,
        {
            "mode": SEPARATE_DOCUMENT,
            "process_existing": False,
            "include_subfolders": False,
        },
    )
    added = result(results)
    assert not added["error"]
    assert len(added["snapshot"]["profiles"]) == 2
    assert "new only" in added["snapshot"]["profiles"][1]
    assert all("manual delivery" in row for row in added["snapshot"]["profiles"])
    assert source.read_bytes() == b"source bytes"


def test_missing_folder_failure_keeps_watcher_running(worker, tmp_path):
    watch, results = worker
    result(results)
    watch.submit("add", tmp_path / "missing", {"mode": CURRENT_SESSION})
    response = result(results)
    assert "Folder not added" in response["error"]
    assert "unavailable" in response["error"]
    assert response["snapshot"]["running"]
    assert not response["snapshot"]["profiles"]


def test_lock_contention_and_start_retry(monkeypatch, tmp_path):
    results = queue.Queue()
    path = tmp_path / "data"
    owner = WatchedFolders(path)
    watch = ui._WatchWorker(path, results.put)
    try:
        response = result(results)
        assert "already in use" in response["error"]
        assert response["snapshot"] is None
        owner.close()
        watch.submit("start")
        response = result(results)
        assert not response["error"]
        assert response["snapshot"]["running"]
    finally:
        owner.close()
        watch.close()
        watch.thread.join(timeout=5)


def test_missing_profile_prevents_start_and_can_be_retried(monkeypatch, tmp_path):
    results = queue.Queue()
    folder = tmp_path / "folder"
    folder.mkdir()
    data = tmp_path / "data"
    with WatchedFolders(data) as backend:
        backend.add_folder(folder)
    folder.rmdir()
    watch = ui._WatchWorker(data, results.put)
    try:
        response = result(results)
        assert "does not exist" in response["error"]
        assert "folder unavailable" in response["snapshot"]["profiles"][0]
        assert not response["snapshot"]["running"]
        folder.mkdir()
        watch.submit("start")
        response = result(results)
        assert not response["error"]
        assert response["snapshot"]["running"]
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_snapshot_exposes_unavailable_and_watch_error(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    with WatchedFolders(tmp_path / "data") as backend:
        profile = backend.add_folder(folder)
        backend.manager._record_error(profile.profile_id, OSError("permission denied"))
        row = ui._snapshot(backend)["profiles"][0]
        assert "permission denied" in row
        folder.rmdir()
        assert "folder unavailable" in ui._snapshot(backend)["profiles"][0]


def test_retry_real_failed_item_and_never_acknowledge(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    source = folder / "page.pdf"
    source.write_bytes(b"test")
    with WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        item = backend.items("queued")[0]
        source.unlink()
        for _ in range(3):
            with backend._db:
                backend._db.execute("UPDATE jobs SET not_before=0")
            assert backend.stage_once()
        item = backend.items("failed")[0]
        row = ui._item_label(item)
        assert str(source) in row and "failed" in row and item.message in row
        assert backend.retry(item.item_id)
        assert backend.items()[0].state == "queued"

        # A ready item remains ready even after repeated UI snapshots.
        source.write_bytes(b"another")
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        while backend.stage_once():
            pass
        ready = backend.items("ready")
        assert len(ready) == 1
        for _ in range(2):
            assert any(row.state == "ready" for row in ui._snapshot(backend)["items"])
        assert ready[0].staged_path.read_bytes() == b"another"
        assert source.read_bytes() == b"another"


def test_add_restart_failure_reports_saved_folder(monkeypatch, tmp_path):
    results = queue.Queue()

    class Backend:
        is_paused = False

        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=False, active_profile_ids=lambda: set())
            self.last_error = ""
            self.starts = 0

        def start(self):
            self.starts += 1
            if self.starts > 1:
                raise OSError("restart failed")
            self.manager.is_running = True

        def stop(self):
            self.manager.is_running = False

        def add_folder(self, *args, **kwargs):
            pass

        def profiles(self):
            return []

        def items(self):
            return []

        def close(self):
            pass

    watch = ui._WatchWorker(tmp_path, results.put, factory=Backend)
    try:
        result(results)
        watch.submit("add", tmp_path, {})
        response = result(results)
        assert "restart failed" in response["error"]
        assert "folder was saved" in response["error"]
        assert not response["snapshot"]["running"]
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_worker_retry_calls_retry_not_delivery(monkeypatch, tmp_path):
    results = queue.Queue()
    calls = []

    class Backend:
        is_paused = False

        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=True, active_profile_ids=lambda: set())
            self.last_error = ""

        def start(self):
            pass

        def profiles(self):
            return []

        def items(self):
            return []

        def retry(self, item_id):
            calls.append(item_id)
            return True

        def close(self):
            pass

    watch = ui._WatchWorker(tmp_path, results.put, factory=Backend)
    try:
        assert not result(results)["error"]
        watch.submit("retry", "failed-id")
        assert not result(results)["error"]
        assert calls == ["failed-id"]
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_worker_reports_saved_copy_removal_and_unavailable_item(monkeypatch, tmp_path):
    results = queue.Queue()

    class Backend:
        is_paused = False

        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=True, active_profile_ids=lambda: set())
            self.last_error = ""

        def start(self):
            pass

        def profiles(self):
            return []

        def items(self):
            return []

        def remove_saved_copy(self, item_id):
            return item_id == "saved"

        def close(self):
            pass

    watch = ui._WatchWorker(tmp_path, results.put, factory=Backend)
    try:
        assert not result(results)["error"]
        watch.submit("remove_saved_copy", "saved")
        response = result(results)
        assert not response["error"] and "source and queue record remain" in response["note"]
        watch.submit("remove_saved_copy", "missing")
        assert "No saved staged copy" in result(results)["error"]
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_pause_and_resume_watching(worker, tmp_path):
    watch, results = worker
    result(results)
    folder = tmp_path / "folder"
    folder.mkdir()
    watch.submit("add", folder, {"mode": CURRENT_SESSION})
    assert not result(results)["error"]
    watch.submit("pause")
    stopped = result(results)
    assert not stopped["error"]
    assert not stopped["snapshot"]["running"]
    assert stopped["snapshot"]["paused"]
    watch.submit("resume")
    assert result(results)["snapshot"]["running"]


def test_paused_watcher_stays_paused_at_next_launch(monkeypatch, tmp_path):
    results = queue.Queue()
    data = tmp_path / "data"
    first = ui._WatchWorker(data, results.put)
    second = None
    try:
        assert result(results)["snapshot"]["running"]
        first.submit("pause")
        assert not result(results)["snapshot"]["running"]
        first.close()
        first.thread.join(timeout=5)
        assert not first.thread.is_alive()
        second = ui._WatchWorker(data, results.put)
        response = result(results)
        assert not response["snapshot"]["running"]
        assert response["snapshot"]["paused"]
        second.submit("resume")
        assert result(results)["snapshot"]["running"]
    finally:
        first.close()
        if second is not None:
            second.close()
            second.thread.join(timeout=5)


def test_removing_profile_preserves_source_and_other_watch(worker, tmp_path):
    watch, results = worker
    result(results)
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    source = first / "page.pdf"
    source.write_bytes(b"original")
    watch.submit("add", first, {"mode": CURRENT_SESSION, "process_existing": True})
    profile_id = result(results)["snapshot"]["profile_ids"][0]
    watch.submit("add", second, {"mode": CURRENT_SESSION})
    result(results)
    watch.submit("remove", profile_id)
    response = result(results)
    assert not response["error"]
    assert response["snapshot"]["running"]
    assert profile_id not in response["snapshot"]["profile_ids"]
    assert source.read_bytes() == b"original"


def test_real_ready_delivery_request_keeps_item_and_source(monkeypatch, tmp_path):
    results = queue.Queue()
    folder = tmp_path / "folder"
    folder.mkdir()
    source = folder / "page.pdf"
    source.write_bytes(b"source")
    data = tmp_path / "data"
    with WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, mode=CURRENT_SESSION, process_existing=True)
        backend.poll_profile(profile)
        backend.poll_profile(profile)
        assert backend.stage_once()
        ready = backend.items("ready")[0]
    watch = ui._WatchWorker(data, results.put)
    try:
        result(results)
        watch.submit("prepare_delivery", ready.item_id, object())
        response = result(results)
        assert not response["error"]
        assert response["delivery_item"] == ready
        assert response["snapshot"]["items"][0].state == "ready"
        assert ready.staged_path.read_bytes() == b"source"
        assert source.read_bytes() == b"source"
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_stop_failure_is_reported_from_worker(monkeypatch, tmp_path):
    results = queue.Queue()
    calls = []

    class Backend:
        is_paused = False

        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=True, active_profile_ids=lambda: set())
            self.last_error = ""

        def start(self):
            calls.append(threading.get_ident())

        def stop(self):
            calls.append(threading.get_ident())
            raise OSError("stop failed")

        def profiles(self):
            return []

        def items(self):
            return []

        def close(self):
            pass

    watch = ui._WatchWorker(tmp_path, results.put, factory=Backend)
    try:
        result(results)
        watch.submit("stop")
        assert "stop failed" in result(results)["error"]
        assert calls and all(ident != threading.get_ident() for ident in calls)
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_pause_failure_warns_it_may_not_persist(monkeypatch, tmp_path):
    results = queue.Queue()

    class Backend:
        is_paused = False
        last_error = ""
        manager = SimpleNamespace(is_running=False, active_profile_ids=lambda: set())

        def __init__(self, _path):
            pass

        def start(self):
            pass

        def pause(self):
            raise OSError("read-only storage")

        def profiles(self):
            return []

        def items(self):
            return []

        def close(self):
            pass

    watch = ui._WatchWorker(tmp_path, results.put, factory=Backend)
    try:
        result(results)
        watch.submit("pause")
        error = result(results)["error"]
        assert "may resume after restart" in error and "read-only storage" in error
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_prepare_delivery_rechecks_ready_and_path_on_worker(monkeypatch, tmp_path):
    results = queue.Queue()
    staged = tmp_path / "staged.pdf"
    staged.write_bytes(b"staged")
    item = SimpleNamespace(item_id="id", state="ready", staged_path=staged)
    calls = []
    original_is_file = Path.is_file

    def checked_is_file(path):
        calls.append(("is_file", threading.get_ident()))
        return original_is_file(path)

    monkeypatch.setattr(Path, "is_file", checked_is_file)

    class Backend:
        is_paused = False

        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=True, active_profile_ids=lambda: set())
            self.last_error = ""
            self.ready = [item]

        def start(self):
            pass

        def profiles(self):
            return []

        def items(self, state=None):
            calls.append(("items", threading.get_ident()))
            return list(self.ready)

        def close(self):
            pass

    holder = []

    def factory(path):
        backend = Backend(path)
        holder.append(backend)
        return backend

    watch = ui._WatchWorker(tmp_path, results.put, factory=factory)
    try:
        result(results)
        token = object()
        watch.submit("prepare_delivery", "id", token)
        response = result(results)
        assert not response["error"]
        assert response["delivery_item"] is item and response["delivery_token"] is token
        assert calls and all(ident != threading.get_ident() for _, ident in calls)
        staged.unlink()
        watch.submit("prepare_delivery", "id", object())
        assert "staged copy is unavailable" in result(results)["error"]
        holder[0].ready.clear()
        watch.submit("prepare_delivery", "id", object())
        assert "no longer ready" in result(results)["error"]
    finally:
        watch.close()
        watch.thread.join(timeout=5)


def test_close_does_not_wait_or_deliver_late_callback(monkeypatch, tmp_path):
    entered, release, closed = threading.Event(), threading.Event(), threading.Event()
    results = queue.Queue()

    class Slow:
        def __init__(self, _path):
            self.manager = SimpleNamespace(is_running=False, active_profile_ids=lambda: set())
            self.last_error = ""

        def start(self):
            entered.set()
            release.wait(5)

        def profiles(self):
            return []

        def items(self):
            return []

        def close(self):
            closed.set()

    watch = ui._WatchWorker(tmp_path, results.put, factory=Slow)
    try:
        assert entered.wait(5)
        start = time.monotonic()
        watch.close()
        assert time.monotonic() - start < 0.5
        release.set()
        assert closed.wait(5)
        assert results.empty()
    finally:
        release.set()
        watch.thread.join(timeout=5)


def test_dialog_controls_and_retry_are_keyboard_accessible(wx_app, monkeypatch):
    class Worker:
        def __init__(self):
            self.commands = []

        def submit(self, *args):
            self.commands.append(args)

    worker = Worker()
    parent = wx.Frame(None)
    item = SimpleNamespace(
        item_id="id",
        source_path=Path("source.pdf"),
        mode=CURRENT_SESSION,
        state="failed",
        staged_path=None,
        attempts=3,
        message="copy failed",
    )
    snapshot = {
        "profiles": ["Folder A"],
        "profile_ids": ["folder-a"],
        "items": [item],
        "running": True,
        "backend_error": "",
    }
    dlg = ui.ScanWatchDialog(parent, worker, snapshot)
    try:
        assert "source.pdf" in dlg.items.GetString(0)
        assert "copy failed" in dlg.items.GetString(0)
        assert "manual delivery" in dlg.items.GetString(0)
        assert not dlg.deliver.IsEnabled()
        dlg.items.SetSelection(0)
        dlg._select_item(None)
        assert "copy failed" in dlg.details.GetValue()
        dlg._retry(None)
        assert ("retry", "id") in worker.commands
        dlg.profiles.SetSelection(0)
        monkeypatch.setattr(wx, "MessageBox", lambda *args, **kwargs: wx.YES)
        dlg._remove(None)
        assert ("remove", "folder-a") in worker.commands
        dlg.update_view(snapshot, "", "")
        assert dlg.profiles.GetSelection() == 0
        assert dlg.items.GetSelection() == 0
        add = ui._AddFolderDialog(dlg)
        try:
            add.folder.SetValue("some folder")
            add.existing.SetSelection(1)
            add.subfolders.SetValue(True)
            add.destination.SetSelection(1)
            path, options = add.values()
            assert path == "some folder"
            assert options == {
                "mode": SEPARATE_DOCUMENT,
                "process_existing": True,
                "include_subfolders": True,
            }
            assert not add.output.IsEnabled()
            add.automatic.SetValue(True)
            add._automatic_changed(None)
            assert add.output.IsEnabled()
            add.output.SetValue("chosen output")
            _, options = add.values()
            assert options["auto_output"] == Path("chosen output")
        finally:
            add.Destroy()
    finally:
        dlg.Destroy()
        parent.Destroy()


def test_delivery_dialog_validation_and_pause_controls(wx_app):
    class Worker:
        def __init__(self):
            self.commands = []

        def submit(self, *args):
            self.commands.append(args)

    parent = wx.Frame(None)
    worker = Worker()
    failed = SimpleNamespace(
        item_id="failed",
        source_path=Path("failed.pdf"),
        mode=CURRENT_SESSION,
        state="failed",
        staged_path=None,
        attempts=3,
        message="failed",
    )
    ready = SimpleNamespace(
        item_id="ready",
        source_path=Path("ready.pdf"),
        mode=CURRENT_SESSION,
        state="ready",
        staged_path=Path("staged.pdf"),
        attempts=1,
        message="",
    )
    snapshot = {
        "profiles": [],
        "items": [failed, ready],
        "running": True,
        "backend_error": "",
    }
    dlg = ui.ScanWatchDialog(parent, worker, snapshot, delivery_available=True)
    try:
        assert not dlg.deliver.IsEnabled()
        dlg.items.SetSelection(0)
        dlg._select_item(None)
        assert not dlg.deliver.IsEnabled()
        dlg.items.SetSelection(1)
        dlg._select_item(None)
        assert dlg.deliver.IsEnabled()
        dlg._request_delivery(None)
        assert not dlg.deliver.IsEnabled()
        assert worker.commands[-1][:2] == ("prepare_delivery", "ready")
        dlg._request_delivery(None)
        assert sum(command[0] == "prepare_delivery" for command in worker.commands) == 1
        dlg._stop(None)
        assert worker.commands[-1] == ("pause",)
        assert "Pausing" in dlg.status.GetLabel()
        labels = [
            child.GetLabel() for child in dlg.GetChildren() if isinstance(child, wx.StaticText)
        ]
        assert any("persists across launches" in label for label in labels)
    finally:
        dlg.Destroy()
        parent.Destroy()


def test_removing_saved_copy_requires_selection_and_confirmation(wx_app, monkeypatch):
    class Worker:
        def __init__(self):
            self.commands = []

        def submit(self, *args):
            self.commands.append(args)

    parent = wx.Frame(None)
    worker = Worker()
    item = SimpleNamespace(
        item_id="saved",
        source_path=Path("source.pdf"),
        mode=CURRENT_SESSION,
        state="acknowledged",
        staged_path=Path("staged.pdf"),
        attempts=1,
        message="",
    )
    snapshot = {"profiles": [], "items": [item], "running": True, "backend_error": ""}
    dlg = ui.ScanWatchDialog(parent, worker, snapshot)
    try:
        assert not dlg.remove_copy.IsEnabled()
        dlg.items.SetSelection(0)
        dlg._select_item(None)
        assert dlg.remove_copy.IsEnabled()
        monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.NO)
        dlg._remove_saved_copy(None)
        assert ("remove_saved_copy", "saved") not in worker.commands
        monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.YES)
        dlg._remove_saved_copy(None)
        assert worker.commands[-1] == ("remove_saved_copy", "saved")
    finally:
        dlg.Destroy()
        parent.Destroy()


def test_callback_runs_after_modal_returns_and_does_not_acknowledge(wx_app):
    order = []
    parent = wx.Frame(None)
    item = SimpleNamespace(
        item_id="ready",
        source_path=Path("ready.pdf"),
        mode=CURRENT_SESSION,
        state="ready",
        staged_path=Path("staged.pdf"),
        attempts=1,
        message="",
    )
    snapshot = {"profiles": [], "items": [item], "running": True, "backend_error": ""}

    class Host(ui.ScanWatchMixin):
        pass

    host = Host()

    class Worker:
        def __init__(self):
            self.closed = threading.Event()
            self.commands = []

        def submit(self, *args):
            self.commands.append(args)
            if args[0] == "prepare_delivery":
                wx.CallAfter(
                    host._scan_watch_result,
                    {
                        "command": "prepare_delivery",
                        "snapshot": snapshot,
                        "error": "",
                        "note": "",
                        "delivery_item": item,
                        "delivery_token": args[2],
                    },
                )

    worker = Worker()
    host._scan_watch_parent = parent
    host._scan_watch_worker = worker
    host._scan_watch_snapshot = snapshot
    host._scan_watch_error = ""
    host._scan_watch_dialog = None

    def deliver(selected):
        assert host._scan_watch_dialog is None
        order.append(("callback", selected))

    host._scan_watch_delivery_callback = deliver

    def select_and_request():
        dlg = host._scan_watch_dialog
        assert dlg.IsModal()
        dlg.items.SetSelection(0)
        dlg._select_item(None)
        dlg._request_delivery(None)

    try:
        wx.CallAfter(select_and_request)
        host.open_scan_watch_dialog()
        order.append(("returned", None))
        wx.Yield()
        assert order == [("returned", None), ("callback", item)]
        assert [command[0] for command in worker.commands] == ["refresh", "prepare_delivery"]
        assert item.state == "ready"
    finally:
        parent.Destroy()


def test_delivery_error_and_stale_dialog_request(wx_app, monkeypatch):
    errors = []
    monkeypatch.setattr(wx, "MessageBox", lambda *args: errors.append(args))
    parent = wx.Frame(None)
    token = object()
    item = SimpleNamespace(
        item_id="ready",
        source_path=Path("ready.pdf"),
        mode=CURRENT_SESSION,
        state="ready",
        staged_path=Path("staged.pdf"),
        attempts=1,
        message="",
    )
    snapshot = {"profiles": [], "items": [item], "running": True, "backend_error": ""}

    class Worker:
        def submit(self, *args):
            pass

    class Host(ui.ScanWatchMixin):
        pass

    host = Host()
    host._scan_watch_parent = parent
    host._scan_watch_snapshot = snapshot
    host._scan_watch_error = ""
    dlg = ui.ScanWatchDialog(parent, Worker(), snapshot, delivery_available=True)
    host._scan_watch_dialog = dlg
    try:
        dlg.items.SetSelection(0)
        dlg.delivery_token = token
        response = {
            "command": "prepare_delivery",
            "snapshot": snapshot,
            "error": "copy missing",
            "note": "",
            "delivery_item": None,
            "delivery_token": token,
        }
        host._scan_watch_result(response)
        assert errors and "copy missing" in errors[-1][0]
        assert dlg.delivery_token is None
        assert dlg.deliver.IsEnabled()
        assert dlg.delivery_item is None
        # A late response cannot act on a different dialog or show a stale error.
        host._scan_watch_result(response)
        assert len(errors) == 1
    finally:
        dlg.Destroy()
        parent.Destroy()


def test_callback_failure_is_reported_and_shutdown_cancels_pending(wx_app, monkeypatch):
    errors = []
    monkeypatch.setattr(wx, "MessageBox", lambda *args: errors.append(args))
    parent = wx.Frame(None)

    class Host(ui.ScanWatchMixin):
        pass

    host = Host()
    host._scan_watch_parent = parent
    worker = SimpleNamespace(closed=threading.Event())
    host._scan_watch_worker = worker
    item = object()

    def bad_callback(_item):
        raise RuntimeError("parent failed")

    try:
        host._deliver_scan_watch_item(worker, bad_callback, item)
        assert "parent failed" in errors[0][0]
        assert "remains in the queue" in errors[0][0]
        worker.closed.set()
        host._deliver_scan_watch_item(worker, bad_callback, item)
        assert len(errors) == 1
    finally:
        parent.Destroy()
