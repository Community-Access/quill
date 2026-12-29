"""Quill Inkwell's menu bar, dimmed commands, list context menus and Preferences pages.

Owner, 2026-12-28: a View menu for the tray, the system-wide keys and every
setting in Preferences pages, menus that dim what cannot act, and context
menus in every list. Real frames and dialogs, never shown; Safe Mode, so no
keyboard hook and no system-wide key is installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app):
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    yield frame
    frame._preference_saver.flush()
    frame._task_manager.shutdown(wait=True)
    timer = getattr(frame, "_ipc_timer", None)
    if timer is not None:
        timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()


def _titles(frame: Any) -> list[str]:
    bar = frame.frame.GetMenuBar()
    return [bar.GetMenuLabel(i) for i in range(bar.GetMenuCount())]


def _labels(frame: Any, title: str) -> list[str]:
    bar = frame.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu(title))
    return [i.GetItemLabel() for i in menu.GetMenuItems() if not i.IsSeparator()]


# -- the menu bar ------------------------------------------------------------ #


def test_the_menu_bar_is_in_microsofts_order_with_no_options_menu(inkwell) -> None:
    titles = [t.replace("&", "") for t in _titles(inkwell)]
    assert "Options" not in titles and "Dictation" not in titles
    assert titles.index("File") == 0
    assert titles.index("File") < titles.index("Edit") < titles.index("View")
    assert titles.index("View") < titles.index("Abbreviations") < titles.index("Tools")
    assert titles.index("Tools") < titles.index("AI") < titles.index("Help")
    assert titles[-1] in ("Help", "Window")  # the family Window menu follows Help


def test_file_keeps_moving_computers_and_exit_and_view_has_the_tray(inkwell) -> None:
    file_labels = _labels(inkwell, "File")
    assert file_labels[-1] == "E&xit\tCtrl+Q"
    assert not any("Key..." in label for label in file_labels)
    assert any(label.startswith("Back &Up Family Settings") for label in file_labels)
    assert _labels(inkwell, "View") == ["Minimize to &Tray\tCtrl+W"]
    assert _labels(inkwell, "Edit") == [
        "&Copy Expansion\tCtrl+C",
        "Copy &Unconfirmed Text\tCtrl+Shift+C",
    ]
    tools = _labels(inkwell, "Tools")
    assert tools[0] == "&Preferences...\tCtrl+,"


def test_file_has_exactly_back_up_restore_and_exit(inkwell) -> None:
    """IW-BAK-2's acceptance: those three, and nothing else."""
    assert [label.split("\t")[0] for label in _labels(inkwell, "File")] == [
        "Back &Up Family Settings...",
        "&Restore Family Settings...",
        "E&xit",
    ]


def test_import_and_undo_last_import_moved_to_abbreviations(inkwell) -> None:
    labels = _labels(inkwell, "Abbreviations")
    assert "&Import Abbreviations...\tCtrl+O" in labels
    assert "U&ndo Last Import\tCtrl+Shift+Z" in labels
    assert labels.index("&Import Abbreviations...\tCtrl+O") == (
        labels.index("New from &Clipboard...\tCtrl+Shift+N") + 1
    )


def test_test_expansion_here_is_in_abbreviations(inkwell) -> None:
    assert "&Test Expansion Here\tCtrl+T" in _labels(inkwell, "Abbreviations")


def test_copy_unconfirmed_text_dims_until_something_is_kept(inkwell, monkeypatch) -> None:
    monkeypatch.setattr(inkwell, "_clipboard_has_text", lambda: False)
    assert inkwell._sync_command_states()["_copy_unconfirmed_id"] is False
    inkwell._keep_unconfirmed("by the way")
    assert inkwell._sync_command_states()["_copy_unconfirmed_id"] is True


def test_the_running_key_says_and_brailles_the_state(inkwell) -> None:
    """IW-TXT-3: Safe Mode here, so expansion is off; _announce speaks and brailles."""
    inkwell.say_inkwell_state()
    assert inkwell.said[-1] == "Quill Inkwell is running in Safe Mode, expansion off."


def test_the_two_new_keys_are_on_the_keys_page_and_start_as_none(inkwell) -> None:
    from quill.apps.inkwell_keys import KEY_ROWS

    fields = [row[0] for row in KEY_ROWS]
    assert "test_expansion_hotkey" in fields and "state_hotkey" in fields
    assert inkwell.inkwell_key("test_expansion_hotkey") == ""
    assert inkwell.inkwell_key("state_hotkey") == ""


def test_expand_in_other_applications_is_a_check_item(inkwell) -> None:
    item = inkwell.frame.GetMenuBar().FindItemById(int(inkwell._pause_item_id))
    assert item.IsCheckable()
    assert item.GetItemLabel() == "Expand in &Other Applications\tCtrl+Shift+E"


# -- dimmed by state --------------------------------------------------------- #


def test_commands_dim_without_a_selection_and_come_back_when_the_menu_closes(
    inkwell, monkeypatch
) -> None:
    monkeypatch.setattr(inkwell, "_clipboard_has_text", lambda: False)
    inkwell._list.Select(0, False) if inkwell._list.GetItemCount() else None
    for index in range(inkwell._list.GetItemCount()):
        inkwell._list.Select(index, False)
    states = inkwell._sync_command_states()
    bar = inkwell.frame.GetMenuBar()
    assert states["_copy_expansion_id"] is False
    assert states["_edit_selected_id"] is False
    assert states["_new_from_clipboard_id"] is False
    assert states["_expand_now_id"] is False  # Safe Mode: no hook
    assert states["_pause_item_id"] is False  # Safe Mode keeps it off
    assert not bar.IsEnabled(int(inkwell._edit_selected_id))
    inkwell._sync_command_states(all_on=True)
    assert bar.IsEnabled(int(inkwell._edit_selected_id))  # so its key can say why


def test_a_selection_enables_copy_and_edit(inkwell, monkeypatch) -> None:
    assert inkwell._list.GetItemCount() > 0  # the built-in entries
    inkwell._list.Select(0)
    monkeypatch.setattr(inkwell, "_clipboard_has_text", lambda: True)
    states = inkwell._sync_command_states()
    assert states["_copy_expansion_id"] is True
    assert states["_edit_selected_id"] is True
    assert states["_new_from_clipboard_id"] is True


def test_the_keys_say_why_with_nothing_selected(inkwell) -> None:
    for index in range(inkwell._list.GetItemCount()):
        inkwell._list.Select(index, False)
    inkwell.copy_selected_expansion()
    inkwell.edit_selected_abbreviation()
    assert inkwell.said == ["No abbreviation selected.", "No abbreviation selected."]


def test_copy_expansion_copies_the_selected_entry(inkwell, monkeypatch) -> None:
    import quill.ui.say_commands as say_commands

    copied: list[str] = []
    monkeypatch.setattr(
        say_commands, "set_clipboard_text", lambda text: copied.append(text) or True
    )
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    inkwell._list.Select(0)
    entry = inkwell.selected_abbreviation()
    inkwell.copy_selected_expansion()
    assert copied == [entry.expansion]
    assert inkwell.said == [f"Copied what {entry.abbreviation} expands to."]


# -- context menus ----------------------------------------------------------- #


def test_the_main_lists_menu_puts_edit_first_and_dims_without_a_selection(
    inkwell, monkeypatch
) -> None:
    monkeypatch.setattr(inkwell, "_clipboard_has_text", lambda: True)
    for index in range(inkwell._list.GetItemCount()):
        inkwell._list.Select(index, False)
    rows = inkwell.list_context_rows()
    assert [(r.label, r.key) for r in rows] == [
        ("&Edit Abbreviation...", "Enter"),
        ("&Copy Expansion", "Ctrl+C"),
        ("New from C&lipboard...", "Ctrl+Shift+N"),
        ("&Manage Abbreviations...", "Ctrl+M"),
    ]
    assert [r.enabled for r in rows] == [False, False, True, True]
    inkwell._list.Select(0)
    assert all(r.enabled for r in inkwell.list_context_rows())


def test_build_menu_shows_each_key_and_runs_only_enabled_rows() -> None:
    from quill.ui.list_context_menu import ContextRow, build_menu

    ran: list[str] = []
    menu, actions = build_menu(
        wx,
        [
            ContextRow("&Open", "Enter", lambda: ran.append("open")),
            ContextRow("&Delete", "Delete", lambda: ran.append("delete"), enabled=False),
            ContextRow("&New", "Alt+N", lambda: ran.append("new"), separator_before=True),
        ],
    )
    try:
        items = list(menu.GetMenuItems())
        assert [i.GetItemLabel() for i in items if not i.IsSeparator()] == [
            "&Open\tEnter",
            "&Delete\tDelete",
            "&New\tAlt+N",
        ]
        assert items[2].IsSeparator()
        assert not items[1].IsEnabled()
        assert len(actions) == 2
        for action in actions.values():
            action()
        assert ran == ["open", "new"]
    finally:
        menu.Destroy()


def test_show_context_menu_runs_the_chosen_row_and_returns_focus() -> None:
    from quill.ui.list_context_menu import _FIRST_ID, ContextRow, show_context_menu

    ran: list[str] = []

    class _List:
        focused = 0

        def GetPopupMenuSelectionFromUser(self, _menu, _pos):  # noqa: N802 - wx name
            return _FIRST_ID + 1

        def ScreenToClient(self, pos):  # noqa: N802 - wx name
            return pos

        def SetFocus(self):  # noqa: N802 - wx name
            self.focused += 1

    control = _List()
    assert show_context_menu(
        control,
        [
            ContextRow("&A", "", lambda: ran.append("a")),
            ContextRow("&B", "", lambda: ran.append("b")),
        ],
    )
    assert ran == ["b"]
    assert control.focused == 1


def test_manage_abbreviations_rows_follow_the_selection(quill_data_dir, wx_session_app) -> None:
    from quill.core.abbreviations import load_abbreviation_library
    from quill.ui.abbreviation_manager_dialog import AbbreviationManagerDialog

    frame = wx.Frame(None)
    try:
        manager = AbbreviationManagerDialog(frame, load_abbreviation_library())
        try:
            for index in range(manager._list.GetItemCount()):
                manager._list.Select(index, False)
            manager._sync_buttons()
            rows = manager.context_rows()
            assert [(r.label, r.key) for r in rows] == [
                ("&Edit...", "Enter"),
                ("&Copy Expansion", "Ctrl+C"),
                ("D&uplicate", "Ctrl+D"),
                ("E&nable", "Alt+B"),
                ("De&lete", "Delete"),
                ("Move U&p", "Alt+Up"),
                ("Move Do&wn", "Alt+Down"),
                ("Move to Categor&y...", "Ctrl+Shift+M"),
                ("Sort &A to Z", "Ctrl+Shift+S"),
                ("&New...", "Alt+N"),
            ]
            # Sort A to Z needs no selection; the moves do (IW-TXT-1).
            assert [r.enabled for r in rows] == [False] * 8 + [True, True]
            assert not manager._btn_edit.IsEnabled()
            assert not manager._btn_delete.IsEnabled()
            manager._list.Select(0)
            manager._sync_buttons()
            assert manager._btn_edit.IsEnabled()
            rows = manager.context_rows()
            assert rows[3].label == "&Disable"  # the built-ins start enabled
            assert all(r.enabled for r in rows)
        finally:
            manager.dialog.Destroy()
    finally:
        frame.Destroy()


def test_quick_insert_offers_insert_then_copy(quill_data_dir, wx_session_app) -> None:
    import quill.ui.quick_insert_dialog as module

    source = Path(module.__file__).read_text(encoding="utf-8")
    assert 'ContextRow("&Insert", "Enter"' in source
    assert '"&Copy Expansion", "Ctrl+C"' in source


# -- Preferences ------------------------------------------------------------- #


def _fake_show(steps):
    def show(self):
        steps(self)
        values = [box.GetValue() for box in self._checks]
        self.dialog.Destroy()
        return values, [], []

    return show


def test_preferences_open_on_a_page_and_save_the_sound_and_excluded_programs(
    inkwell, monkeypatch
) -> None:
    from quill.apps import inkwell_preference_pages as pages
    from quill.apps.inkwell_preferences import open_preferences
    from quill.core.expansion.settings import load_settings
    from quill.ui.app_preferences_dialog import PreferencesDialog

    editors: list[Any] = []
    original = pages.ExcludedEditor.__init__

    def keep(self, *args, **kwargs):
        original(self, *args, **kwargs)
        editors.append(self)

    monkeypatch.setattr(pages.ExcludedEditor, "__init__", keep)
    monkeypatch.setattr(pages, "running_programs", lambda exclude=None: [])
    opened: list[str] = []

    def steps(dialog):
        opened.append(dialog.category)
        sound = dialog.controls_by_key["inkwell.play_expansion_sound"]
        assert sound.GetValue() is True  # on at first
        sound.SetValue(False)
        editor = editors[0]
        editor.entry.SetValue("Notepad")
        editor.add_typed()
        dialog.go_to_category(dialog._category_names.index(pages.KEYS))

    monkeypatch.setattr(PreferencesDialog, "show", _fake_show(steps))
    open_preferences(inkwell, pages.SOUND)
    assert opened == [pages.SOUND]
    inkwell._preference_saver.flush()
    saved = load_settings(inkwell._data_dir)
    assert saved.play_expansion_sound is False
    assert saved.excluded_processes == ["notepad.exe"]
    assert saved.preferences_category == pages.KEYS
    assert "Added notepad.exe." in inkwell.said

    opened.clear()
    monkeypatch.setattr(PreferencesDialog, "show", _fake_show(lambda d: opened.append(d.category)))
    open_preferences(inkwell)
    assert opened == [pages.KEYS]  # the page used last


def test_the_excluded_editor_removes_and_dims_remove(wx_session_app, monkeypatch) -> None:
    from quill.apps import inkwell_preference_pages as pages

    monkeypatch.setattr(pages, "running_programs", lambda exclude=None: [])
    said: list[str] = []
    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        editor = pages.ExcludedEditor(
            panel, wx.BoxSizer(wx.VERTICAL), ["b.exe", "a.exe"], said.append
        )
        assert editor.names == ["a.exe", "b.exe"]
        assert not editor.remove.IsEnabled()
        editor.remove_selected()
        editor.list.SetSelection(0)
        editor.sync()
        assert editor.remove.IsEnabled()
        editor.remove_selected()
        assert editor.names == ["b.exe"]
        assert said == ["No program selected.", "Removed a.exe."]
        assert pages.normalised_program('"C:\\Tools\\Word"') == "word.exe"
    finally:
        frame.Destroy()


def test_clearing_a_key_says_so_and_saves(inkwell, monkeypatch) -> None:
    from quill.core.expansion.settings import load_settings

    swapped: list[str] = []
    monkeypatch.setattr(
        inkwell, "_replace_global_hotkey", lambda _hid, chord: swapped.append(chord) or True
    )
    inkwell.clear_inkwell_key("quick_insert_hotkey")
    assert inkwell.said == ["Quick Insert already has no key."]
    inkwell._settings.quick_insert_hotkey = "Ctrl+Alt+F4"
    inkwell.clear_inkwell_key("quick_insert_hotkey")
    assert swapped == [""]
    assert inkwell.said[-1] == "Quick Insert has no key now."
    assert load_settings(inkwell._data_dir).quick_insert_hotkey == ""
