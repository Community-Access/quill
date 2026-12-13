"""Use Radio Audio Health buttons with controlled installers. No downloads."""

from concurrent.futures import Future
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import mpv_install
from quill.core.speech import ffmpeg, ffmpeg_install
from quill.ui import app_shell_components as components
from quill.ui.audio import mpv_engine
from quill.ui.radio import audio_health_dialog as health


@pytest.fixture
def repair(monkeypatch):
    monkeypatch.setattr(ffmpeg, "ffmpeg_available", lambda: False)
    monkeypatch.setattr(ffmpeg_install, "ffmpeg_install_supported", lambda: True)
    monkeypatch.setattr(mpv_engine, "find_libmpv", lambda: None)
    monkeypatch.setattr(mpv_install, "mpv_install_supported", lambda: True)
    wx = Mock(
        **dict.fromkeys(
            "DEFAULT_DIALOG_STYLE RESIZE_BORDER LEFT RIGHT ALL EXPAND ICON_ERROR OK".split(), 1
        )
    )
    wx.CallAfter.side_effect = lambda f, *args: f(*args)
    wx.ListBox.return_value.GetCount.return_value = 0
    buttons = {}

    def button(*args, label):
        result = Mock()
        buttons[label] = result
        return result

    wx.Button.side_effect = button
    monkeypatch.setattr(components, "wx", wx)
    for attr in ("dip_size", "apply_modal_ids", "apply_listbox_activation"):
        monkeypatch.setattr(health, attr, Mock())
    rows = [Mock(label=tool, severity="missing") for tool in ("FFmpeg", "mpv playback engine")]
    monkeypatch.setattr(health, "_rows", lambda host: ("Repair needed", rows))
    host = components.ComponentDownloadsMixin()
    host.frame = Mock()
    host._wx = wx
    host._safe_mode = False
    host._announce = Mock()
    host._show_message_box = Mock()
    pending = []

    def submit(name, work, **options):
        task = SimpleNamespace(name=name, future=Future(), **options)
        pending.append(task)
        return task

    host._task_manager = SimpleNamespace(submit=submit)

    def click(tool):
        def modal(dialog, title):
            control = next(b for label, b in buttons.items() if tool in label)
            control.Enable.assert_called_once_with(True)
            control.Bind.call_args.args[1](None)
            dialog.EndModal.assert_called_with(wx.ID_CLOSE)

        host._show_modal_dialog = modal
        health.show_audio_health(host)

    return host, pending, click


@pytest.mark.parametrize("tool", ["FFmpeg", "mpv"])
@pytest.mark.parametrize("outcome", ["done", "failed", "cancelled"])
def test_reopen_and_repeat_repair_then_retry(repair, tool, outcome):
    host, pending, click = repair
    click(tool)
    click(tool)
    assert len(pending) == 1
    assert "already" in host._announce.call_args.args[0]
    task = pending[0]
    if outcome == "cancelled":
        task.future.cancel()
    elif outcome == "failed":
        error = OSError("in use")
        task.future.set_exception(error)
        task.on_failure(task.name, error)
        host._show_message_box.assert_called_once()
    else:
        task.future.set_result(None)
        task.on_success(task.name, None)
    # The tool is still missing in this fixture, even after a successful task.
    click(tool)
    assert len(pending) == 2


def test_each_tool_has_its_own_repair(repair):
    _, pending, click = repair
    for _ in range(2):
        click("FFmpeg")
        click("mpv")
    assert [task.name for task in pending] == ["app-ffmpeg-install", "app-mpv-install"]


def test_running_repair_and_cancelled_queue_with_real_scheduler(repair, monkeypatch):
    from threading import Event

    from quill.stability import task_manager

    host, _, click = repair
    manager = host._task_manager = task_manager.TaskManager(max_workers=1)
    monkeypatch.setattr(task_manager, "call_ui_safely", lambda fn: fn())
    started, release = Event(), Event()

    def install(_progress):
        started.set()
        assert release.wait(15)

    monkeypatch.setattr(ffmpeg_install, "install_ffmpeg", install)
    mpv = Mock()
    monkeypatch.setattr(mpv_install, "install_mpv", mpv)
    try:
        click("FFmpeg")
        assert started.wait(10)
        click("FFmpeg")
        click("mpv")
        click("mpv")
        tasks = manager.snapshot()
        assert len(tasks) == 2
        queued = next(t for t in tasks if t.name == "app-mpv-install")
        assert manager.cancel(queued.operation_id)
        assert queued.future.cancelled()
        click("mpv")
        assert len(manager.snapshot()) == 2
    finally:
        release.set()
        manager.shutdown()
    mpv.assert_called_once()
