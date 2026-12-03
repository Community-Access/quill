"""Converter's local document workflow: offline, cooperatively cancellable and non-destructive."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx

from quill.apps import converter_local_documents as local_documents
from quill.core import convert_formats
from quill.core.converter_documents import DocumentResult
from quill.core.external_tools import get_external_tool_status


@pytest.fixture
def host(wx_session_app):
    frame = wx.Frame(None, title="Local document test")
    panel = wx.Panel(frame)
    control = wx.ListBox(panel, choices=["Queue"])
    frame.Show()
    control.SetFocus()
    wx_session_app.Yield()
    state = SimpleNamespace(
        frame=frame,
        _list=control,
        _busy=False,
        _cancel=None,
        _background_label="",
        _batch_counts=None,
        _work_thread=None,
        _tray_icon=None,
        messages=[],
        statuses=[],
    )

    def begin(_label, cancel, **_kwargs):
        state._busy = True
        state._cancel = cancel

    def end():
        state._busy = False
        state._cancel = None

    state._begin_work = begin
    state._end_work = end
    state._note_progress = lambda text, *_args: state.statuses.append(text)
    state._set_status = lambda text: state.statuses.append(text)
    state._announce = lambda text, **_kwargs: state.messages.append(text)
    yield state
    if state._cancel is not None:
        state._cancel.cancel()
    thread = state._work_thread
    if thread is not None:
        thread.join(timeout=10)
    frame.Destroy()
    wx_session_app.Yield()


def _wait(host, app) -> None:
    limit = time.monotonic() + 10
    while host._busy and time.monotonic() < limit:
        app.Yield()
        time.sleep(0.01)
    app.Yield()
    assert not host._busy


def test_available_outputs_excludes_pdf_and_includes_runtime_formats(monkeypatch):
    monkeypatch.setattr(
        convert_formats, "runtime_output_formats", lambda: ["pdf", "docx", "gfm", "customfmt"]
    )
    outputs = local_documents._available_outputs()
    assert [item.token for item in outputs] == ["gfm", "docx", "customfmt"]
    assert all(item.token != "pdf" for item in outputs)


def test_missing_pandoc_is_explained_without_opening_a_picker(host, monkeypatch):
    monkeypatch.setattr(
        local_documents, "get_external_tool_status", lambda _name: SimpleNamespace(installed=False)
    )
    monkeypatch.setattr(
        local_documents, "_pick_sources", lambda _host: pytest.fail("picker must not open")
    )
    local_documents.open_dialog(host)
    message = host.messages[-1]
    assert "Pandoc" in message and "not installed" in message
    assert "No files were sent or changed" in message


def test_batch_runs_off_ui_thread_and_reports_each_file(
    host, wx_session_app, tmp_path: Path, monkeypatch
) -> None:
    if not get_external_tool_status("pandoc").installed:
        pytest.skip("Pandoc is not installed")
    if "docx" not in convert_formats.runtime_output_formats():
        pytest.skip("Pandoc does not provide the docx writer")
    sources = [tmp_path / "first.md", tmp_path / "second.md"]
    sources[0].write_text("# First\n\n![missing](missing.png)", encoding="utf-8")
    sources[1].write_text("# Second", encoding="utf-8")
    originals = [path.read_bytes() for path in sources]
    worker_threads: list[int] = []
    convert = local_documents.convert_document

    def convert_on_worker(*args, **kwargs):
        worker_threads.append(threading.get_ident())
        return convert(*args, **kwargs)

    monkeypatch.setattr(local_documents, "convert_document", convert_on_worker)
    local_documents._run(host, sources, "docx", tmp_path)
    _wait(host, wx_session_app)

    assert all(thread != threading.get_ident() for thread in worker_threads)
    assert (tmp_path / "first-converted.docx").is_file()
    assert (tmp_path / "second-converted.docx").is_file()
    assert [path.read_bytes() for path in sources] == originals
    assert "Converted: " + str(sources[0]) in host._last_report
    assert "Converted: " + str(sources[1]) in host._last_report
    assert "missing.png" in host._last_report
    assert "Converted: 2; failed: 0" in host._last_report
    assert "PDF input and output are not supported" in host._last_report
    assert "Scribe for Documents is a separate online alternative" in host._last_report


def test_document_warning_names_pdf_limits_and_online_alternative(host) -> None:
    messages = []
    host._show_message_box = lambda text, *_args: messages.append(text) or wx.YES

    assert local_documents._confirm_limits(host)
    assert "PDF input and output are not supported" in messages[0]
    assert "Scribe for Documents is a separate online alternative" in messages[0]
    assert "scanned PDFs need OCR" not in messages[0]


def test_shutdown_suppresses_queued_document_callbacks(host, wx_call_after) -> None:
    cancel = local_documents._CancellationEvent()
    callbacks = wx_call_after(lambda *_args: None)
    cancel.request_shutdown()

    local_documents._call_ui(host, cancel, local_documents._finish, "report", Path("."), 0, 0, 0)
    local_documents._deliver_ui(host, cancel, lambda _host: pytest.fail("late callback ran"), ())

    assert callbacks.calls == []


def test_worker_posts_without_touching_window(host, monkeypatch, wx_call_after) -> None:
    cancel = local_documents._CancellationEvent()
    posted = wx_call_after(lambda *_args: None)
    window_checks = []
    monkeypatch.setattr(local_documents, "_alive", lambda _host: window_checks.append(True))
    worker = threading.Thread(target=local_documents._call_ui, args=(host, cancel, lambda _: None))
    worker.start()
    worker.join()
    assert len(posted.calls) == 1
    assert window_checks == []


@pytest.mark.parametrize("cancel_at", ["format", "folder", "none"])
def test_format_choices_restore_initiating_focus_on_cancel_or_finish(
    host, wx_session_app, monkeypatch, tmp_path: Path, cancel_at: str
) -> None:
    other = wx.Button(host.frame, label="Other control")
    host._list.SetFocus()
    wx_session_app.Yield()
    initiating_focus = wx.Window.FindFocus()
    active = [True]
    monkeypatch.setattr(local_documents, "_active", lambda _host: active[0])
    formats = [convert_formats.ConvertFormat("docx", "Word document", ".docx")]
    sources = [tmp_path / "source.md"]
    cancel = local_documents._CancellationEvent()
    host._busy = True
    host._cancel = cancel

    def pick_output(*_args):
        other.SetFocus()
        return None if cancel_at == "format" else "docx"

    def pick_folder(*_args):
        other.SetFocus()
        return None if cancel_at == "folder" else tmp_path

    monkeypatch.setattr(local_documents, "_pick_output", pick_output)
    monkeypatch.setattr(local_documents, "_pick_folder", pick_folder)
    started = []
    monkeypatch.setattr(local_documents, "_run", lambda *_args: started.append(True))
    local_documents._after_format_probe(host, sources, cancel, formats, None, initiating_focus)
    wx_session_app.Yield()

    assert wx.Window.FindFocus() == initiating_focus
    assert not host._busy
    assert started == ([True] if cancel_at == "none" else [])


def test_format_choices_wait_until_converter_is_active(
    host, wx_session_app, monkeypatch, tmp_path: Path
) -> None:
    calls = []
    active = [False]
    monkeypatch.setattr(local_documents, "_active", lambda _host: active[0])
    monkeypatch.setattr(
        local_documents, "_pick_output", lambda *_args: calls.append("format") or None
    )
    cancel = local_documents._CancellationEvent()
    host._busy = True
    host._cancel = cancel
    sources = [tmp_path / "source.md"]
    formats = [convert_formats.ConvertFormat("docx", "Word document", ".docx")]

    local_documents._after_format_probe(host, sources, cancel, formats, None, host._list)
    assert calls == []
    assert host._busy
    assert "Return to Converter" in host.statuses[-1]
    assert "Return to Converter" in host.messages[-1]

    active[0] = True
    event = wx.ActivateEvent(wx.wxEVT_ACTIVATE, True, host.frame.GetId())
    host.frame.GetEventHandler().ProcessEvent(event)
    wx_session_app.Yield()
    assert calls == ["format"]
    assert wx.Window.FindFocus() == host._list


def test_cancelled_probe_does_not_move_focus_when_inactive(host, monkeypatch, tmp_path) -> None:
    cancel = local_documents._CancellationEvent()
    cancel.cancel()
    host._busy = True
    host._cancel = cancel
    monkeypatch.setattr(local_documents, "_active", lambda _host: False)
    monkeypatch.setattr(local_documents, "_focus", lambda _focus: pytest.fail("focus moved"))

    local_documents._after_format_probe(
        host, [tmp_path / "source.md"], cancel, [], None, host._list
    )

    assert not host._busy
    assert "Stopped before conversion" in host.messages[-1]


def test_stop_keeps_finished_file_and_reports_unstarted_files(
    host, wx_session_app, tmp_path: Path, monkeypatch
) -> None:
    sources = [tmp_path / f"source-{index}.md" for index in range(3)]
    calls: list[Path] = []

    def convert_one(source, output, _writer, *, cancel=None):
        calls.append(source)
        if len(calls) == 1:
            cancel.cancel()
        return DocumentResult(output, ())

    monkeypatch.setattr(local_documents, "convert_document", convert_one)
    local_documents._run(host, sources, "docx", tmp_path)
    _wait(host, wx_session_app)

    assert calls == sources[:1]
    assert "Converted: " + str(sources[0]) in host._last_report
    assert all(f"Not started (stopped): {source}" in host._last_report for source in sources[1:])
    assert "Converted: 1; failed: 0; stopped or not started: 2" in host._last_report


@pytest.mark.machine_global
def test_converter_file_menu_routes_local_document_conversion(
    wx_session_app, tmp_path: Path, monkeypatch
) -> None:
    from quill.apps import converter as converter_app
    from quill.core import converter_settings

    monkeypatch.setattr(
        converter_settings, "settings_path", lambda _directory=None: tmp_path / "settings.json"
    )
    monkeypatch.setattr(converter_app, "_find_ffmpeg", lambda: None)
    calls = []
    monkeypatch.setattr(local_documents, "open_dialog", lambda host: calls.append(host))
    window = converter_app.QuillConverterFrame()
    try:
        menu_bar = window.frame.GetMenuBar()
        items = [
            item
            for index in range(menu_bar.GetMenuCount())
            for item in menu_bar.GetMenu(index).GetMenuItems()
            if not item.IsSeparator()
        ]
        matches = [item for item in items if "\tAlt+Shift+F5" in item.GetItemLabel()]
        assert len(matches) == 1
        assert "Convert documents Locally" in matches[0].GetItemLabelText()
        assert wx.AcceleratorEntry().FromString(matches[0].GetItemLabel())
        event = wx.CommandEvent(wx.wxEVT_MENU, matches[0].GetId())
        window.frame.GetEventHandler().ProcessEvent(event)
        assert calls == [window]
    finally:
        window._ipc_timer.Stop()
        window._remove_tray_icon()
        window.frame.Destroy()
        wx_session_app.Yield()
