"""The shared Get mpv command reports a failed repair without exposing local paths."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import mpv_install, release_assets
from quill.ui import app_shell_components as components
from quill.ui.audio import mpv_engine


def test_get_mpv_command_reports_locked_install_without_promising_restart(monkeypatch, tmp_path):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(mpv_engine, "find_libmpv", lambda: None)
    monkeypatch.setattr(mpv_install, "mpv_install_supported", lambda: True)
    monkeypatch.setattr(mpv_install, "managed_mpv_dir", lambda: tmp_path)
    monkeypatch.setattr(
        release_assets, "fetch_component", Mock(side_effect=PermissionError("private folder"))
    )
    wx = SimpleNamespace(CallAfter=lambda fn, *args: fn(*args), ICON_ERROR=1, OK=2)
    monkeypatch.setattr(components, "wx", wx)
    host = components.ComponentDownloadsMixin()
    host._safe_mode = False
    host._task_manager = Mock()
    host._show_message_box = Mock()
    host._announce = Mock()

    host.download_mpv_component()
    request = host._task_manager.submit.call_args
    name, work = request.args
    assert name == "app-mpv-install"
    with pytest.raises(mpv_install.MpvInstallError) as caught:
        work()
    request.kwargs["on_failure"](name, caught.value)
    message, title, flags = host._show_message_box.call_args.args
    assert title == "Get mpv" and flags == wx.ICON_ERROR | wx.OK
    assert "folder permissions" in message
    assert "private folder" not in message
    assert all("Restart" not in call.args[0] for call in host._announce.call_args_list)
