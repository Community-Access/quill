"""A cleared app shortcut stays off the menu label after a restart (finding #3031)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.keymap import load_keymap, save_keymap
from quill.core.keymap_query import commands_for_keystroke, duplicate_bindings
from quill.ui import keymap_editor
from quill.ui.app_shell import AppShellFrame
from quill.ui.keybinding_parse import KeybindingParseMixin
from quill.ui.keymap_editor import KeymapEditorMixin


class _Shell:
    """The three AppShellFrame methods the scenario runs, on a plain object."""

    _apply_app_keymap = AppShellFrame._apply_app_keymap
    _binding_for = AppShellFrame._binding_for
    _menu_label = AppShellFrame._menu_label

    def __init__(self) -> None:
        self.keymap = load_keymap()
        self._apply_app_keymap("radio")


def test_cleared_radio_pause_stays_off_the_menu_after_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    first = _Shell()
    assert first._menu_label("Pau&se", "radio.pause") == "Pau&se\tCtrl+Space"

    first.keymap["radio.pause"] = ""
    save_keymap(first.keymap)

    restarted = _Shell()
    assert restarted._binding_for("radio.pause") is None
    assert restarted._menu_label("Pau&se", "radio.pause") == "Pau&se"


class _RadioShortcutEditor(KeymapEditorMixin, KeybindingParseMixin, _Shell):
    """Radio's Keyboard Shortcuts editor path, minus the window around it.

    ``_apply_keymap_binding`` (the editor's save path), ``_binding_is_dispatchable``
    and the keybinding parsers are the real ones, run against the real wx module.
    Only the dialog answer and the live menu rebuild are stood in for.
    """

    def __init__(self, wx: Any) -> None:
        self._wx = wx
        self.settings = SimpleNamespace()
        self.questions: list[str] = []
        super().__init__()

    def _keymap_command_titles(self) -> dict[str, str]:
        return {"radio.pause": "Pause", "radio.mute_toggle": "Mute"}

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.questions.append(message)
        return int(self._wx.ID_YES)  # "Reassign it to Mute?" -- Yes

    def _set_status(self, _text: str) -> None:
        pass

    def _mark_keyboard_pack_custom(self) -> None:
        pass

    def _reload_shortcuts_from_keymap(self) -> None:
        pass


def test_reassigning_ctrl_space_clears_pause_and_survives_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_session_app: Any
) -> None:
    import wx

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    # Whether some other program on this machine has registered Ctrl+Space as a
    # system-wide hotkey is a fact about the machine, not about this fix.
    monkeypatch.setattr(keymap_editor, "claim_sentence", lambda _chord, _wx: "")

    editor = _RadioShortcutEditor(wx)
    assert editor._binding_for("radio.pause") == "Ctrl+Space"
    assert editor._apply_keymap_binding("radio.mute_toggle", "ctrl+space")
    # The conflict prompt names Pause. (The shared keymap also carries QUILL's
    # own Ctrl+Space, edit.select_sentence, so the editor unassigns that too --
    # existing behaviour of the shared keymap file, not something this fix adds.)
    assert len(editor.questions) == 1
    assert "already assigned to" in editor.questions[0] and "Pause" in editor.questions[0]
    assert editor.keymap["radio.pause"] == ""

    restarted = _Shell()  # reload from the temp profile, then apply Radio's keys
    assert restarted._binding_for("radio.pause") is None
    assert restarted._menu_label("Pau&se", "radio.pause") == "Pau&se"
    assert restarted._menu_label("&Mute", "radio.mute_toggle") == "&Mute\tCtrl+Space"
    assert commands_for_keystroke(restarted.keymap, "Ctrl+Space") == ["radio.mute_toggle"]
    assert "Ctrl+Space" not in duplicate_bindings(restarted.keymap)
