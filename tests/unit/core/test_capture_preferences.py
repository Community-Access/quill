from types import SimpleNamespace

import pytest

from quill.core.capture_preferences import (
    HIDE_COMMAND,
    START_COMMAND,
    STOP_COMMAND,
    capture_hotkey_parts,
    configured_capture_bindings,
)


def test_only_supported_capture_commands_can_be_global_and_stop_setting_is_unchanged():
    settings = SimpleNamespace(
        global_hotkeys={
            STOP_COMMAND: " Ctrl+Alt+F8 ",
            START_COMMAND: "Ctrl+Alt+F9",
            "capture.record": "Ctrl+Alt+F10",
            "studio.record_status": "Ctrl+Alt+F11",
        }
    )
    assert configured_capture_bindings(settings) == {
        START_COMMAND: "Ctrl+Alt+F9",
        STOP_COMMAND: "Ctrl+Alt+F8",
    }


def test_no_default_global_capture_shortcut_or_malformed_settings():
    assert configured_capture_bindings(SimpleNamespace()) == {}
    assert configured_capture_bindings(SimpleNamespace(global_hotkeys=None)) == {}
    assert (
        configured_capture_bindings(
            SimpleNamespace(global_hotkeys={STOP_COMMAND: " ", HIDE_COMMAND: "None"})
        )
        == {}
    )


@pytest.mark.parametrize(
    "chord", ["R", "Shift+R", "Win+R", "Ctrl++R", "Ctrl+Ctrl+R", "Ctrl+F25", "Ctrl+;"]
)
def test_ambiguous_or_bare_shortcuts_are_not_claimed(chord):
    assert capture_hotkey_parts(chord) is None


def test_exact_windows_virtual_keys_are_derived():
    assert capture_hotkey_parts("Alt+Ctrl+F8") == (0x3, 0x77)
    assert capture_hotkey_parts("Ctrl+Shift+a") == (0x6, 0x41)
