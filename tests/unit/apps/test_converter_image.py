"""Converter image workflow, using real wx windows and local images."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx
from PIL import Image

from quill.apps import converter_image


@pytest.fixture
def host(wx_session_app):
    frame = wx.Frame(None, title="Image test")
    panel = wx.Panel(frame)
    control = wx.ListBox(panel, choices=["Queue"])
    destination = wx.TextCtrl(panel)
    frame.Show()
    control.SetFocus()
    wx_session_app.Yield()
    state = SimpleNamespace(
        frame=frame,
        _list=control,
        _dest=destination,
        _busy=False,
        _cancel=None,
        _background_label="",
        messages=[],
        reports=[],
    )

    def begin(_label, cancel):
        state._busy = True
        state._cancel = cancel

    def finish(message, folder, **kwargs):
        state._busy = False
        state.reports.append((message, folder, kwargs))

    state._begin_work = begin
    state._finish_simple = finish
    state._announce = lambda message, **_kw: state.messages.append(message)
    state._set_status = lambda message: state.messages.append(message)
    state._show_message_box = lambda *_a: wx.YES
    yield state
    if state._busy and state._cancel:
        state._cancel.cancel()
    thread = getattr(state, "_work_thread", None)
    if thread:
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


def _choose_paths(monkeypatch, source: Path, output: Path, fmt: str) -> None:
    monkeypatch.setattr(converter_image, "_source", lambda _host: source)
    monkeypatch.setattr(converter_image, "_output", lambda *_args: output)

    def choose(_host, title, _message, choices):
        if title == "Choose image format":
            return next(i for i, label in enumerate(choices) if label.startswith(fmt + " "))
        if title == "Choose image frames":
            return 0
        if title == "Choose background color":
            return choices.index("Blue")
        raise AssertionError(title)

    monkeypatch.setattr(converter_image, "_choose", choose)


def test_real_workflow_confirms_losses_and_reports_result(
    host, wx_session_app, tmp_path: Path, monkeypatch
) -> None:
    source, output = tmp_path / "source.png", tmp_path / "result.jpg"
    first = Image.new("RGBA", (3, 2), (255, 0, 0, 100))
    second = Image.new("RGBA", (3, 2), (0, 0, 255, 180))
    first.save(source, save_all=True, append_images=[second], duration=[100, 200], loop=0)
    original = source.read_bytes()
    _choose_paths(monkeypatch, source, output, "JPEG")
    questions = []
    host._show_message_box = lambda text, title, style: (
        questions.append((text, title, style)) or wx.YES
    )
    thread_ids = []
    inspect = converter_image.inspect_image
    convert = converter_image.convert_image

    def inspect_worker(*args, **kwargs):
        thread_ids.append(threading.get_ident())
        return inspect(*args, **kwargs)

    def convert_worker(*args, **kwargs):
        thread_ids.append(threading.get_ident())
        return convert(*args, **kwargs)

    monkeypatch.setattr(converter_image, "inspect_image", inspect_worker)
    monkeypatch.setattr(converter_image, "convert_image", convert_worker)
    converter_image.open_dialog(host)
    _wait(host, wx_session_app)
    assert output.exists() and source.read_bytes() == original
    assert len(thread_ids) == 2 and all(t != threading.get_ident() for t in thread_ids)
    assert len(questions) == 2 and all(style & wx.NO_DEFAULT for _, _, style in questions)
    report, _, result = host.reports[-1]
    assert "metadata" in report.lower() and "first frame" in report and "flattened" in report
    assert "Background RGB: 0, 0, 255" in report
    assert result["made"] == output
    with Image.open(output) as converted:
        red, _, blue = converted.convert("RGB").getpixel((0, 0))
        assert blue > red


def test_declined_loss_and_existing_output_never_replace_files(
    host, wx_session_app, tmp_path: Path, monkeypatch
) -> None:
    source, output = tmp_path / "source.png", tmp_path / "result.jpg"
    Image.new("RGBA", (2, 2), (100, 20, 0, 50)).save(source)
    _choose_paths(monkeypatch, source, output, "JPEG")
    host._show_message_box = lambda *_a: wx.NO
    converter_image.open_dialog(host)
    _wait(host, wx_session_app)
    assert not output.exists() and "cancelled" in host.reports[-1][0].lower()
    output.write_bytes(b"existing")
    host._show_message_box = lambda *_a: wx.YES
    converter_image.open_dialog(host)
    _wait(host, wx_session_app)
    assert output.read_bytes() == b"existing"
    assert "failed" in host.reports[-1][0].lower()


def test_stop_during_inspection_never_publishes(host, wx_session_app, tmp_path, monkeypatch):
    source, output = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGB", (2, 2), "red").save(source)
    _choose_paths(monkeypatch, source, output, "PNG")
    started, release = threading.Event(), threading.Event()
    inspect = converter_image.inspect_image

    def wait_then_inspect(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return inspect(*args, **kwargs)

    monkeypatch.setattr(converter_image, "inspect_image", wait_then_inspect)
    converter_image.open_dialog(host)
    assert started.wait(5)
    host._cancel.cancel()
    release.set()
    _wait(host, wx_session_app)
    assert not output.exists()
    assert "stopped" in host.reports[-1][0].lower()


def test_native_choice_dialog_and_focus_restoration(host, wx_session_app, monkeypatch):
    seen = []

    def show(dialog, title):
        seen.append((title, dialog.GetEscapeId(), dialog.GetAffirmativeId()))
        dialog.SetSelection(1)
        return wx.ID_OK

    host._show_modal_dialog = show
    assert converter_image._choose(host, "Choose background color", "Color", ["White", "Blue"]) == 1
    assert seen == [("Choose background color", wx.ID_CANCEL, wx.ID_OK)]
    monkeypatch.setattr(converter_image, "_source", lambda _host: None)
    host._list.SetFocus()
    wx_session_app.Yield()
    converter_image.open_dialog(host)
    wx_session_app.Yield()
    assert wx.Window.FindFocus() == host._list


def test_unavailable_optional_format_is_explained_before_selection(host, tmp_path, monkeypatch):
    source = tmp_path / "source.png"
    Image.new("RGB", (1, 1)).save(source)
    monkeypatch.setattr(converter_image, "_source", lambda _host: source)
    monkeypatch.setattr(
        converter_image,
        "optional_format_notices",
        lambda: ("HEIF support is unavailable.",),
    )
    messages = []
    monkeypatch.setattr(
        converter_image,
        "_choose",
        lambda _host, _title, message, _choices: messages.append(message),
    )
    converter_image.open_dialog(host)
    assert "HEIF support is unavailable." in messages[0]


def test_approval_waits_until_converter_is_active(host, wx_session_app, tmp_path, monkeypatch):
    from quill.core.audio.convert import CancelToken
    from quill.core.image_convert import inspect_image, source_version

    source, output = tmp_path / "source.png", tmp_path / "result.jpg"
    Image.new("RGBA", (2, 2), (20, 30, 40, 100)).save(source)
    info = inspect_image(source, "JPEG")
    active = [False]
    monkeypatch.setattr(converter_image, "_active", lambda _host: active[0])
    questions = []
    host._show_message_box = lambda *args: questions.append(args) or wx.NO
    host._busy = True
    converter_image._approve(
        host, source, output, "JPEG", CancelToken(), host._list, info, False, source_version(source)
    )
    assert not questions
    assert "return to Converter" in host.messages[-1]
    active[0] = True
    event = wx.ActivateEvent(wx.wxEVT_ACTIVATE, True, host.frame.GetId())
    host.frame.GetEventHandler().ProcessEvent(event)
    _wait(host, wx_session_app)
    assert len(questions) == 1
    assert not output.exists()


def test_conversion_without_questions_does_not_move_focus(
    host, wx_session_app, tmp_path, monkeypatch
):
    from quill.core.audio.convert import CancelToken
    from quill.core.image_convert import inspect_image, source_version

    source, output = tmp_path / "source.png", tmp_path / "result.png"
    Image.new("RGB", (2, 2), "red").save(source)
    focus_calls = []
    monkeypatch.setattr(converter_image, "_active", lambda _host: False)
    monkeypatch.setattr(converter_image, "_focus", lambda control: focus_calls.append(control))
    host._busy = True
    converter_image._approve(
        host,
        source,
        output,
        "PNG",
        CancelToken(),
        host._list,
        inspect_image(source, "PNG"),
        False,
        source_version(source),
    )
    _wait(host, wx_session_app)
    assert output.exists()
    assert not focus_calls


@pytest.mark.machine_global
def test_real_converter_menu_routes_the_image_shortcut(wx_session_app, tmp_path, monkeypatch):
    from quill.apps import converter as app
    from quill.core import converter_settings

    monkeypatch.setattr(
        converter_settings, "settings_path", lambda _d=None: tmp_path / "settings.json"
    )
    monkeypatch.setattr(app, "_find_ffmpeg", lambda: None)
    calls = []
    monkeypatch.setattr(converter_image, "open_dialog", lambda host: calls.append(host))
    window = app.QuillConverterFrame()
    try:
        bar = window.frame.GetMenuBar()
        items = [
            item
            for index in range(bar.GetMenuCount())
            for item in bar.GetMenu(index).GetMenuItems()
            if not item.IsSeparator()
        ]
        matches = [item for item in items if "\tCtrl+Alt+Shift+I" in item.GetItemLabel()]
        assert len(matches) == 1
        assert "Convert an image" in matches[0].GetItemLabelText()
        assert wx.AcceleratorEntry().FromString(matches[0].GetItemLabel())
        event = wx.CommandEvent(wx.wxEVT_MENU, matches[0].GetId())
        window.frame.GetEventHandler().ProcessEvent(event)
        assert calls == [window]
    finally:
        window._ipc_timer.Stop()
        window._remove_tray_icon()
        window.frame.Destroy()
        wx_session_app.Yield()
