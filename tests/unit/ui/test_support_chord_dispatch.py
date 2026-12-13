"""#1703: Ctrl+Alt+F2 reaches Get Help from Support, never Next Bookmark (F2).

The CI keyboard run once heard "No bookmarks in this document" after sending
Ctrl+Alt+F2, which is what bare F2 says. The cause turned out to be how the
runner sent the keys (``tests/uia/test_core_tasks_keyboard.py`` now holds Ctrl
and Alt down explicitly), and ``test_keymap_accelerators.py`` pins the parser.
This file pins the rest of the path on a real frame: the accelerator table
QUILL installs gives the chord its own entry on the Get Help from Support row,
the row runs ``report_bug``, and neither key hook in front of the table takes
the key for itself.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

#: A real MainFrame: system-wide hotkeys and the screen-reader bridges.
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global


@pytest.fixture(scope="module")
def frame(tmp_path_factory):
    app = shared_wx_app()
    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.main_frame import MainFrame

    data = str(tmp_path_factory.mktemp("support-chord-data"))
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        with patch.object(MainFrame, "check_for_updates", lambda self, **_kwargs: None):
            built = MainFrame()
    yield built
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        built.frame.Destroy()
    set_transition_announcement_policy(None)
    del app


def _installed_entries(frame, monkeypatch) -> list[tuple[int, int, int]]:
    """``(flags, key, menu id)`` for every entry QUILL puts in its table."""
    captured: list[object] = []
    monkeypatch.setattr(frame, "_set_accelerator_base", lambda entries: captured.extend(entries))
    frame._apply_accelerators()
    return [(e.GetFlags(), e.GetKeyCode(), e.GetCommand()) for e in captured]


def _menu_rows_on_f2(frame) -> dict[int, list[str]]:
    """Every menu row whose label carries an F2 key, by its accelerator flags."""
    found: dict[int, list[str]] = {}

    def walk(menu) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
                continue
            accel = item.GetAccel()
            if accel is not None and accel.GetKeyCode() == wx.WXK_F2:
                found.setdefault(accel.GetFlags(), []).append(item.GetItemLabelText())

    bar = frame.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    return found


def test_the_chord_has_one_entry_and_it_is_the_support_row(frame, monkeypatch) -> None:
    ids = frame._command_to_menu_id_map()
    entries = _installed_entries(frame, monkeypatch)
    chord = wx.ACCEL_CTRL | wx.ACCEL_ALT
    on_chord = [menu_id for flags, key, menu_id in entries if (flags, key) == (chord, wx.WXK_F2)]
    assert on_chord == [int(ids["help.report_bug"])]
    # The menu bar's own accelerators, from the labels, agree: the chord is the
    # support row and bare F2 is Next Bookmark, and nothing else claims either.
    rows = _menu_rows_on_f2(frame)
    assert rows[chord] == ["Get Help from Support..."]
    assert rows[wx.ACCEL_NORMAL] == ["Next Bookmark"]


def test_the_support_row_runs_get_help_from_support(frame, monkeypatch) -> None:
    ran: list[str] = []
    monkeypatch.setattr(frame, "report_bug", lambda: ran.append("report_bug"))
    monkeypatch.setattr(frame, "next_bookmark", lambda *a, **k: ran.append("next_bookmark"))
    menu_id = int(frame._command_to_menu_id_map()["help.report_bug"])
    event = wx.CommandEvent(wx.wxEVT_MENU, menu_id)
    event.SetEventObject(frame.frame)
    frame.frame.GetEventHandler().ProcessEvent(event)
    assert ran == ["report_bug"]


class _Key:
    """A Ctrl+Alt+F2 key event, as the two char hooks read one."""

    def __init__(self) -> None:
        self.skipped = False

    def GetKeyCode(self) -> int:
        return wx.WXK_F2

    def GetUnicodeKey(self) -> int:
        return wx.WXK_NONE

    def ControlDown(self) -> bool:
        return True

    def AltDown(self) -> bool:
        return True

    def ShiftDown(self) -> bool:
        return False

    def CmdDown(self) -> bool:
        return True

    def MetaDown(self) -> bool:
        return False

    def GetModifiers(self) -> int:
        return wx.MOD_CONTROL | wx.MOD_ALT

    def HasAnyModifiers(self) -> bool:
        return True

    def Skip(self, skip: bool = True) -> None:
        self.skipped = skip


def test_no_key_hook_takes_the_chord_before_the_table(frame, monkeypatch) -> None:
    """Both hooks must pass Ctrl+Alt+F2 on (Skip), so the accelerator fires."""
    ran: list[str] = []
    monkeypatch.setattr(frame, "next_bookmark", lambda *a, **k: ran.append("next_bookmark"))
    monkeypatch.setattr(frame, "report_bug", lambda: ran.append("report_bug"))
    monkeypatch.setattr(frame, "_focus_is_in_document_surface", lambda: True)
    for hook in (frame._on_char_hook, frame._on_editor_char_hook):
        key = _Key()
        hook(key)
        assert key.skipped, f"{hook.__name__} swallowed Ctrl+Alt+F2"
    assert ran == []
