"""The braille editor restart notice appears on OK as well as Apply (#4690 row 30)."""

from __future__ import annotations

import inspect
from types import SimpleNamespace

from quill.ui import main_frame_preferences as prefs
from quill.ui.main_frame_preferences import PreferencesMixin


def _host(settings: dict[str, object]):
    shown: list[str] = []
    spoken: list[str] = []
    host = SimpleNamespace(
        settings=SimpleNamespace(**settings),
        _wx=SimpleNamespace(ICON_INFORMATION=1, OK=2),
        _show_message_box=lambda msg, title, style: shown.append(title),
        _announce=spoken.append,
        _BRAILLE_RESTART_KEYS=PreferencesMixin._BRAILLE_RESTART_KEYS,
    )
    return host, shown, spoken


def test_changed_setting_says_restart() -> None:
    host, shown, spoken = _host({
        "braille_editor_system_edit_fix": True,
        "braille_editor_hide_border": False,
    })
    before = {"braille_editor_system_edit_fix": False, "braille_editor_hide_border": False}
    PreferencesMixin._braille_restart_notice(host, before)
    assert shown == ["Restart to apply"]
    assert spoken


def test_unchanged_setting_is_silent() -> None:
    host, shown, _ = _host({
        "braille_editor_system_edit_fix": True,
        "braille_editor_hide_border": False,
    })
    PreferencesMixin._braille_restart_notice(
        host, {"braille_editor_system_edit_fix": True, "braille_editor_hide_border": False}
    )
    assert shown == []


def test_both_the_apply_and_ok_paths_call_it() -> None:
    source = inspect.getsource(prefs)
    assert source.count("self._braille_restart_notice(") == 2
