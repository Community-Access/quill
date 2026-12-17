"""Beacon's lists answer the keyboard: palette arrows, Enter, Delete and row menus.

Every test here calls the real handler (a char hook through ``ProcessEvent``,
or the module function the binding calls) with focus said through the one
seam, :func:`quill.apps.beacon.list_keys.focused`.
"""

from __future__ import annotations

import re
import tempfile

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.apps.beacon import list_keys  # noqa: E402
from quill.apps.beacon.commands import Command, CommandPalette  # noqa: E402
from quill.apps.beacon.db import BeaconStore  # noqa: E402
from quill.apps.beacon.model import Attachment, Beacon, Resource, SavedSearch, Trail  # noqa: E402


class _Key:
    """A key event with only what the handlers read."""

    def __init__(self, code: int, *, modifiers: bool = False) -> None:
        self.code = code
        self.modifiers = modifiers
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self.code

    def HasAnyModifiers(self) -> bool:  # noqa: N802 - wx's name
        return self.modifiers

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx's name
        self.skipped = skip


def _char_hook(window: wx.Window, code: int) -> None:
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(code)
    event.SetEventObject(window)
    window.ProcessEvent(event)


def _focus(monkeypatch, *targets, window) -> None:
    for module in targets:
        monkeypatch.setattr(module, "focused", lambda: window)


@pytest.fixture
def app():
    return shared_wx_app()


@pytest.fixture
def parent(app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


# -- 1. Command Palette -------------------------------------------------------------


def _palette(parent, monkeypatch):
    ran: list[str] = []
    commands = [
        Command(name, "", lambda n=name: ran.append(n)) for name in ("Alpha", "Beta", "Gamma")
    ]
    dlg = CommandPalette(parent, commands)
    ended: list[int] = []
    monkeypatch.setattr(dlg, "EndModal", ended.append)
    return dlg, ended


def test_palette_highlights_the_first_match_so_enter_in_the_filter_runs_it(parent, monkeypatch):
    dlg, ended = _palette(parent, monkeypatch)
    try:
        assert dlg.list.GetSelection() == 0
        dlg.filter.SetValue("gam")  # EVT_TEXT repopulates
        dlg._on_text(None)
        assert dlg.list.GetCount() == 1 and dlg.list.GetSelection() == 0
        dlg._activate()  # what EVT_TEXT_ENTER in the filter calls
        assert ended == [wx.ID_OK]
        assert dlg.chosen().name == "Gamma"
    finally:
        dlg.Destroy()


def test_palette_down_inside_the_list_is_the_lists_own(parent, monkeypatch):
    from quill.apps.beacon import commands

    dlg, _ended = _palette(parent, monkeypatch)
    try:
        dlg.list.SetSelection(2)
        _focus(monkeypatch, commands, window=dlg.list)
        event = _Key(wx.WXK_DOWN)
        dlg._on_key(event)
        assert event.skipped  # the list moves itself; nothing pulls it back to row 1
        assert dlg.list.GetSelection() == 2
    finally:
        dlg.Destroy()


def test_palette_down_in_the_filter_moves_into_the_list_without_resetting(parent, monkeypatch):
    from quill.apps.beacon import commands

    dlg, _ended = _palette(parent, monkeypatch)
    try:
        dlg.list.SetSelection(1)
        _focus(monkeypatch, commands, window=dlg.filter)
        event = _Key(wx.WXK_DOWN)
        dlg._on_key(event)
        assert not event.skipped
        assert dlg.list.GetSelection() == 1
    finally:
        dlg.Destroy()


def test_palette_enter_in_the_list_runs_the_selected_command(parent, monkeypatch):
    from quill.apps.beacon import commands

    dlg, ended = _palette(parent, monkeypatch)
    try:
        dlg.list.SetSelection(1)
        _focus(monkeypatch, commands, window=dlg.list)
        dlg._on_key(_Key(wx.WXK_RETURN))
        assert ended == [wx.ID_OK]
        assert dlg.chosen().name == "Beta"
    finally:
        dlg.Destroy()


# -- 3. Dialog lists: Enter and Delete ----------------------------------------------


def test_smart_collections_enter_edits_and_delete_removes(parent, tmp_path, monkeypatch):
    from quill.apps.beacon import dialogs

    store = BeaconStore(str(tmp_path / "sc.db"))
    store.put_saved_search(SavedSearch(name="Research", query="tag:research"))
    opened: list[str] = []

    class _Editor:
        def __init__(self, _parent, *, saved_search):
            opened.append(saved_search.name)

        def ShowModal(self):  # noqa: N802 - wx's name
            return wx.ID_CANCEL

        def Destroy(self):  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(dialogs, "SmartCollectionEditorDialog", _Editor)
    monkeypatch.setattr(dialogs, "show_message_box", lambda *a, **k: wx.YES)
    dlg = dialogs.SmartCollectionsDialog(parent, store)
    try:
        _focus(monkeypatch, list_keys, window=dlg.list)
        _char_hook(dlg, wx.WXK_RETURN)
        assert opened == ["Research"]
        _char_hook(dlg, wx.WXK_DELETE)
        assert store.list_saved_searches() == []
        assert dlg.list.GetCount() == 0
    finally:
        dlg.Destroy()


def test_smart_collections_enter_elsewhere_is_left_alone(parent, tmp_path, monkeypatch):
    from quill.apps.beacon import dialogs

    store = BeaconStore(str(tmp_path / "sc.db"))
    store.put_saved_search(SavedSearch(name="Research", query="tag:research"))
    monkeypatch.setattr(
        dialogs, "SmartCollectionEditorDialog", lambda *a, **k: pytest.fail("opened")
    )
    dlg = dialogs.SmartCollectionsDialog(parent, store)
    try:
        _focus(monkeypatch, list_keys, window=dlg.edit_btn)
        _char_hook(dlg, wx.WXK_RETURN)  # the focused button's own Enter, not ours
    finally:
        dlg.Destroy()


def test_trail_steps_enter_opens_the_current_step(parent, tmp_path, monkeypatch):
    from quill.apps.beacon.dialogs import TrailStepDialog

    store = BeaconStore(str(tmp_path / "t.db"))
    res = Resource(title="R", type="web", primary_uri="https://x")
    b = Beacon(resource_id=res.resource_id, title="Step")
    store.put_beacon(b, resource=res)
    trail = Trail(title="T", steps=[{"beacon_id": b.beacon_id, "note": "", "completed": False}])
    store.put_trail(trail)
    opened: list[str] = []
    dlg = TrailStepDialog(parent, store, trail, on_open_beacon=opened.append)
    try:
        _focus(monkeypatch, list_keys, window=dlg.list)
        _char_hook(dlg, wx.WXK_NUMPAD_ENTER)
        assert opened == [b.beacon_id]
    finally:
        dlg.Destroy()


def test_attachments_enter_opens_and_delete_removes(parent, tmp_path, monkeypatch):
    import webbrowser

    from quill.apps.beacon import dialogs

    store = BeaconStore(str(tmp_path / "a.db"))
    res = Resource(title="R", type="web", primary_uri="https://x")
    b = Beacon(resource_id=res.resource_id, title="T")
    store.put_beacon(b, resource=res)
    store.put_attachment(Attachment(beacon_id=b.beacon_id, name="u", kind="url", uri="https://y"))
    visited: list[str] = []
    monkeypatch.setattr(webbrowser, "open", visited.append)
    monkeypatch.setattr(dialogs, "show_message_box", lambda *a, **k: wx.YES)
    dlg = dialogs.AttachmentsDialog(parent, store, b.beacon_id, b.title)
    try:
        _focus(monkeypatch, list_keys, window=dlg.list)
        _char_hook(dlg, wx.WXK_RETURN)
        assert visited == ["https://y"]
        _char_hook(dlg, wx.WXK_DELETE)
        assert store.attachments_for(b.beacon_id) == []
    finally:
        dlg.Destroy()


# -- 2 and 4. The main window: sidebar and row menus ----------------------------------


@pytest.fixture
def frame(app, monkeypatch):
    monkeypatch.setenv("QUILLBEACON_DATA", tempfile.mkdtemp())
    from quill.apps.beacon.app import BeaconFrame

    # As in test_preferences.py: the tray and the bridge thread are never used here.
    monkeypatch.setattr(BeaconFrame, "_start_tray", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_start_capture_bridge", lambda self: None)
    f = BeaconFrame()
    said: list[str] = []
    monkeypatch.setattr(f.announcer, "say", lambda msg, *a, **k: said.append(msg))
    f.said = said
    yield f
    f.Close()
    if f:
        f.Destroy()


def _row(frame, text: str) -> int:
    for i in range(frame.dest_list.GetCount()):
        if text in frame.dest_list.GetString(i):
            return i
    raise AssertionError(f"no sidebar row with {text!r}")


def _with_trail_and_collection(frame) -> Trail:
    frame.store._ensure_collection("Reading")
    frame.store.conn.commit()
    trail = Trail(title="Learn", steps=[])
    frame.store.put_trail(trail)
    frame._refresh_sidebar()
    return trail


def test_arrowing_onto_a_trail_opens_nothing(frame, monkeypatch):
    _with_trail_and_collection(frame)
    monkeypatch.setattr(frame, "_open_trail", lambda t: pytest.fail("opened on arrow"))
    frame.current_scope = "all"
    frame.dest_list.SetSelection(_row(frame, "> Learn"))
    list_keys.select_destination(frame)
    assert frame.current_scope == "all"


def test_enter_on_a_trail_opens_it(frame, monkeypatch):
    trail = _with_trail_and_collection(frame)
    opened: list[str] = []
    monkeypatch.setattr(frame, "_open_trail", lambda t: opened.append(t.trail_id))
    frame.dest_list.SetSelection(_row(frame, "> Learn"))
    event = _Key(wx.WXK_RETURN)
    list_keys.on_destination_key(frame, event)
    assert opened == [trail.trail_id]
    assert not event.skipped


def test_arrow_scopes_and_enter_opens_a_collection(frame):
    _with_trail_and_collection(frame)
    frame.dest_list.SetSelection(_row(frame, "Reading"))
    list_keys.select_destination(frame)
    assert frame.current_scope == "collection:Reading"
    frame.current_scope = "all"
    list_keys.open_destination(frame)
    assert frame.current_scope == "collection:Reading"


def test_edit_open_enter_on_the_sidebar_opens_the_destination(frame, monkeypatch):
    trail = _with_trail_and_collection(frame)
    opened: list[str] = []
    monkeypatch.setattr(frame, "_open_trail", lambda t: opened.append(t.trail_id))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.dest_list)
    frame.dest_list.SetSelection(_row(frame, "> Learn"))
    frame._on_open(None)  # Edit > Open's Enter accelerator lands here
    assert opened == [trail.trail_id]


def test_f2_on_a_collection_opens_the_collection_editor(frame, monkeypatch):
    _with_trail_and_collection(frame)
    edited: list[str] = []
    monkeypatch.setattr(
        frame, "_on_collection_editor", lambda _e: edited.append(frame.current_scope)
    )
    frame.dest_list.SetSelection(_row(frame, "Reading"))
    list_keys.select_destination(frame)
    list_keys.on_destination_key(frame, _Key(wx.WXK_F2))
    assert edited == ["collection:Reading"]


def _access_keys(rows) -> list[str]:
    keys = []
    for row in rows:
        if row is None:
            continue
        match = re.search(r"&(\w)", row[0])
        assert match, row[0]
        keys.append(match.group(1).lower())
    return keys


def _with_bookmark(frame) -> Beacon:
    res = Resource(title="Page", type="web", primary_uri="https://example.com")
    b = Beacon(resource_id=res.resource_id, title="Page")
    frame.store.put_beacon(b, resource=res)
    frame.current_scope = "all"
    frame._refresh_results()
    frame.results.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
    return b


def test_bookmark_menu_leads_with_open_and_shows_real_keys(frame, monkeypatch):
    b = _with_bookmark(frame)
    rows = list_keys.bookmark_menu_rows(frame)
    assert rows[0][0] == "&Open\tEnter"
    labels = [r[0] for r in rows if r is not None]
    assert all("\t" in label for label in labels)
    assert "&Trash\tDelete" in labels and "&Rename...\tF2" in labels
    keys = _access_keys(rows)
    assert len(keys) == len(set(keys))
    opened: list[str] = []
    monkeypatch.setattr(frame, "_open_beacon", lambda beacon: opened.append(beacon.beacon_id))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.results)
    rows[0][1]()
    assert opened == [b.beacon_id]


def test_bookmark_menu_in_trash_offers_restore(frame):
    _with_bookmark(frame)
    frame.current_scope = "trash"
    labels = [r[0] for r in list_keys.bookmark_menu_rows(frame) if r is not None]
    assert "R&estore\tShift+Delete" in labels and "&Trash\tDelete" not in labels


def test_destination_menus_lead_with_open(frame):
    _with_trail_and_collection(frame)
    frame.store.put_saved_search(SavedSearch(name="Smart", query="x"))
    frame._refresh_sidebar()
    for text, rest in (
        ("Reading", ["&Edit Collection...\tF2", "&Delete Collection...\tDelete"]),
        (
            "> Learn",
            [
                "&Trail Editor...\tCtrl+Alt+T",
                "Re&name Trail...\tF2",
                "&Delete Trail...\tDelete",
            ],
        ),
        ("[smart] Smart", ["&Manage Smart Collections...\tCtrl+Alt+Shift+G"]),
    ):
        frame.dest_list.SetSelection(_row(frame, text))
        rows = list_keys.destination_menu_rows(frame)
        assert [r[0] for r in rows] == ["&Open\tEnter", *rest]
        keys = _access_keys(rows)
        assert len(keys) == len(set(keys))


def test_context_menu_event_pops_the_row_menu_once(frame, monkeypatch):
    _with_bookmark(frame)
    shown: list[object] = []
    monkeypatch.setattr(list_keys, "popup", lambda window, rows: shown.append(window) or True)
    event = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU)
    event.SetEventObject(frame.results)
    frame.results.ProcessEvent(event)  # the Applications key, Shift+F10, right-click
    assert shown == [frame.results]


def test_context_menu_with_nothing_selected_says_so(frame, monkeypatch):
    monkeypatch.setattr(list_keys, "popup", lambda *a: pytest.fail("menu with no row"))
    frame.current_scope = "trash"
    frame._refresh_results()
    assert list_keys.show_row_menu(frame, frame.results) is False
    assert frame.said[-1] == "No bookmark selected."


def test_build_menu_maps_each_item_to_its_action(app):
    ran: list[str] = []
    menu, actions = list_keys.build_menu([("&One\tF2", lambda: ran.append("one")), None])
    try:
        assert menu.GetMenuItemCount() == 2
        next(iter(actions.values()))()
        assert ran == ["one"]
    finally:
        menu.Destroy()
