"""Exercise the wx event entry point with a fake Windows registration boundary."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.capture_preferences import START_COMMAND, STOP_COMMAND
from quill.core.commands import CommandRegistry
from quill.ui import modal_stack


@pytest.fixture
def app(monkeypatch):
    wx = ModuleType("wx")
    wx.EVT_HOTKEY = 61
    monkeypatch.setitem(sys.modules, "wx", wx)
    path = Path(__file__).resolve().parents[3] / "quill/apps/capture_accessibility.py"
    spec = importlib.util.spec_from_file_location("capture_hotkeys_test_target", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    native = SimpleNamespace(register=Mock(return_value=True), unregister=Mock())
    monkeypatch.setattr(module, "capture_hotkeys", native)
    monkeypatch.setattr(module, "sys", SimpleNamespace(platform="win32"))
    owner = module.CaptureAccessibility()
    owner.frame = Mock()
    owner.frame.GetHandle.return_value = 511
    owner._safe_mode = True  # skip sound setup; unrelated to shortcut registration
    owner._init_capture_accessibility()
    owner._safe_mode = False
    owner.settings = SimpleNamespace(
        global_hotkeys={START_COMMAND: "Ctrl+Alt+F8", STOP_COMMAND: "Ctrl+Alt+F9"}
    )
    owner._checked_request = None
    owner._session = None
    owner._record_starting = owner._busy = False
    owner._start = Mock()
    owner._announce = Mock()
    owner._request = Mock(return_value="reviewed display A")
    owner.commands = CommandRegistry()
    owner.commands.try_register(START_COMMAND, "Start checked setup", owner._global_start)
    owner.commands.try_register(STOP_COMMAND, "Stop", Mock())
    return owner, native, module


def press(owner, command):
    event = Mock()
    event.GetId.return_value = owner._capture_hotkey_ids[command]
    owner.frame.Bind.call_args.args[1](event)
    return event


def test_start_event_needs_an_exact_review_and_never_restores_the_window(app):
    owner, native, _module = app
    owner._reload_global_hotkeys()
    assert native.register.call_args.args[0] == 511
    press(owner, START_COMMAND)
    owner._start.assert_not_called()
    assert "Check the current sources" in owner._announce.call_args.args[0]

    owner._checked_request = "reviewed display A"
    owner._request.return_value = "unreviewed desktop"
    press(owner, START_COMMAND)
    owner._start.assert_not_called()

    owner._request.return_value = owner._checked_request
    dialog = object()
    modal_stack.stack_of(owner).push(dialog)
    press(owner, START_COMMAND)
    owner._start.assert_not_called()
    modal_stack.stack_of(owner).pop(dialog)
    press(owner, START_COMMAND)
    owner._start.assert_called_once_with(rehearsal=False)
    owner.frame.Show.assert_not_called()
    owner.frame.Raise.assert_not_called()


def test_stop_registers_only_for_live_take_and_does_not_remove_other_keys(app):
    owner, native, _module = app
    owner._reload_global_hotkeys()
    press(owner, STOP_COMMAND).Skip.assert_called_once_with()
    owner._activate_capture_stop()
    press(owner, STOP_COMMAND)
    owner.commands.get(STOP_COMMAND).handler.assert_called_once_with()
    owner._release_capture_stop()
    native.unregister.assert_called_once_with(511, owner._capture_hotkey_ids[STOP_COMMAND])
    press(owner, STOP_COMMAND).Skip.assert_called_once_with()
    assert START_COMMAND in owner._capture_hotkey_map.values()


def test_hold_repeat_is_disabled_in_the_native_registration_call(monkeypatch):
    from quill.platform.windows import capture_hotkeys

    api = Mock(return_value=1)
    monkeypatch.setattr(capture_hotkeys, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(
        capture_hotkeys.ctypes,
        "windll",
        SimpleNamespace(
            user32=SimpleNamespace(RegisterHotKey=api),
        ),
        raising=False,
    )
    assert capture_hotkeys.register(511, 0x4300, 0x2, 0x77)
    api.assert_called_once_with(511, 0x4300, 0x4002, 0x77)


def test_conflicting_settings_leave_old_hotkeys_available(app, monkeypatch):
    owner, native, _module = app
    import quill.core.settings as settings

    monkeypatch.setattr(
        settings,
        "load_settings",
        lambda: SimpleNamespace(global_hotkeys=dict(owner.settings.global_hotkeys)),
    )
    save = Mock()
    monkeypatch.setattr(settings, "save_settings", save)
    import quill.core.family_chords as family

    monkeypatch.setattr(family, "snapshot_chords", lambda: [])
    monkeypatch.setattr(family, "show_hide_key_problem", lambda *args, **kwargs: "")
    dialog = ModuleType("quill.ui.global_hotkeys_dialog")
    dialog.GlobalHotkeysDialog = lambda *args, **kwargs: SimpleNamespace(
        show=lambda: {START_COMMAND: "Ctrl+Alt+F10"}
    )
    monkeypatch.setitem(sys.modules, "quill.ui.global_hotkeys_dialog", dialog)
    owner._show_modal_dialog = Mock()
    native.register.side_effect = lambda _hwnd, _event, _flags, key: key != 0x79
    owner._reload_global_hotkeys()
    owner._configure_capture_hotkeys()

    save.assert_not_called()
    assert owner.settings.global_hotkeys[START_COMMAND] == "Ctrl+Alt+F8"
    assert START_COMMAND in owner._capture_hotkey_map.values()
    assert "Saved shortcuts were not changed" in owner._announce.call_args.args[0]


def test_safe_mode_never_registers_a_global_binding(app):
    owner, native, _module = app
    owner._safe_mode = True
    owner._reload_global_hotkeys()
    owner._activate_capture_stop()
    native.register.assert_not_called()


@pytest.mark.parametrize("fails", [False, True])
def test_shortcut_save_keeps_live_settings_and_restores_them_if_write_fails(
    app, monkeypatch, fails
):
    from quill.core import family_chords, live_settings, settings

    owner, _native, _module = app
    owner.settings = live = settings.Settings()
    original = {START_COMMAND: "Ctrl+Alt+F8", "other.feature": "Ctrl+Alt+F5"}
    live.global_hotkeys = original.copy()
    live.datalab_paginate = True  # unrelated in-memory edit must not be replaced
    disk = settings.Settings()
    disk.global_hotkeys = {"sibling.new_key": "Ctrl+Alt+F7"}
    monkeypatch.setattr(live_settings, "_owners", [])
    live_settings.register(owner)
    monkeypatch.setattr(settings, "load_settings", lambda: disk)
    writer = Mock(side_effect=OSError("read only") if fails else None)
    monkeypatch.setattr(settings, "save_settings", writer)
    monkeypatch.setattr(family_chords, "snapshot_chords", lambda: [])
    monkeypatch.setattr(family_chords, "show_hide_key_problem", lambda *args, **kwargs: "")
    dialog = ModuleType("quill.ui.global_hotkeys_dialog")
    dialog.GlobalHotkeysDialog = lambda *args, **kwargs: SimpleNamespace(
        show=lambda: {START_COMMAND: "Ctrl+Alt+F10"}
    )
    monkeypatch.setitem(sys.modules, "quill.ui.global_hotkeys_dialog", dialog)
    owner._show_modal_dialog = Mock()

    owner._configure_capture_hotkeys()
    writer.assert_called_once_with(live)
    assert owner.settings is live and live.datalab_paginate
    assert live.global_hotkeys == (
        original
        if fails
        else {
            **original,
            START_COMMAND: "Ctrl+Alt+F10",
            **disk.global_hotkeys,
        }
    )
    assert START_COMMAND in owner._capture_hotkey_map.values()
