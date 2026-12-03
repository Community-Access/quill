"""Keyboard-first history file picker, workers and late-answer safety with real wx."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import wx

from quill.apps import converter_auphonic
from quill.apps import converter_auphonic_history_files as workers
from quill.core.publish import auphonic, auphonic_account, auphonic_history
from quill.core.publish.auphonic_history import HistoryEntry
from quill.core.publish.auphonic_history_download import DownloadResult
from quill.ui.converter_auphonic_history_dialog import AuphonicHistoryDialog
from tests.wx_session import patch_call_after


def _status():
    return auphonic.ProductionStatus(
        "U1",
        3,
        "Done",
        [
            {
                "filename": "voice.mp3",
                "format": "mp3",
                "size_string": "3 MB",
                "download_url": "https://auphonic.com/results/voice.mp3",
            },
            {
                "filename": "stats.json",
                "format": "json",
                "download_url": "https://auphonic.com/results/stats.json",
            },
        ],
    )


def _dialog(tmp_path, **kwargs):
    spoken = []
    dialog = AuphonicHistoryDialog(
        None,
        [
            HistoryEntry("U1", "First", out_dir=str(tmp_path)),
            HistoryEntry("U2", "Second", out_dir=str(tmp_path)),
        ],
        refresh=lambda callback: None,
        open_folder=lambda entry: "",
        remove=lambda entry: None,
        announce=spoken.append,
        **kwargs,
    )
    return dialog, spoken


def test_file_picker_is_explicit_and_keyboard_download_is_exact(wx_session_app, tmp_path):
    requested = []
    downloads = []
    dialog, spoken = _dialog(
        tmp_path,
        files=lambda entry, done: requested.append((entry, done)),
        download=lambda *args: downloads.append(args),
    )
    try:
        assert requested == downloads == []
        assert not dialog._all_btn.IsEnabled()
        dialog.request_files()
        requested[-1][1](_status(), "")
        assert dialog._files_list.GetCount() == 2
        assert "3 MB" in dialog._files_list.GetString(0)
        assert dialog._selected_btn.IsEnabled() and dialog._all_btn.IsEnabled()
        dialog._files_list.SetSelection(1)
        dialog._on_file_key(SimpleNamespace(GetKeyCode=lambda: wx.WXK_RETURN))
        assert downloads[-1][2] == [1]
        assert not dialog._all_btn.IsEnabled()
        dialog.stop_download()
        assert downloads[-1][3].is_set()
        downloads[-1][-1](DownloadResult(cancelled=True))
        assert "Download stopped" in spoken[-1]
        dialog.download_files(True)
        assert downloads[-1][2] == [0, 1]
        downloads[-1][-1](DownloadResult(files=[tmp_path / "voice.mp3"]))
        assert "1 file(s) saved" in spoken[-1]
    finally:
        dialog.Destroy()


def test_file_selection_and_close_invalidate_late_answers(wx_session_app, tmp_path):
    callbacks = []
    dialog, spoken = _dialog(tmp_path, files=lambda entry, done: callbacks.append(done))
    dialog.request_files()
    old = callbacks[-1]
    dialog._list.SetSelection(1)
    dialog._show_details()
    old(_status(), "")
    assert dialog._files_list.GetCount() == 0
    dialog.request_files()
    old = callbacks[-1]
    dialog.request_files()
    old(_status(), "")
    assert dialog._files_list.GetCount() == 0
    late = callbacks[-1]
    dialog.Destroy()
    before = list(spoken)
    late(_status(), "")
    assert spoken == before


def test_close_cancels_download_and_ignores_progress_and_completion(wx_session_app, tmp_path):
    downloads = []
    dialog, spoken = _dialog(
        tmp_path,
        files=lambda entry, done: done(_status(), ""),
        download=lambda *args: downloads.append(args),
    )
    dialog.request_files()
    dialog.download_files(True)
    _, _, _, cancel, progress, done = downloads[-1]
    dialog.Destroy()
    assert cancel.is_set()
    before = list(spoken)
    progress("late progress")
    done(DownloadResult(error="late failure"))
    assert spoken == before


def test_download_outcome_does_not_replace_another_productions_details(wx_session_app, tmp_path):
    downloads = []
    dialog, spoken = _dialog(
        tmp_path,
        files=lambda entry, done: done(_status(), ""),
        download=lambda *args: downloads.append(args),
    )
    try:
        dialog.request_files()
        dialog.download_files(False)
        dialog._list.SetSelection(1)
        dialog._show_details()
        downloads[-1][-1](DownloadResult(files=[tmp_path / "voice.mp3"]))
        assert "Production: Second" in dialog._details.GetValue()
        assert "Production: First" not in dialog._details.GetValue()
        assert dialog.entries()[0].files == [str(tmp_path / "voice.mp3")]
        assert "1 file(s) saved" in spoken[-1]
    finally:
        dialog.Destroy()


def test_pagination_retries_offsets_retains_selection_and_all_loaded_pages(
    wx_session_app, tmp_path
):
    requests = []
    dialog, spoken = _dialog(tmp_path, page=lambda offset, done: requests.append((offset, done)))
    try:
        assert not requests
        dialog._list.SetSelection(1)
        dialog.refresh()
        dialog.refresh()  # only one in flight
        assert len(requests) == 1 and requests[-1][0] == 0
        requests[-1][1](dialog.entries(), "First group.", True)
        assert dialog.selected().uuid == "U2"
        assert dialog._older_btn.IsEnabled()
        dialog.load_page(dialog._next_offset)
        assert requests[-1][0] == 100
        requests[-1][1](None, "Offline", False)
        assert dialog._next_offset == 100 and dialog._older_btn.IsEnabled()
        dialog.load_page(dialog._next_offset)
        requests[-1][1]([HistoryEntry("U3", "Third")], "Older group.", True)
        dialog.load_page(dialog._next_offset)
        assert requests[-1][0] == 200
        requests[-1][1]([HistoryEntry("U4", "Fourth")], "Final group.", False)
        assert [e.uuid for e in dialog.entries()] == ["U1", "U2", "U3", "U4"]
        assert dialog.selected().uuid == "U2"
        assert not dialog._older_btn.IsEnabled()
        assert "No more older productions" in spoken[-1]
        dialog.refresh()
        callback = requests[-1][1]
    finally:
        dialog.Destroy()
    before = list(spoken)
    callback([], "late result", False)
    assert spoken == before


def test_empty_failed_and_unfinished_files_do_not_enable_downloads(wx_session_app, tmp_path):
    callbacks = []
    dialog, spoken = _dialog(tmp_path, files=lambda entry, done: callbacks.append(done))
    try:
        for status, error in [
            (None, "Offline"),
            (auphonic.ProductionStatus("U1", 4, "Processing"), ""),
            (auphonic.ProductionStatus("U1", 3, "Done"), ""),
        ]:
            dialog.request_files()
            callbacks[-1](status, error)
            assert not dialog._all_btn.IsEnabled()
            assert dialog._files_list.GetCount() == 0
        assert "0 downloadable" in spoken[-1]
    finally:
        dialog.Destroy()


def test_files_worker_is_background_and_only_delivers_on_ui_thread(monkeypatch):
    queued = []
    ready = threading.Event()
    threads = []
    patch_call_after(monkeypatch, lambda fn, *args: (queued.append((fn, args)), ready.set()))
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "token")

    def fetch(token, uuid):
        threads.append(threading.current_thread())
        return _status()

    monkeypatch.setattr(auphonic, "production_status", fetch)
    answers = []
    workers.start_files(HistoryEntry("U1", "First"), lambda *args: answers.append(args))
    assert ready.wait(5)
    assert threads[0] is not threading.current_thread() and not answers
    callback, args = queued.pop()
    callback(*args)
    assert answers[0][0].output_files == _status().output_files
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "")
    workers.start_files(HistoryEntry("U1", "First"), lambda *args: answers.append(args))
    assert answers[-1][0] is None and "Sign in" in answers[-1][1]
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "token")
    workers.start_files(HistoryEntry("../bad", "Bad"), lambda *args: answers.append(args))
    assert "invalid" in answers[-1][1] and len(threads) == 1


def test_page_worker_merges_on_delivery_and_rejects_failures(monkeypatch, tmp_path):
    queued = []
    ready = threading.Event()
    offsets = []
    patch_call_after(monkeypatch, lambda fn, *args: (queued.append((fn, args)), ready.set()))
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "token")
    store = tmp_path / "history.json"
    entry = HistoryEntry("U1", "First")
    auphonic_history.save_history(store, [entry])

    def fetch(token, *, limit, offset):
        offsets.append((limit, offset))
        return [auphonic_account.RemoteProduction("U2", "Second", 3, "Done")]

    monkeypatch.setattr(auphonic_account, "list_productions", fetch)
    answers = []
    workers.start_page(store, tmp_path, 100, lambda *args: answers.append(args))
    assert ready.wait(5)
    auphonic_history.remove_entry(store, "U1")
    callback, args = queued.pop()
    callback(*args)
    assert offsets == [(100, 100)]
    assert [e.uuid for e in answers[0][0]] == ["U2"]
    assert answers[0][2] is False
    assert [e.uuid for e in auphonic_history.load_history(store)] == ["U2"]

    ready.clear()

    def offline(*args, **kwargs):
        raise auphonic.AuphonicError("Offline")

    monkeypatch.setattr(auphonic_account, "list_productions", offline)
    workers.start_page(store, tmp_path, 200, lambda *args: answers.append(args))
    assert ready.wait(5)
    callback, args = queued.pop()
    callback(*args)
    assert answers[-1][0] is None and "Offline" in answers[-1][1]
    assert [e.uuid for e in auphonic_history.load_history(store)] == ["U2"]


def test_download_worker_remembers_only_completed_files_without_changing_production_state(
    monkeypatch, tmp_path
):
    queued = []
    ready = threading.Event()
    patch_call_after(monkeypatch, lambda fn, *args: (queued.append((fn, args)), ready.set()))
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "token")
    store = tmp_path / "history.json"
    monkeypatch.setattr(auphonic_history, "history_path", lambda: store)
    entry = HistoryEntry("U1", "First", out_dir=str(tmp_path), state=auphonic_history.WAITING)
    auphonic_history.save_history(store, [entry])
    from quill.core.publish import auphonic_history_download

    completed = tmp_path / "voice.mp3"
    monkeypatch.setattr(
        auphonic_history_download,
        "download_files",
        lambda *args, **kwargs: DownloadResult(files=[completed], cancelled=True),
    )
    answers = []
    workers.start_download(
        entry, _status(), [0, 1], threading.Event(), lambda _: None, answers.append
    )
    assert ready.wait(5) and not answers
    callback, args = queued.pop()
    callback(*args)
    saved = auphonic_history.load_history(store)[0]
    assert saved.state == auphonic_history.WAITING
    assert saved.files == [str(completed)] and answers[0].cancelled
