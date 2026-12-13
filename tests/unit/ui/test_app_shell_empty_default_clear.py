"""A cleared app chord stays cleared when the editor default is empty (#3031, #4362).

Twelve commands ship ``""`` in ``DEFAULT_KEYMAP`` and a chord in ``APP_KEYMAPS``.
``keymap.json`` is a delta against ``DEFAULT_KEYMAP``, so clearing one of them
used to write nothing, and the next launch put the app chord back. #4351 fixed
every other shape of command; these twelve are the remainder.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.keymap import DEFAULT_KEYMAP, load_keymap, reset_keymap, save_keymap
from quill.core.keymap_query import commands_for_keystroke, duplicate_bindings
from quill.ui import keymap_editor
from quill.ui.app_shell import AppShellFrame
from quill.ui.keybinding_parse import KeybindingParseMixin
from quill.ui.keymap_editor import KeymapEditorMixin

# (command, app, its app chord, the command the user moves that chord to)
EMPTY_DEFAULT_APP_CHORDS = [
    pytest.param("radio.play_favorite_1", "radio", "Alt+1", "radio.mute_toggle", id="fav1"),
    pytest.param("radio.play_favorite_2", "radio", "Alt+2", "radio.mute_toggle", id="fav2"),
    pytest.param("radio.play_favorite_3", "radio", "Alt+3", "radio.mute_toggle", id="fav3"),
    pytest.param("radio.play_favorite_4", "radio", "Alt+4", "radio.mute_toggle", id="fav4"),
    pytest.param("radio.play_favorite_5", "radio", "Alt+5", "radio.mute_toggle", id="fav5"),
    pytest.param("radio.play_favorite_6", "radio", "Alt+6", "radio.mute_toggle", id="fav6"),
    pytest.param("radio.play_favorite_7", "radio", "Alt+7", "radio.mute_toggle", id="fav7"),
    pytest.param("radio.play_favorite_8", "radio", "Alt+8", "radio.mute_toggle", id="fav8"),
    pytest.param("radio.play_favorite_9", "radio", "Alt+9", "radio.mute_toggle", id="fav9"),
    pytest.param("radio.play_favorite_10", "radio", "Alt+0", "radio.mute_toggle", id="fav10"),
    pytest.param("radio.sound_enhancements", "radio", "Ctrl+E", "radio.mute_toggle", id="radio-se"),
    pytest.param(
        "podcasts.player_information", "cast", "Ctrl+I", "podcasts.stop", id="cast-player-info"
    ),
]


def test_the_twelve_are_exactly_the_empty_default_app_chords() -> None:
    """The list above is the issue's regeneration rule, so it cannot go stale."""
    expected = {
        (command_id, app_id, chord)
        for app_id, bindings in APP_KEYMAPS.items()
        for command_id, chord in bindings.items()
        if DEFAULT_KEYMAP.get(command_id) == "" and chord.strip()
    }
    listed = {tuple(p.values[:3]) for p in EMPTY_DEFAULT_APP_CHORDS}
    assert listed == expected


class _Shell:
    """The AppShellFrame keymap methods a launch runs, on a plain object."""

    _apply_app_keymap = AppShellFrame._apply_app_keymap
    _binding_for = AppShellFrame._binding_for
    _menu_label = AppShellFrame._menu_label

    def __init__(self, app_id: str) -> None:
        self.keymap = load_keymap()
        self._apply_app_keymap(app_id)


class _ShortcutEditor(KeymapEditorMixin, KeybindingParseMixin, _Shell):
    """An app's Keyboard Shortcuts editor save path, minus the window around it."""

    def __init__(self, wx: Any, app_id: str) -> None:
        self._wx = wx
        self.settings = SimpleNamespace()
        self.questions: list[str] = []
        super().__init__(app_id)

    def _keymap_command_titles(self) -> dict[str, str]:
        return {}

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.questions.append(message)
        return int(self._wx.ID_YES)  # "Reassign it?" -- Yes

    def _set_status(self, _text: str) -> None:
        pass

    def _mark_keyboard_pack_custom(self) -> None:
        pass

    def _reload_shortcuts_from_keymap(self) -> None:
        pass


@pytest.fixture
def editor_factory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_session_app: Any) -> Any:
    import wx

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    # Whether another program holds a chord system-wide is a fact about the
    # machine, not about this fix.
    monkeypatch.setattr(keymap_editor, "claim_sentence", lambda _chord, _wx: "")
    return lambda app_id: _ShortcutEditor(wx, app_id)


@pytest.mark.parametrize(("command_id", "app_id", "chord", "target"), EMPTY_DEFAULT_APP_CHORDS)
def test_untouched_inherits_and_reassigned_stays_cleared_after_restart(
    editor_factory: Any, command_id: str, app_id: str, chord: str, target: str
) -> None:
    title = "&Command"
    editor = editor_factory(app_id)
    assert editor._binding_for(command_id) == chord

    # Untouched: an unrelated edit saves the keymap, and after a restart the
    # command still inherits its app chord.
    assert editor._apply_keymap_binding("app.dictate_here", "Ctrl+Alt+Shift+F11")
    untouched = _Shell(app_id)
    assert untouched._binding_for(command_id) == chord
    assert untouched._menu_label(title, command_id) == f"{title}\t{chord}"

    # Cleared the way a listener clears it: the chord is moved to another command.
    editor = editor_factory(app_id)
    assert editor._apply_keymap_binding(target, chord)
    assert editor.keymap[command_id] == ""

    restarted = _Shell(app_id)
    assert restarted._binding_for(command_id) is None
    assert restarted._menu_label(title, command_id) == title
    assert restarted._binding_for(target) == chord
    assert commands_for_keystroke(restarted.keymap, chord) == [target]
    assert chord not in duplicate_bindings(restarted.keymap)


@pytest.mark.parametrize(("command_id", "app_id", "chord", "target"), EMPTY_DEFAULT_APP_CHORDS)
def test_an_editor_save_and_relaunch_keep_the_app_clear(
    editor_factory: Any, command_id: str, app_id: str, chord: str, target: str
) -> None:
    """QUILL shares keymap.json and cannot see the clear; it must not erase it."""
    editor = editor_factory(app_id)
    assert editor._apply_keymap_binding(target, chord)

    # QUILL launches (load_keymap rewrites the file) and saves an edit of its own.
    quill_keymap = load_keymap()
    assert quill_keymap[command_id] == ""
    quill_keymap["app.dictate_here"] = "Ctrl+Alt+Shift+F11"
    save_keymap(quill_keymap)

    restarted = _Shell(app_id)
    assert restarted._binding_for(command_id) is None


@pytest.mark.parametrize(("command_id", "app_id", "chord", "target"), EMPTY_DEFAULT_APP_CHORDS)
def test_rebinding_the_app_chord_undoes_the_clear(
    editor_factory: Any, command_id: str, app_id: str, chord: str, target: str
) -> None:
    editor = editor_factory(app_id)
    assert editor._apply_keymap_binding(target, chord)
    editor = editor_factory(app_id)
    assert editor._apply_keymap_binding(command_id, chord)

    restarted = _Shell(app_id)
    assert restarted._binding_for(command_id) == chord


def test_reset_to_defaults_forgets_the_clear(editor_factory: Any) -> None:
    editor = editor_factory("radio")
    assert editor._apply_keymap_binding("radio.mute_toggle", "Alt+1")

    reset_keymap()

    assert _Shell("radio")._binding_for("radio.play_favorite_1") == "Alt+1"
