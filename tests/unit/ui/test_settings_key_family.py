"""Ctrl+, opens settings in every QuillVille app (qc.md X-01, 2026-12-01).

Whatever the window is called -- Preferences, Settings, Dictation Settings --
the command that opens an app's settings answers Ctrl+, by default and its menu
row says so. Keyed apps are read from their tables; apps that write the key
into a menu label are read from that label in source, because that label *is*
the binding (wx takes the accelerator from the text after the tab).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from quill.core.app_keymaps import APP_KEYMAPS, app_keymap_overrides
from quill.core.keymap import DEFAULT_KEYMAP

_ROOT = Path(__file__).resolve().parents[3]
_SETTINGS_KEY = "Ctrl+,"

#: App -> (source file, the settings row's label as it is written there).
_LABELLED = {
    "Quill Radio": ("quill/apps/radio_menu_bar.py", "Preferences..."),
    "QUILL Cast": ("quill/apps/podcasts_menu.py", "Preferences..."),
    "QUILL Studio": ("quill/apps/studio.py", "&Preferences..."),
    "Quill Converter": ("quill/apps/converter_menu.py", "Pr&eferences..."),
    "QUILL Player": ("quill/apps/player_menus.py", "Pr&eferences..."),
    "Quill Inkwell": ("quill/apps/inkwell.py", "Pr&eferences..."),
    "Quill Beacon": ("quill/apps/beacon/app.py", "&Preferences..."),
}


@pytest.mark.parametrize("app", sorted(_LABELLED))
def test_a_menu_labelled_settings_row_shows_ctrl_comma(app: str) -> None:
    path, label = _LABELLED[app]
    source = (_ROOT / path).read_text(encoding="utf-8")
    assert f'"{label.replace("&", "")}\\t{_SETTINGS_KEY}"' in source.replace("&", ""), (
        f"{app}: {label} is not on Ctrl+,"
    )


def test_quill_preferences_is_ctrl_comma() -> None:
    assert DEFAULT_KEYMAP["app.preferences"] == _SETTINGS_KEY


def test_quill_lite_preferences_is_ctrl_comma() -> None:
    from quill.core.lite.commands import COMMANDS

    keys = {row[3]: row[2] for row in COMMANDS if row[3]}
    assert keys["cmd_preferences"] == _SETTINGS_KEY


def test_quill_transcribe_dictation_settings_shows_ctrl_comma() -> None:
    from quill.core.transcribe.parity import chord, menu_key, second_keys

    assert menu_key("tools.windows_dictation_settings") == _SETTINGS_KEY
    # The editors' key for the same window still opens it here.
    assert second_keys()["edit_dictation_settings"] == chord("tools.windows_dictation_settings")


def test_quill_weather_settings_is_ctrl_comma_and_its_row_reads_the_keymap() -> None:
    assert APP_KEYMAPS["weather"]["weather.settings"] == _SETTINGS_KEY
    source = (_ROOT / "quill/ui/main_frame_weather.py").read_text(encoding="utf-8")
    assert 'self._menu_label("&Settings...", "weather.settings")' in source


def test_quill_social_preferences_is_ctrl_comma() -> None:
    source = (_ROOT / "standalone/social/quill_social/keymap.py").read_text(encoding="utf-8")
    assert re.search(r'"preferences":\s*"Ctrl\+,"', source)


def test_a_listeners_own_settings_key_wins_over_the_new_default() -> None:
    applied = app_keymap_overrides("weather", {"weather.settings": "Ctrl+Alt+Shift+F"})
    assert "weather.settings" not in applied  # theirs stays; the default does not replace it
    assert app_keymap_overrides("weather", {})["weather.settings"] == _SETTINGS_KEY
