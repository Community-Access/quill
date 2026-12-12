"""A cleared app shortcut stays off the menu label after a restart (finding #3031)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.keymap import load_keymap, save_keymap
from quill.ui.app_shell import AppShellFrame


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
