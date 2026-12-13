"""Keymap Diagnostics and Heal leave comma-key shortcuts alone (finding #3046).

``Ctrl+,`` (Preferences) and four other shipped defaults use the comma *key*.
The parser used to read that comma as the multi-step separator, so Diagnostics
listed them as unreadable and Heal deleted them from the live keymap.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui import keymap_editor
from quill.ui.keymap_editor import KeymapEditorMixin

_FAKE_WX = SimpleNamespace(
    ICON_INFORMATION=1,
    ICON_WARNING=2,
    OK=4,
    YES_NO=8,
    NO_DEFAULT=16,
    YES=2,
    ID_YES=5103,
)


class _Host(KeymapEditorMixin):
    def __init__(self, keymap: dict[str, str]) -> None:
        self._wx = _FAKE_WX
        self.keymap = dict(keymap)
        self.messages: list[str] = []
        self.statuses: list[str] = []

    def _quill_key_prefix(self) -> str:
        return "Ctrl+Shift+Grave"

    def _keymap_command_titles(self) -> dict[str, str]:
        return {command_id: command_id for command_id in self.keymap}

    def _keymap_dispatchable_commands(self, known: set[str]) -> set[str]:
        return set(known)

    def _binding_for(self, command_id: str) -> str:
        return self.keymap.get(command_id, "")

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.messages.append(message)
        # wx.MessageBox answers wx.YES, not wx.ID_YES (#3791).
        return _FAKE_WX.YES  # answer Yes to "Heal now?"

    def _set_status(self, text: str) -> None:
        self.statuses.append(text)

    def _mark_keyboard_pack_custom(self) -> None:
        pass

    def _reload_shortcuts_from_keymap(self) -> None:
        pass


@pytest.fixture
def saved(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    calls: list[dict[str, str]] = []
    monkeypatch.setattr(keymap_editor, "save_keymap", lambda km, **_kw: calls.append(dict(km)))
    return calls


COMMA_KEYMAP = {
    "app.preferences": "Ctrl+,",
    "format.shrink_font": "Ctrl+Shift+,",
    "tools.word_origin": "Alt+Shift+,",
    "navigate.previous_problem": "Ctrl+Alt+,",
    "tools.compare_previous_difference": "Ctrl+Alt+Shift+,",
    "file.save_chord": "Ctrl+Shift+Grave, S",
}


def test_diagnostics_reports_all_clear_for_comma_shortcuts(saved: list[Any]) -> None:
    host = _Host(COMMA_KEYMAP)
    host._run_keymap_diagnostics()
    assert len(host.messages) == 1
    assert host.messages[0].startswith("No keyboard problems found")
    assert host.keymap == COMMA_KEYMAP
    assert saved == []


def test_heal_removes_only_the_unreadable_binding(saved: list[Any]) -> None:
    host = _Host({**COMMA_KEYMAP, "edit.broken": "totally bogus"})
    host._run_keymap_diagnostics()
    report = host.messages[0]
    assert "edit.broken: 'totally bogus'" in report
    assert "Ctrl+," not in report
    assert host.keymap == COMMA_KEYMAP
    assert saved == [COMMA_KEYMAP]
