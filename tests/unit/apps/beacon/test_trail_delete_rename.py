"""Delete Trail and Rename Trail: one handler each, every route, a plain question, Ctrl+Z.

Every test drives the real :class:`BeaconFrame`. The delete question is the
collection code's (``collections_ui.confirm``) and the new name comes from
``trails_ui.ask_name``'s dialog; both are answered **Cancel** unless a test
says otherwise, because cancel is the branch people forget to write. Focus is
said through ``list_keys.focused``, the seam the sidebar keys use.
"""

from __future__ import annotations

import tempfile

import pytest

wx = pytest.importorskip("wx")

from quill.apps.beacon import collections_ui, list_keys, trails_ui  # noqa: E402
from quill.apps.beacon.model import Beacon, Resource, Trail  # noqa: E402


class _Asked:
    """Records each question and answers it (Cancel by default)."""

    def __init__(self) -> None:
        self.answer = wx.ID_CANCEL
        self.name = ""  # what the rename field holds when OK is pressed
        self.questions: list[str] = []
        self.captions: list[str] = []
        self.styles: list[int] = []
        self.labels: list[tuple[str, str]] = []
        self.prefilled: list[str] = []


@pytest.fixture
def asked(monkeypatch) -> _Asked:
    record = _Asked()

    class _Question:
        def __init__(self, _parent, message, caption, style) -> None:
            record.questions.append(message)
            record.captions.append(caption)
            record.styles.append(style)

        def SetOKCancelLabels(self, ok, cancel):  # noqa: N802 - wx's name
            record.labels.append((ok, cancel))
            return True

        def Destroy(self):  # noqa: N802 - wx's name
            return True

    class _NameField:
        def __init__(self, _parent, message, caption) -> None:
            record.questions.append(message)
            record.captions.append(caption)

        def SetValue(self, value):  # noqa: N802 - wx's name
            record.prefilled.append(value)

        def GetValue(self):  # noqa: N802 - wx's name
            return record.name

        def Destroy(self):  # noqa: N802 - wx's name
            return True

    monkeypatch.setattr(collections_ui.wx, "MessageDialog", _Question)
    monkeypatch.setattr(collections_ui, "show_modal_dialog", lambda _d, _label: record.answer)
    monkeypatch.setattr(trails_ui.wx, "TextEntryDialog", _NameField)
    monkeypatch.setattr(trails_ui, "show_modal_dialog", lambda _d, _label: record.answer)
    return record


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


def _bookmark(frame, title: str) -> Beacon:
    res = Resource(title=title, type="web", primary_uri=f"https://example.com/{title}")
    b = Beacon(resource_id=res.resource_id, title=title, collections=["Kitchen"])
    frame.store.put_beacon(b, resource=res)
    return b


def _library(frame) -> dict[str, object]:
    """Three trails after one collection: Basics (two bookmarks), Cooking (one, done), Zebra."""
    soup, bread = _bookmark(frame, "soup"), _bookmark(frame, "bread")
    basics = Trail(
        title="Basics",
        steps=[
            {"beacon_id": soup.beacon_id, "note": "start", "completed": True},
            {"beacon_id": bread.beacon_id, "note": "then", "completed": False},
            {"beacon_id": soup.beacon_id, "note": "again", "completed": False},
        ],
    )
    cooking = Trail(title="Cooking", steps=[{"beacon_id": soup.beacon_id, "note": ""}])
    zebra = Trail(title="Zebra", steps=[])
    for trail in (basics, cooking, zebra):
        frame.store.put_trail(trail)
    frame._refresh_sidebar()
    return {"soup": soup, "bread": bread, "basics": basics, "cooking": cooking, "zebra": zebra}


def _row(frame, text: str) -> int:
    for i in range(frame.dest_list.GetCount()):
        if frame.dest_list.GetString(i).strip() == text:
            return i
    raise AssertionError(f"no sidebar row {text!r}")


def _trail_row(frame, title: str) -> int:
    for i in range(frame.dest_list.GetCount()):
        kind, value = list_keys.destination_at(frame, i)
        if kind == "trail" and value.title == title:
            return i
    raise AssertionError(f"no trail row {title!r}")


def _select_trail(frame, title: str) -> None:
    frame.dest_list.SetSelection(_trail_row(frame, title))


def _titles(frame) -> list[str]:
    return [t.title for t in frame.store.list_trails()]


def _selected_trail_title(frame) -> str:
    kind, value = list_keys.destination_at(frame, frame.dest_list.GetSelection())
    return value.title if kind == "trail" else ""


class _Key:
    """A key arriving at the sidebar's own key handler."""

    def __init__(self, code: int) -> None:
        self.code = code

    def GetKeyCode(self):  # noqa: N802 - wx's name
        return self.code

    def HasAnyModifiers(self):  # noqa: N802 - wx's name
        return False

    def Skip(self, _skip=True):  # noqa: N802 - wx's name
        pytest.fail("the key was passed on")


# -- delete: cancel and confirm ------------------------------------------------------------


def test_cancel_keeps_the_trail_and_says_nothing(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    frame.said.clear()
    frame._on_delete_trail(None)
    assert asked.captions == ["Delete Trail"]
    assert "Basics" in _titles(frame)
    assert frame.said == []
    assert not frame.undo.can_undo()


def test_confirm_deletes_the_trail_and_keeps_every_bookmark(frame, asked):
    books = _library(frame)
    _select_trail(frame, "Basics")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert _titles(frame) == ["Cooking", "Zebra"]
    for key in ("soup", "bread"):
        kept = frame.store.get_beacon(books[key].beacon_id)
        assert kept is not None and not kept.trashed and kept.collections == ["Kitchen"]
    # A step repeated on a trail is still one bookmark.
    assert frame.said[-1] == (
        "Deleted the trail Basics; the 2 bookmarks on it are kept. Ctrl+Z undoes it."
    )


def test_the_question_names_the_trail_and_what_is_kept(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    frame._on_delete_trail(None)
    question = asked.questions[0]
    assert question.startswith("Delete the trail Basics?")
    assert "Its 3 steps go with it, but the 2 bookmarks they point to are kept." in question
    assert "every bookmark stays in your library" in question
    assert "no file or web page is touched" in question
    assert "Your progress (1 of 3 done) goes with the trail." in question
    assert question.endswith("Ctrl+Z undoes this.")
    # Destructive: Cancel is the default, so Enter and Escape both keep it.
    assert asked.styles[0] & wx.CANCEL_DEFAULT
    assert asked.labels == [("&Delete", "Cancel")]


def test_a_trail_with_no_steps_says_so(frame, asked):
    _library(frame)
    _select_trail(frame, "Zebra")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert "It has no steps, so no bookmark is affected." in asked.questions[0]
    assert frame.said[-1] == "Deleted the trail Zebra, which had no bookmarks. Ctrl+Z undoes it."


def test_one_bookmark_is_said_in_words(frame, asked):
    _library(frame)
    _select_trail(frame, "Cooking")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert (
        "Its one step goes with it, but the one bookmark it points to is kept."
        in asked.questions[0]
    )
    assert frame.said[-1] == (
        "Deleted the trail Cooking; the one bookmark on it is kept. Ctrl+Z undoes it."
    )


# -- delete: undo and focus ------------------------------------------------------------------


def test_ctrl_z_puts_the_trail_back_with_its_id_steps_and_progress(frame, asked):
    books = _library(frame)
    original = books["basics"]
    _select_trail(frame, "Basics")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    frame._on_undo(None)
    restored = frame.store.get_trail(original.trail_id)
    assert restored is not None
    assert restored.title == "Basics"
    assert restored.steps == original.steps  # same order, same notes, same done marks
    assert _titles(frame) == ["Basics", "Cooking", "Zebra"]
    assert frame.said[-1] == "Undid: Delete the trail Basics"
    assert _selected_trail_title(frame) == "Basics"


def test_focus_lands_on_the_next_trail(frame, asked):
    _library(frame)
    _select_trail(frame, "Cooking")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert _selected_trail_title(frame) == "Zebra"


def test_focus_lands_on_the_previous_trail_after_the_last(frame, asked):
    _library(frame)
    _select_trail(frame, "Zebra")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert _selected_trail_title(frame) == "Cooking"


def test_focus_lands_on_the_row_above_when_no_trail_is_left(frame, asked):
    frame.store._ensure_collection("Kitchen")
    frame.store.conn.commit()
    frame.store.put_trail(Trail(title="Only", steps=[]))
    frame._refresh_sidebar()
    _select_trail(frame, "Only")
    asked.answer = wx.ID_OK
    frame._on_delete_trail(None)
    assert frame.store.list_trails() == []
    assert frame.dest_list.GetStringSelection().strip() == "Kitchen"


# -- delete: every route reaches the one handler ---------------------------------------------


def test_delete_key_on_a_trail_row_deletes_the_trail(frame, asked):
    _library(frame)
    _select_trail(frame, "Zebra")
    asked.answer = wx.ID_OK
    list_keys.on_destination_key(frame, _Key(wx.WXK_DELETE))
    assert asked.captions == ["Delete Trail"]
    assert "Zebra" not in _titles(frame)


def test_edit_trash_accelerator_on_a_trail_row_deletes_the_trail_not_a_bookmark(
    frame, asked, monkeypatch
):
    books = _library(frame)
    frame.current_scope = "all"
    frame._refresh_results()
    frame.results.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
    _select_trail(frame, "Zebra")
    monkeypatch.setattr(list_keys, "focused", lambda: frame.dest_list)
    asked.answer = wx.ID_OK
    frame._on_trash(wx.CommandEvent(wx.wxEVT_MENU))  # Edit > Trash's Delete accelerator
    assert "Zebra" not in _titles(frame)
    assert not any(frame.store.get_beacon(books[k].beacon_id).trashed for k in ("soup", "bread"))


def test_delete_on_a_collection_row_still_deletes_the_collection(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, "Kitchen"))
    list_keys.on_destination_key(frame, _Key(wx.WXK_DELETE))
    assert asked.captions == ["Delete Collection"]


def test_the_row_menu_offers_rename_and_delete_trail(frame, asked):
    _library(frame)
    _select_trail(frame, "Zebra")
    rows = [r for r in list_keys.destination_menu_rows(frame) if r is not None]
    labels = [label for label, _action in rows]
    assert labels[-2:] == ["Re&name Trail...\tF2", "&Delete Trail...\tDelete"]
    asked.answer = wx.ID_OK
    rows[-1][1]()
    assert "Zebra" not in _titles(frame)


def test_the_tools_menu_rows_show_their_keys(frame):
    bar = frame.GetMenuBar()
    tools = bar.GetMenu(bar.FindMenu("Tools"))
    labels = [item.GetItemLabel() for item in tools.GetMenuItems()]
    index = labels.index("&Trail Editor...\tCtrl+Alt+T")
    assert labels[index + 1] == "Re&name Trail...\tAlt+Shift+F2"
    assert labels[index + 2] == "Delete Tra&il...\tAlt+Shift+Delete"


def test_the_command_palette_lists_both(frame, monkeypatch):
    seen: list[list] = []

    class _Palette:
        def __init__(self, _parent, cmds):
            seen.append(cmds)

        def ShowModal(self):  # noqa: N802 - wx's name
            return wx.ID_CANCEL

        def Destroy(self):  # noqa: N802 - wx's name
            pass

    import quill.apps.beacon.app as appmod

    monkeypatch.setattr(appmod, "CommandPalette", _Palette)
    frame._on_palette(None)
    keys = {c.name: c.shortcut for c in seen[0]}
    assert keys["Rename Trail"] == "Alt+Shift+F2"
    assert keys["Delete Trail"] == "Alt+Shift+Delete"


@pytest.mark.parametrize(
    ("row", "reason"),
    [
        ("Inbox", "Inbox is not a trail. Trails are listed last in the sidebar."),
        (
            "Kitchen",
            "Kitchen is a collection, not a trail. Delete it with Delete Collection (Alt+Delete).",
        ),
    ],
)
def test_rows_that_are_not_trails_are_refused_with_a_reason(frame, asked, row, reason):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, row))
    frame._on_delete_trail(None)
    assert asked.questions == []
    assert frame.said[-1] == reason
    assert len(_titles(frame)) == 3


def test_nothing_selected_is_refused(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(wx.NOT_FOUND)
    frame._on_delete_trail(None)
    assert asked.questions == []
    assert frame.said[-1] == "No trail is selected. Select one in the sidebar, then delete it."


def test_delete_collection_on_a_trail_points_to_delete_trail(frame, asked):
    _library(frame)
    _select_trail(frame, "Zebra")
    frame._on_delete_collection(None)
    assert asked.questions == []
    assert frame.said[-1] == (
        "Zebra is a trail, not a collection. Delete it with Delete Trail (Alt+Shift+Delete)."
    )


# -- rename ------------------------------------------------------------------------------------


def test_rename_cancel_keeps_the_name(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    frame.said.clear()
    frame._on_rename_trail(None)
    assert asked.captions == ["Rename Trail"]
    assert asked.prefilled == ["Basics"]  # the field starts on the current name
    assert "Basics" in _titles(frame)
    assert frame.said == []
    assert not frame.undo.can_undo()


def test_rename_confirm_keeps_the_id_and_the_sidebar_on_it(frame, asked):
    books = _library(frame)
    _select_trail(frame, "Basics")
    asked.answer, asked.name = wx.ID_OK, "  Python Basics  "
    frame._on_rename_trail(None)
    renamed = frame.store.get_trail(books["basics"].trail_id)
    assert renamed.title == "Python Basics"
    assert renamed.steps == books["basics"].steps
    assert _selected_trail_title(frame) == "Python Basics"
    assert frame.said[-1] == "Renamed the trail Basics to Python Basics. Ctrl+Z undoes it."


def test_ctrl_z_takes_the_rename_back(frame, asked):
    books = _library(frame)
    _select_trail(frame, "Basics")
    asked.answer, asked.name = wx.ID_OK, "Python Basics"
    frame._on_rename_trail(None)
    frame._on_undo(None)
    assert frame.store.get_trail(books["basics"].trail_id).title == "Basics"
    assert _selected_trail_title(frame) == "Basics"
    assert frame.said[-1] == "Undid: Rename the trail Basics to Python Basics"


def test_f2_on_a_trail_row_renames_the_trail_not_a_bookmark(frame, asked, monkeypatch):
    _library(frame)
    _select_trail(frame, "Zebra")
    monkeypatch.setattr(wx, "GetTextFromUser", lambda *a, **k: pytest.fail("renamed a bookmark"))
    monkeypatch.setattr(frame, "_on_collection_editor", lambda _e: pytest.fail("collection"))
    asked.answer, asked.name = wx.ID_OK, "Zoo"
    list_keys.on_destination_key(frame, _Key(wx.WXK_F2))
    assert "Zoo" in _titles(frame) and "Zebra" not in _titles(frame)


def test_an_empty_name_is_refused(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    asked.answer, asked.name = wx.ID_OK, "   "
    frame._on_rename_trail(None)
    assert "Basics" in _titles(frame)
    assert frame.said[-1] == "A trail needs a name, so Basics is unchanged."
    assert not frame.undo.can_undo()


def test_a_name_another_trail_has_is_refused(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    asked.answer, asked.name = wx.ID_OK, "cooking"
    frame._on_rename_trail(None)
    assert _titles(frame) == ["Basics", "Cooking", "Zebra"]
    assert frame.said[-1] == "Another trail is already called cooking, so Basics is unchanged."


def test_the_same_name_changes_nothing_and_says_nothing(frame, asked):
    _library(frame)
    _select_trail(frame, "Basics")
    frame.said.clear()
    asked.answer, asked.name = wx.ID_OK, "Basics"
    frame._on_rename_trail(None)
    assert frame.said == [] and not frame.undo.can_undo()


def test_rename_on_a_collection_row_points_to_the_collection_editor(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, "Kitchen"))
    frame._on_rename_trail(None)
    assert asked.questions == []
    assert frame.said[-1] == (
        "Kitchen is a collection, not a trail. Rename it with the Collection Editor (F2)."
    )
