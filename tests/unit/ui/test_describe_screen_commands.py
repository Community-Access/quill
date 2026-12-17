"""QUILL's half of Describe the Screen (#2282): rows, registry and the system-wide key.

Pure logic: no ``RegisterHotKey`` call is made, so nothing here is
``machine_global``. The handlers are the shared mixin's and are exercised in
``tests/unit/apps/test_lite_describe_screen.py``; these tests hold QUILL to the
same commands and check what is QUILL's own.
"""

from __future__ import annotations

from quill.core.describe_screen import MODE_COMMANDS, MODE_TITLES, MODES
from quill.core.family_chords import GLOBAL_HOTKEY_OFF
from quill.ui.main_frame_describe import DESCRIBE_ROWS, DESCRIBE_SUBMENU, DescribeRowsMixin
from quill.ui.main_frame_hotkeys import GLOBAL_HOTKEY_SAFE_COMMANDS, GlobalHotkeysMixin


def test_quills_rows_are_the_one_table_and_quill_lites_rows() -> None:
    from quill.core.lite.commands import COMMANDS
    from quill.core.lite.parity import COMMAND_EQUIVALENTS

    assert [(row[0], row[2]) for row in DESCRIBE_ROWS] == [MODE_COMMANDS[m] for m in MODES]
    assert [row[1].replace("&", "") for row in DESCRIBE_ROWS] == [MODE_TITLES[m] for m in MODES]
    lite = {row[3]: (row[0], row[1], row[2]) for row in COMMANDS if row[3].startswith("cmd_desc")}
    for command_id, label, handler in DESCRIBE_ROWS:
        menu, lite_label, chord = lite[handler]
        assert menu == f"&Tools|&AI|{DESCRIBE_SUBMENU}"
        assert lite_label == label, "the same access key in both editors"
        assert chord == ""
        assert COMMAND_EQUIVALENTS[handler] == command_id


def test_neither_quill_adapter_has_a_command_of_its_own() -> None:
    from quill.ui.describe_screen_commands import DescribeScreenMixin
    from quill.ui.hosted_ai_commands import HostedAiMixin
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    for _cid, _label, handler in DESCRIBE_ROWS:
        assert handler in vars(DescribeScreenMixin)
        assert handler not in vars(HostedAiCommandsMixin)
        assert handler not in vars(DescribeRowsMixin)
    assert issubclass(HostedAiMixin, DescribeScreenMixin)
    assert issubclass(HostedAiCommandsMixin, DescribeRowsMixin)


def test_the_four_are_on_the_global_hotkeys_list_and_need_no_window() -> None:
    rows = {cid: (label, needs) for cid, label, needs in GLOBAL_HOTKEY_SAFE_COMMANDS}
    for mode in MODES:
        command_id = MODE_COMMANDS[mode][0]
        assert rows[command_id] == (MODE_TITLES[mode], False)


class _Registry:
    def __init__(self, ids: set[str]) -> None:
        self._ids = ids

    def get(self, command_id: str):
        return object() if command_id in self._ids else None


class _Host(GlobalHotkeysMixin):
    """QUILL's Global Hotkeys on a fresh profile, with a given set of commands."""

    def __init__(self, registered: set[str], chosen: dict[str, str] | None = None) -> None:
        from quill.core.settings import Settings

        self.settings = Settings()
        self.settings.global_hotkeys = dict(chosen or {})
        self.commands = _Registry(registered)
        self._tray_hotkey_registered = True

    def _binding_for(self, command_id: str) -> str | None:
        return None


def test_describe_the_active_window_is_registered_by_default_in_quill() -> None:
    host = _Host({"tools.describe_window"})
    assert host._global_hotkey_bindings()["tools.describe_window"] == "Ctrl+Alt+Shift+F11"


def test_an_app_without_the_command_never_takes_its_key() -> None:
    """Quill Radio and QUILL Cast share the Global Hotkeys list but not the command."""
    host = _Host(set())
    assert "tools.describe_window" not in host._global_hotkey_bindings()
    offered = {row[0] for row in host._global_hotkey_safe_commands()}
    assert not offered & {MODE_COMMANDS[mode][0] for mode in MODES}


def test_a_cleared_default_stays_cleared_and_a_chosen_key_wins() -> None:
    cleared = _Host({"tools.describe_window"}, {"tools.describe_window": GLOBAL_HOTKEY_OFF})
    assert "tools.describe_window" not in cleared._global_hotkey_bindings()
    chosen = _Host(
        {"tools.describe_window", "tools.describe_screen"},
        {"tools.describe_window": "Ctrl+Alt+PageUp", "tools.describe_screen": "Ctrl+Alt+F4"},
    )
    bindings = chosen._global_hotkey_bindings()
    assert bindings["tools.describe_window"] == "Ctrl+Alt+PageUp"
    assert bindings["tools.describe_screen"] == "Ctrl+Alt+F4"


def test_the_manager_remembers_a_cleared_default_as_cleared() -> None:
    from quill.ui.global_hotkeys_dialog import GlobalHotkeysDialog

    dialog = GlobalHotkeysDialog.__new__(GlobalHotkeysDialog)
    dialog._defaults = {"tools.describe_window": "Ctrl+Alt+Shift+F11"}
    dialog._bindings = {**dialog._defaults, "radio.stop": "Ctrl+Alt+F4"}

    assert dialog._binding("tools.describe_window") == "Ctrl+Alt+Shift+F11"
    assert dialog._clear("tools.describe_window") is True
    assert dialog._bindings["tools.describe_window"] == GLOBAL_HOTKEY_OFF
    assert dialog._binding("tools.describe_window") == ""
    assert dialog._clear("tools.describe_window") is False
    assert dialog._clear("radio.stop") is True
    assert "radio.stop" not in dialog._bindings


class _Rows(DescribeRowsMixin):
    def __init__(self, bound: str = "") -> None:
        self._bound = bound

    def _menu_label(self, label: str, _command_id: str) -> str:
        return f"{label}\t{self._bound}" if self._bound else label

    def _global_hotkey_bindings(self) -> dict[str, str]:
        return {"tools.describe_window": "Ctrl+Alt+Shift+F11"}


def test_the_menu_row_shows_the_system_wide_key_when_there_is_no_other() -> None:
    label = "Describe the Active &Window"
    assert _Rows()._describe_label(label, "tools.describe_window") == (
        "Describe the Active &Window\tCtrl+Alt+Shift+F11"
    )
    assert _Rows()._describe_label("Describe the &Screen", "tools.describe_screen") == (
        "Describe the &Screen"
    )
    assert (
        _Rows("Ctrl+Alt+PageUp")
        ._describe_label(label, "tools.describe_window")
        .endswith("\tCtrl+Alt+PageUp")
    )


def test_the_submenus_access_key_is_free_in_both_ai_menus() -> None:
    """GATE-14: C, because S is Show advanced AI features in QUILL's AI menu."""
    import re
    from pathlib import Path

    from quill.core.lite.commands import COMMANDS

    letter = re.search(r"&(\w)", DESCRIBE_SUBMENU).group(1).lower()
    body = (Path(__file__).resolve().parents[3] / "quill/ui/main_frame_ai_menu.py").read_text(
        encoding="utf-8"
    )
    top = re.compile(
        r"ai_menu\.Append(?:CheckItem|SubMenu)?\(\s*[^,]+,\s*(?:self\._menu_label\(\s*)?"
        r'(?:gated\("[^"]*",\s*)?_\("([^"]*)"',
        re.S,
    )
    quill_letters = {
        found.group(1).lower()
        for label in top.findall(body)
        if (found := re.search(r"&(\w)", label))
    }
    lite_letters = {
        found.group(1).lower()
        for menu, label, *_rest in COMMANDS
        if menu == "&Tools|&AI" and label != DESCRIBE_SUBMENU
        if (found := re.search(r"&(\w)", label))
    }
    assert letter not in quill_letters | lite_letters
