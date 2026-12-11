"""Headless test of Capture's notification-area policy and fallback."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.fixture
def tray_module(monkeypatch, wx_call_after):
    wx = ModuleType("wx")
    wx.adv = ModuleType("wx.adv")
    wx.adv.TaskBarIcon = type("TaskBarIcon", (), {})
    wx.__dict__.update(CallAfter=Mock())  # fake module surface; the fixture owns dispatch
    dialogs = ModuleType("quill.ui.dialog_contract")
    dialogs.show_modal_dialog = Mock()
    monkeypatch.setitem(sys.modules, "wx", wx)
    wx_call_after()
    monkeypatch.setitem(sys.modules, "wx.adv", wx.adv)
    monkeypatch.setitem(sys.modules, "quill.ui.dialog_contract", dialogs)
    path = Path(__file__).resolve().parents[3] / "quill/apps/capture_tray.py"
    spec = importlib.util.spec_from_file_location("capture_tray_test_target", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def tray(tray_module):
    tray = tray_module.CaptureTray.__new__(tray_module.CaptureTray)
    tray.frame, tray.timer = Mock(), Mock()
    tray.owner = SimpleNamespace(
        _busy=False,
        _session=None,
        _muted=False,
        _hidden=False,
        _announce=Mock(),
        **{
            f"_{key}": Mock()
            for key in (
                "global_start",
                "stop",
                "check",
                "hide",
                "mute",
                "play",
                "toggle_pause",
                "mark",
            )
        },
        **{
            f"{key}_btn": SimpleNamespace(IsEnabled=Mock(return_value=True))
            for key in ("record", "stop", "check", "hide", "mute", "play", "pause", "trial")
        },
    )
    from quill.core.capture_state import state_word

    # The real one-word state the tray and the status bar share (no wx import:
    # this module runs against a stand-in wx).
    tray.owner._state_word = lambda: state_word(tray.owner)
    tray._closed, tray.minimize, tray.icon = False, False, None
    tray.restore = Mock()
    return tray


def test_minimize_button_requires_installed_icon(tray):
    tray._install = Mock(return_value=False)
    tray.hide()
    tray.frame.Hide.assert_not_called()
    tray.restore.assert_called_once_with()
    assert "System tray unavailable" in tray.owner._announce.call_args.args[0]


def test_minimize_keeps_session_and_reports_what_is_recording(tray):
    tray._install = Mock(return_value=True)
    session = tray.owner._session = SimpleNamespace(paused=False)
    tray.owner._hidden, tray.owner._muted = True, True
    tray.hide()
    tray.frame.Hide.assert_called_once_with()
    tray.timer.Start.assert_called_once_with(1500)
    assert tray.owner._session is session
    assert "Recording. Screen hidden. Microphone muted." in tray.owner._announce.call_args.args[0]


def test_native_menu_checks_availability_again_before_dispatch(tray):
    rows = {row[0]: row[1:] for row in tray.rows() if row}
    stop, enabled = rows["Sto&p and save"]
    assert enabled
    tray.owner.stop_btn.IsEnabled.return_value = False
    stop()
    tray.owner._stop.assert_not_called()


def test_exit_does_not_terminate_recording_or_finalization(tray):
    tray.owner._session = object()
    tray._exit()
    tray.owner._session = None
    tray.owner._busy = True
    tray._exit()
    tray.frame.Close.assert_not_called()
    tray.owner._busy = False
    tray._exit()
    tray.frame.Close.assert_called_once_with()


def test_taskbar_minimize_is_opt_in(tray):
    event = Mock()
    event.IsIconized.return_value = True
    tray.frame.IsIconized.return_value = True
    tray.hide = Mock()
    tray._on_iconize(event)
    tray.hide.assert_not_called()
    tray.minimize = True
    tray._on_iconize(event)
    tray.hide.assert_called_once_with()
    assert event.Skip.call_count == 2


def test_mark_this_moment_is_offered_only_while_recording(tray):
    rows = {row[0]: row[1:] for row in tray.rows() if row}
    mark, enabled = rows["Mar&k this moment"]
    assert not enabled
    tray.owner._session = SimpleNamespace(paused=False)
    rows = {row[0]: row[1:] for row in tray.rows() if row}
    mark, enabled = rows["Mar&k this moment"]
    assert enabled
    mark()
    tray.owner._mark.assert_called_once_with()


def test_mark_this_moment_is_not_offered_during_a_rehearsal(tray):
    """Review finding 10: Mark refuses in a rehearsal, so the tray must not offer it."""
    tray.owner._session = SimpleNamespace(paused=False)
    tray.owner._active_rehearsal = object()
    rows = {row[0]: row[1:] for row in tray.rows() if row}
    assert not rows["Mar&k this moment"][1]


def test_the_tray_says_saving_and_error(tray):
    tray.owner._busy, tray.owner._busy_task = True, "Save recording"
    assert tray._tip() == "QUILL Capture — Saving"
    assert tray._status() == "Saving the recording."
    tray.owner._busy, tray.owner._last_failure = False, "Save recording failed. Disk full."
    assert tray._tip() == "QUILL Capture — Error"
    assert tray._status().endswith("did not work: Save recording failed. Disk full.")
    tray.owner._last_failure = ""
    assert tray._tip() == "QUILL Capture — Ready"


def test_rehearse_is_in_the_tray_menu_and_rehearses(tray):
    rows = {row[0]: row[1:] for row in tray.rows() if row}
    rehearse, enabled = rows["R&ehearse checked setup"]
    assert enabled
    rehearse()
    tray.owner._global_start.assert_called_once_with(rehearsal=True)
