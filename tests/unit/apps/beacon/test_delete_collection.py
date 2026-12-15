"""Delete Collection: one handler, three routes, a plain question, and Ctrl+Z.

Every test drives the real :class:`BeaconFrame` handler. The question is the
one seam (``collections_ui.show_modal_dialog``), answered **Cancel** unless a
test says otherwise, because cancel is the branch people forget to write.
Focus is said through ``list_keys.focused``, the seam the sidebar keys use.
"""

from __future__ import annotations

import tempfile

import pytest

wx = pytest.importorskip("wx")

from quill.apps.beacon import collections_ui, list_keys, routing  # noqa: E402
from quill.apps.beacon.model import Beacon, Resource, SavedSearch, Trail  # noqa: E402


class _Asked:
    """Records each confirmation and answers it (Cancel by default)."""

    def __init__(self) -> None:
        self.answer = wx.ID_CANCEL
        self.questions: list[str] = []
        self.styles: list[int] = []
        self.labels: list[tuple[str, str]] = []


@pytest.fixture
def asked(monkeypatch) -> _Asked:
    record = _Asked()

    class _Dialog:
        def __init__(self, _parent, message, caption, style) -> None:
            assert caption == "Delete Collection"
            record.questions.append(message)
            record.styles.append(style)

        def SetOKCancelLabels(self, ok, cancel):  # noqa: N802 - wx's name
            record.labels.append((ok, cancel))
            return True

        def Destroy(self):  # noqa: N802 - wx's name
            return True

    monkeypatch.setattr(collections_ui.wx, "MessageDialog", _Dialog)
    monkeypatch.setattr(collections_ui, "show_modal_dialog", lambda _d, _label: record.answer)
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


def _bookmark(frame, title: str, collections: list[str]) -> Beacon:
    res = Resource(title=title, type="web", primary_uri=f"https://example.com/{title}")
    b = Beacon(resource_id=res.resource_id, title=title, collections=collections)
    frame.store.put_beacon(b, resource=res)
    return b


def _library(frame) -> dict[str, Beacon]:
    """Recipes holds two bookmarks (one also in Kitchen); Kitchen and Zoo follow it."""
    books = {
        "soup": _bookmark(frame, "soup", ["Recipes", "Kitchen"]),
        "bread": _bookmark(frame, "bread", ["Recipes"]),
        "pan": _bookmark(frame, "pan", ["Kitchen"]),
    }
    frame.store._ensure_collection("Zoo")
    frame.store.conn.commit()
    frame._refresh_sidebar()
    return books


def _row(frame, text: str) -> int:
    for i in range(frame.dest_list.GetCount()):
        if frame.dest_list.GetString(i).strip() == text:
            return i
    raise AssertionError(f"no sidebar row {text!r}")


def _select(frame, text: str) -> None:
    frame.dest_list.SetSelection(_row(frame, text))
    list_keys.select_destination(frame)


def _names(frame) -> list[str]:
    return [c.name for c in frame.store.list_collections()]


# -- confirm and cancel ------------------------------------------------------------------


def test_cancel_changes_nothing_and_says_nothing(frame, asked):
    books = _library(frame)
    _select(frame, "Recipes")
    frame.said.clear()
    frame._on_delete_collection(None)
    assert len(asked.questions) == 1
    assert "Recipes" in _names(frame)
    assert frame.store.get_beacon(books["bread"].beacon_id).collections == ["Recipes"]
    assert frame.said == []
    assert not frame.undo.can_undo()


def test_confirm_deletes_the_grouping_and_keeps_every_bookmark(frame, asked):
    books = _library(frame)
    _select(frame, "Recipes")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert "Recipes" not in _names(frame)
    soup = frame.store.get_beacon(books["soup"].beacon_id)
    bread = frame.store.get_beacon(books["bread"].beacon_id)
    assert soup is not None and bread is not None  # nothing deleted, nothing trashed
    assert soup.collections == ["Kitchen"] and not soup.trashed
    assert bread.collections == [] and not bread.trashed
    assert soup.dirty == 1  # sync carries the change to other devices
    assert frame.said[-1] == (
        "Deleted the collection Recipes; its 2 bookmarks are kept. Ctrl+Z undoes it."
    )


def test_the_question_names_the_collection_and_what_happens(frame, asked):
    _library(frame)
    _select(frame, "Recipes")
    frame._on_delete_collection(None)
    question = asked.questions[0]
    assert question.startswith("Delete the collection Recipes?")
    assert "Its 2 bookmarks are kept" in question
    assert "removes only the grouping" in question
    assert "no file or web page is touched" in question
    assert "Ctrl+Z undoes this." in question
    # Destructive: Cancel is the default, so Enter and Escape both keep it.
    assert asked.styles[0] & wx.CANCEL_DEFAULT
    assert asked.styles[0] & wx.OK and asked.styles[0] & wx.CANCEL
    assert asked.labels == [("&Delete", "Cancel")]


def test_the_question_warns_about_a_routing_rule_and_a_scoped_smart_collection(frame, asked):
    _library(frame)
    routing.save_rules(frame.data_dir, [routing.Rule(keyword="cooking", collection="Recipes")])
    frame.store.put_saved_search(SavedSearch(name="Quick", query="x", scope_collection="Recipes"))
    frame._refresh_sidebar()
    _select(frame, "Recipes")
    frame._on_delete_collection(None)
    question = asked.questions[0]
    assert "A routing rule still files new bookmarks into Recipes" in question
    assert "Preferences (Ctrl+,)" in question
    assert "One smart collection is limited to Recipes" in question


def test_an_empty_collection_says_so(frame, asked):
    _library(frame)
    _select(frame, "Zoo")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert "It is empty, so no bookmark is affected." in asked.questions[0]
    assert frame.said[-1] == "Deleted the collection Zoo, which was empty. Ctrl+Z undoes it."


def test_one_bookmark_is_said_in_words(frame, asked):
    _bookmark(frame, "only", ["Solo"])
    frame._refresh_sidebar()
    _select(frame, "Solo")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert "Its one bookmark is kept" in asked.questions[0]
    assert frame.said[-1] == (
        "Deleted the collection Solo; its one bookmark is kept. Ctrl+Z undoes it."
    )


# -- undo -------------------------------------------------------------------------------


def test_ctrl_z_puts_the_collection_and_its_memberships_back(frame, asked):
    books = _library(frame)
    original = frame.store.collection_by_name("Recipes")
    _select(frame, "Recipes")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    frame._on_undo(None)
    restored = frame.store.collection_by_name("Recipes")
    assert restored is not None and restored.collection_id == original.collection_id
    soup = frame.store.get_beacon(books["soup"].beacon_id)
    assert sorted(soup.collections) == ["Kitchen", "Recipes"]
    assert frame.store.get_beacon(books["bread"].beacon_id).collections == ["Recipes"]
    assert frame.said[-1] == "Undid: Delete the collection Recipes"
    assert frame.dest_list.GetStringSelection().strip() == "Recipes"
    assert frame.current_scope == "collection:Recipes"


# -- where focus lands --------------------------------------------------------------------


def test_focus_lands_on_the_next_collection(frame, asked):
    _library(frame)  # Kitchen, Recipes, Zoo
    _select(frame, "Recipes")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert frame.dest_list.GetStringSelection().strip() == "Zoo"
    assert frame.current_scope == "collection:Zoo"


def test_focus_lands_on_the_previous_collection_after_the_last(frame, asked):
    _library(frame)
    _select(frame, "Zoo")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert frame.dest_list.GetStringSelection().strip() == "Recipes"


def test_focus_lands_on_collections_when_none_are_left(frame, asked):
    frame.store._ensure_collection("Only")
    frame.store.conn.commit()
    frame._refresh_sidebar()
    _select(frame, "Only")
    asked.answer = wx.ID_OK
    frame._on_delete_collection(None)
    assert frame.store.list_collections() == []
    assert frame.dest_list.GetStringSelection() == "Collections"
    assert frame.current_scope == "collections"


# -- the three routes -------------------------------------------------------------------


def test_delete_on_the_sidebar_deletes_the_collection_not_a_bookmark(frame, asked, monkeypatch):
    books = _library(frame)
    frame.current_scope = "all"
    frame._refresh_results()
    frame.results.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
    frame.dest_list.SetSelection(_row(frame, "Recipes"))
    monkeypatch.setattr(list_keys, "focused", lambda: frame.dest_list)
    asked.answer = wx.ID_OK
    frame._on_trash(wx.CommandEvent(wx.wxEVT_MENU))  # Edit > Trash's Delete accelerator
    assert "Recipes" not in _names(frame)
    assert not any(frame.store.get_beacon(b.beacon_id).trashed for b in books.values())


def test_delete_key_on_the_sidebar_reaches_the_same_handler(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, "Kitchen"))

    class _Key:
        def GetKeyCode(self):  # noqa: N802 - wx's name
            return wx.WXK_DELETE

        def HasAnyModifiers(self):  # noqa: N802 - wx's name
            return False

        def Skip(self, _skip=True):  # noqa: N802 - wx's name
            pytest.fail("Delete was passed on")

    list_keys.on_destination_key(frame, _Key())
    assert len(asked.questions) == 1 and "Kitchen" in asked.questions[0]


def test_the_row_menu_offers_delete_collection(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, "Kitchen"))
    rows = [r for r in list_keys.destination_menu_rows(frame) if r is not None]
    label, action = rows[-1]
    assert label == "&Delete Collection...\tDelete"
    asked.answer = wx.ID_OK
    action()
    assert "Kitchen" not in _names(frame)


def test_the_tools_menu_row_shows_its_key(frame):
    bar = frame.GetMenuBar()
    tools = bar.GetMenu(bar.FindMenu("Tools"))
    labels = [item.GetItemLabel() for item in tools.GetMenuItems()]
    assert "D&elete Collection...\tAlt+Delete" in labels
    index = labels.index("D&elete Collection...\tAlt+Delete")
    assert labels[index - 1] == "&Collection Editor...\tCtrl+Shift+C"


def test_the_command_palette_lists_it(frame, monkeypatch):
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
    match = [c for c in seen[0] if c.name == "Delete Collection"]
    assert match and match[0].shortcut == "Alt+Delete"


# -- refusals ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("row", "reason"),
    [
        (
            "Inbox",
            "Inbox is built in, so it cannot be deleted. Only collections you made can be.",
        ),
        (
            "Collections",
            "Collections is built in, so it cannot be deleted. Only collections you made can be.",
        ),
        (
            "[smart] Quick",
            "Quick is a smart collection. Delete it in the Smart Collections Manager "
            "(Ctrl+Alt+Shift+G).",
        ),
        (
            "> Learn (0/0)",
            "Learn is a trail, not a collection. Delete it with Delete Trail (Alt+Shift+Delete).",
        ),
    ],
)
def test_rows_that_are_not_collections_are_refused_with_a_reason(frame, asked, row, reason):
    _library(frame)
    frame.store.put_saved_search(SavedSearch(name="Quick", query="x"))
    frame.store.put_trail(Trail(title="Learn", steps=[]))
    frame._refresh_sidebar()
    frame.dest_list.SetSelection(_row(frame, row))
    before = _names(frame)
    frame._on_delete_collection(None)
    assert asked.questions == []
    assert frame.said[-1] == reason
    assert _names(frame) == before


def test_nothing_selected_is_refused(frame, asked):
    _library(frame)
    frame.dest_list.SetSelection(wx.NOT_FOUND)
    frame._on_delete_collection(None)
    assert asked.questions == []
    assert frame.said[-1].startswith("No collection is selected.")


# -- F2, the partner --------------------------------------------------------------------


class _F2:
    def GetKeyCode(self):  # noqa: N802 - wx's name
        return wx.WXK_F2

    def HasAnyModifiers(self):  # noqa: N802 - wx's name
        return False

    def Skip(self, _skip=True):  # noqa: N802 - wx's name
        pytest.fail("F2 was passed on")


def test_f2_on_the_sidebar_edits_the_collection_not_a_bookmark(frame, monkeypatch):
    _library(frame)
    _select(frame, "Recipes")
    edited: list[str] = []
    monkeypatch.setattr(frame, "_on_collection_editor", lambda _e: edited.append("editor"))
    monkeypatch.setattr(wx, "GetTextFromUser", lambda *a, **k: pytest.fail("renamed a bookmark"))
    list_keys.on_destination_key(frame, _F2())
    assert edited == ["editor"]


def test_f2_on_a_built_in_row_says_why(frame, monkeypatch):
    _library(frame)
    frame.dest_list.SetSelection(_row(frame, "Inbox"))
    monkeypatch.setattr(frame, "_on_collection_editor", lambda _e: pytest.fail("opened"))
    list_keys.on_destination_key(frame, _F2())
    assert frame.said[-1] == (
        "Inbox is built in, so it cannot be renamed. Only collections you made can be."
    )


def test_renaming_in_the_editor_keeps_the_sidebar_on_it(frame, monkeypatch):
    books = _library(frame)
    _select(frame, "Recipes")

    class _Editor:
        def __init__(self, _parent, *, collection=None, existing_names=None):
            self.collection = collection

        def ShowModal(self):  # noqa: N802 - wx's name
            return wx.ID_OK

        def result(self):
            return {
                "collection_id": self.collection.collection_id,
                "name": "Cooking",
                "description": "",
                "parent_id": None,
                "sharing": "private",
                "color": "",
            }

        def Destroy(self):  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(collections_ui, "CollectionEditorDialog", _Editor)
    frame._on_collection_editor(None)
    assert frame.current_scope == "collection:Cooking"
    assert frame.dest_list.GetStringSelection().strip() == "Cooking"
    assert "Cooking" in frame.store.get_beacon(books["bread"].beacon_id).collections
    assert frame.said[-1] == "Renamed the collection Recipes to Cooking"
