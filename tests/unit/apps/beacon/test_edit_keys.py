"""Delete, Shift+Delete and Ctrl+Z in a text field edit the field, not the library;
Enter opens a bookmark only from the bookmark list.

Each test builds the real :class:`BeaconFrame`, puts focus on the search box
(through ``list_keys.focused``, the seam every Beacon key test uses), and calls
the menu row's handler with the ``wx.EVT_MENU`` event its accelerator sends.
The same rows chosen from the opened menu, or from the Command Palette, still
act on the bookmark.
"""

from __future__ import annotations

import tempfile
import time

import pytest

wx = pytest.importorskip("wx")

from quill.apps.beacon import edit_keys, list_keys  # noqa: E402
from quill.apps.beacon.model import Beacon, Resource  # noqa: E402

#: Keys a Windows text field edits with. A Beacon menu accelerator on any of
#: them must be one ``edit_keys`` hands to the field.
_EDITING_KEYS = {
    "Delete",
    "Back",
    "Backspace",
    "Shift+Delete",
    "Ctrl+Delete",
    "Ctrl+Back",
    "Ctrl+Backspace",
    "Ctrl+A",
    "Ctrl+C",
    "Ctrl+V",
    "Ctrl+X",
    "Ctrl+Z",
    "Ctrl+Y",
    "Ctrl+Shift+Z",
    "Ctrl+Insert",
    "Shift+Insert",
    "Home",
    "End",
    "Shift+Home",
    "Shift+End",
    "Ctrl+Home",
    "Ctrl+End",
    "Ctrl+Left",
    "Ctrl+Right",
    "F2",
}


@pytest.fixture
def frame(wx_session_app, wx_call_after, monkeypatch):
    monkeypatch.setenv("QUILLBEACON_DATA", tempfile.mkdtemp())
    wx_call_after(lambda *_a, **_k: None)
    from quill.apps.beacon.app import BeaconFrame

    monkeypatch.setattr(BeaconFrame, "_start_tray", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_start_capture_bridge", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_setup_auto_sync", lambda self: None)
    f = BeaconFrame()
    said: list[str] = []
    monkeypatch.setattr(f.announcer, "say", lambda msg, *a, **k: said.append(msg))
    monkeypatch.setattr(f.undo, "announcer", said.append)
    f.said = said
    yield f
    f.Close()
    if f:
        f.Destroy()


def _key() -> wx.CommandEvent:
    """What a menu accelerator delivers to its row's handler."""
    return wx.CommandEvent(wx.wxEVT_MENU)


def _selected_bookmark(frame, *, trashed: bool = False) -> Beacon:
    res = Resource(title="Soup", type="web", primary_uri="https://example.com/soup")
    b = Beacon(resource_id=res.resource_id, title="Soup")
    frame.store.put_beacon(b, resource=res)
    if trashed:
        frame.store.trash(b.beacon_id)
    frame.current_scope = "trash" if trashed else "all"
    frame._refresh_results()
    frame.results.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
    return b


def _type_in_search(frame, monkeypatch, text: str, *, at: int, to: int | None = None):
    box = frame.search_box
    box.ChangeValue(text)
    box.SetSelection(at, at if to is None else to)
    monkeypatch.setattr(list_keys, "focused", lambda: box)
    return box


def _trashed(frame, b: Beacon) -> bool:
    return bool(frame.store.get_beacon(b.beacon_id).trashed)


# -- Delete ------------------------------------------------------------------------------


def test_delete_in_the_search_box_deletes_the_next_letter_not_the_bookmark(frame, monkeypatch):
    b = _selected_bookmark(frame)
    box = _type_in_search(frame, monkeypatch, "recipe", at=0)
    frame._on_trash(_key())
    assert box.GetValue() == "ecipe"
    assert not _trashed(frame, b)
    # The edit re-runs the search, as typing does; nothing speaks of the trash.
    assert not any("trash" in message.lower() for message in frame.said)


def test_delete_in_the_search_box_removes_the_selection(frame, monkeypatch):
    b = _selected_bookmark(frame)
    box = _type_in_search(frame, monkeypatch, "recipe soup", at=6, to=11)
    frame._on_trash(_key())
    assert box.GetValue() == "recipe"
    assert not _trashed(frame, b)


def test_delete_at_the_end_of_the_search_box_does_nothing_at_all(frame, monkeypatch):
    b = _selected_bookmark(frame)
    box = _type_in_search(frame, monkeypatch, "recipe", at=6)
    frame._on_trash(_key())
    assert box.GetValue() == "recipe"
    assert not _trashed(frame, b)


def test_delete_in_the_read_only_details_does_nothing(frame, monkeypatch):
    b = _selected_bookmark(frame)
    before = frame.details.GetValue()
    monkeypatch.setattr(list_keys, "focused", lambda: frame.details)
    frame._on_trash(_key())
    assert frame.details.GetValue() == before
    assert not _trashed(frame, b)


def test_delete_in_the_bookmark_list_still_trashes(frame, monkeypatch):
    b = _selected_bookmark(frame)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    frame._on_trash(_key())
    assert _trashed(frame, b)
    assert frame.said[-1] == "Moved to trash: Soup"


def test_edit_trash_chosen_from_the_menu_still_trashes(frame, monkeypatch):
    b = _selected_bookmark(frame)
    box = _type_in_search(frame, monkeypatch, "recipe", at=0)
    frame.ProcessEvent(wx.MenuEvent(wx.wxEVT_MENU_CLOSE))  # the Edit menu just closed
    frame._on_trash(_key())
    assert _trashed(frame, b)
    assert box.GetValue() == "recipe"


def test_edit_trash_from_the_menu_on_the_sidebar_trashes_the_bookmark(frame, monkeypatch):
    b = _selected_bookmark(frame)
    frame.store._ensure_collection("Kitchen")
    frame._refresh_sidebar()
    frame.dest_list.SetSelection(frame.dest_list.FindString("  Kitchen"))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.dest_list)
    monkeypatch.setattr(frame, "_on_delete_collection", lambda _e: pytest.fail("collection"))
    frame.ProcessEvent(wx.MenuEvent(wx.wxEVT_MENU_CLOSE))
    frame._on_trash(_key())
    assert _trashed(frame, b)


def test_trash_selected_from_the_palette_still_trashes(frame, monkeypatch):
    b = _selected_bookmark(frame)
    _type_in_search(frame, monkeypatch, "recipe", at=0)
    frame._on_trash(None)  # the Command Palette calls handlers with no event
    assert _trashed(frame, b)


def test_a_menu_closed_long_ago_does_not_count(frame, monkeypatch):
    b = _selected_bookmark(frame)
    box = _type_in_search(frame, monkeypatch, "recipe", at=0)
    frame._edit_keys_menu_closed_at = time.monotonic() - 5
    frame._on_trash(_key())
    assert box.GetValue() == "ecipe"
    assert not _trashed(frame, b)


# -- Shift+Delete --------------------------------------------------------------------------


def test_shift_delete_in_the_search_box_cuts_and_restores_nothing(frame, monkeypatch):
    b = _selected_bookmark(frame, trashed=True)
    box = _type_in_search(frame, monkeypatch, "recipe", at=0, to=3)
    cut: list[bool] = []
    # The field's own Cut, recorded rather than run: the clipboard is machine-wide.
    monkeypatch.setattr(box, "CanCut", lambda: True)
    monkeypatch.setattr(box, "Cut", lambda: cut.append(True))
    frame._on_restore(_key())
    assert cut == [True]
    assert _trashed(frame, b)


def test_shift_delete_in_the_list_still_restores(frame, monkeypatch):
    b = _selected_bookmark(frame, trashed=True)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    frame._on_restore(_key())
    assert not _trashed(frame, b)


# -- Ctrl+Z --------------------------------------------------------------------------------


def _a_library_change(frame) -> list[str]:
    undone: list[str] = []
    frame.undo.push("Trash", lambda: undone.append("library"))
    return undone


def test_ctrl_z_in_the_search_box_undoes_the_typing_not_the_library(frame, monkeypatch):
    undone = _a_library_change(frame)
    box = _type_in_search(frame, monkeypatch, "recipe", at=6)
    typed: list[bool] = []
    monkeypatch.setattr(box, "CanUndo", lambda: True)
    monkeypatch.setattr(box, "Undo", lambda: typed.append(True))
    frame._on_undo(_key())
    assert typed == [True]
    assert undone == [] and frame.undo.depth() == 1


def test_ctrl_z_in_the_search_box_with_nothing_to_undo_still_leaves_the_library(frame, monkeypatch):
    undone = _a_library_change(frame)
    box = _type_in_search(frame, monkeypatch, "", at=0)
    monkeypatch.setattr(box, "CanUndo", lambda: False)
    frame._on_undo(_key())
    assert undone == [] and frame.undo.depth() == 1


def test_ctrl_z_in_the_list_undoes_the_library_change(frame, monkeypatch):
    undone = _a_library_change(frame)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    frame._on_undo(_key())
    assert undone == ["library"]
    assert frame.said[-1] == "Undid: Trash"


def test_edit_undo_chosen_from_the_menu_undoes_the_library(frame, monkeypatch):
    undone = _a_library_change(frame)
    _type_in_search(frame, monkeypatch, "recipe", at=6)
    frame.ProcessEvent(wx.MenuEvent(wx.wxEVT_MENU_CLOSE))
    frame._on_undo(_key())
    assert undone == ["library"]


# -- the list of collisions is complete -----------------------------------------------------


def _accelerators(menu, out: set[str]) -> None:
    for item in menu.GetMenuItems():
        if item.GetSubMenu():
            _accelerators(item.GetSubMenu(), out)
        elif "\t" in item.GetItemLabel():
            out.add(item.GetItemLabel().split("\t", 1)[1])


def test_every_menu_key_a_text_field_edits_with_is_handed_to_the_field(frame):
    bar = frame.GetMenuBar()
    keys: set[str] = set()
    for index in range(bar.GetMenuCount()):
        _accelerators(bar.GetMenu(index), keys)
    assert keys & _EDITING_KEYS == set(edit_keys.TEXT_KEYS)


# -- Enter: Edit > Open ----------------------------------------------------------------------


def _record_opens(frame, monkeypatch) -> list[str]:
    opened: list[str] = []
    monkeypatch.setattr(frame, "_open_beacon", lambda b: opened.append(b.title))
    return opened


def test_enter_in_the_search_box_goes_to_the_results_not_the_bookmark(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    _type_in_search(frame, monkeypatch, "", at=0)
    moved: list[bool] = []
    monkeypatch.setattr(list_keys, "focus_first_result", lambda f: moved.append(f is frame))
    frame._on_open(_key())
    assert opened == []
    assert moved == [True]


def test_enter_in_the_search_with_no_results_says_the_count(frame, monkeypatch):
    opened = _record_opens(frame, monkeypatch)
    _type_in_search(frame, monkeypatch, "nothing", at=7)
    frame.current_scope = "all"
    frame._refresh_results()
    assert frame.results.GetItemCount() == 0
    counted: list[bool] = []
    monkeypatch.setattr(frame, "_refresh_results", lambda **k: counted.append(k.get("say_count")))
    frame._on_open(_key())
    assert opened == [] and counted == [True]


def test_enter_in_the_field_inside_the_search_box_counts_as_the_search_box(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)

    class _Inner:  # wxMSW's search box is a composite with a text field inside
        def GetParent(self):  # noqa: N802 - wx's name
            return frame.search_box

    monkeypatch.setattr(list_keys, "focused", lambda: _Inner())
    moved: list[bool] = []
    monkeypatch.setattr(list_keys, "focus_first_result", lambda f: moved.append(True))
    frame._on_open(_key())
    assert opened == [] and moved == [True]


def test_focus_first_result_selects_the_first_row(frame):
    _selected_bookmark(frame)
    frame.results.SetItemState(0, 0, wx.LIST_STATE_SELECTED)
    list_keys.focus_first_result(frame)
    assert frame.results.GetFirstSelected() == 0


def test_enter_in_the_read_only_details_opens_nothing(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.details)
    frame._on_open(_key())
    assert opened == []


def test_enter_on_the_ai_line_opens_choose_your_ai(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    chose: list[bool] = []
    monkeypatch.setattr(frame, "cmd_ai_choose", lambda: chose.append(True))
    monkeypatch.setattr(list_keys, "focused", lambda: frame._ai_text)
    frame._on_open(_key())
    assert opened == [] and chose == [True]


def test_enter_on_a_button_presses_the_button(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    pressed: list[bool] = []
    frame.new_col_btn.Bind(wx.EVT_BUTTON, lambda _e: pressed.append(True))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.new_col_btn)
    frame._on_open(_key())
    assert opened == [] and pressed == [True]


def test_enter_in_the_bookmark_list_opens_the_bookmark(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    frame._on_open(_key())
    assert opened == ["Soup"]


def test_enter_on_the_sidebar_opens_the_row(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    rows: list[bool] = []
    monkeypatch.setattr(list_keys, "open_destination", lambda f: rows.append(True))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.dest_list)
    frame._on_open(_key())
    assert opened == [] and rows == [True]


def test_edit_open_chosen_from_the_menu_opens_the_bookmark(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    _type_in_search(frame, monkeypatch, "soup", at=4)
    frame.ProcessEvent(wx.MenuEvent(wx.wxEVT_MENU_CLOSE))  # the Edit menu just closed
    frame._on_open(_key())
    assert opened == ["Soup"]


def test_open_selected_from_the_palette_opens_the_bookmark(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    _type_in_search(frame, monkeypatch, "soup", at=4)
    frame._on_open(None)  # the Command Palette passes no event
    assert opened == ["Soup"]


def test_activating_a_row_in_the_list_opens_it(frame, monkeypatch):
    _selected_bookmark(frame)
    opened = _record_opens(frame, monkeypatch)
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    frame._on_open(wx.ListEvent(wx.wxEVT_LIST_ITEM_ACTIVATED))  # Enter or double-click
    assert opened == ["Soup"]
