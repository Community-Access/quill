"""Bookmarks: the Delete key does what the list says, and several rows are asked about (#3660).

The list's name told a screen-reader user "Delete takes everything selected",
but no key was bound: only the button deleted. And the button removed any
number of selected bookmarks at once with no question, in a window where
Shift+arrow selects twenty.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.media.bookmarks import BookmarkStore

wx = pytest.importorskip("wx")

from quill.ui import bookmarks_dialog  # noqa: E402

ANCHOR = "station:https://example.invalid/stream"


@pytest.fixture
def rig(wx_session_app, tmp_path, monkeypatch):
    store = BookmarkStore(tmp_path / "media_bookmarks.json")
    for second in (1, 2, 3, 4):
        store.add(ANCHOR, second * 1000, label=f"Mark {second}")
    said: list[str] = []
    asked: list[str] = []
    state = {"answer": wx.YES, "drive": None}

    def ask(message, _caption, _style, _parent=None, **_kw) -> int:
        asked.append(message)
        return state["answer"]

    monkeypatch.setattr(bookmarks_dialog, "show_message_box", ask)

    def show_modal(dialog, _title) -> int:
        listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        state["drive"](listbox)
        return wx.ID_CLOSE

    host = SimpleNamespace(frame=None, _announce=said.append, _show_modal_dialog=show_modal)

    def run(drive) -> None:
        state["drive"] = drive
        bookmarks_dialog.show_bookmarks(host, store=store)

    return SimpleNamespace(run=run, store=store, said=said, asked=asked, state=state)


def _press_delete(listbox) -> None:
    event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    event.SetKeyCode(wx.WXK_DELETE)
    event.SetEventObject(listbox)
    listbox.GetEventHandler().ProcessEvent(event)


def _select(listbox, *indexes: int) -> None:
    for index in list(listbox.GetSelections()):
        listbox.Deselect(index)
    for index in indexes:
        listbox.SetSelection(index)


def test_the_delete_key_removes_the_selected_bookmark(rig) -> None:
    def drive(listbox) -> None:
        _select(listbox, 1)
        _press_delete(listbox)
        assert listbox.GetCount() == 3
        assert list(listbox.GetSelections()) == [1], "the row that moved up, not the top"

    rig.run(drive)

    assert len(rig.store.all_bookmarks()) == 3
    assert rig.asked == [], "one bookmark goes without a question"
    assert "1 bookmark" in rig.said[-1] and rig.said[-1].startswith("Removed")


def test_several_selected_bookmarks_are_asked_about_and_no_keeps_them(rig) -> None:
    rig.state["answer"] = wx.NO

    def drive(listbox) -> None:
        _select(listbox, 0, 1, 2)
        _press_delete(listbox)
        assert listbox.GetCount() == 4
        assert list(listbox.GetSelections()) == [0, 1, 2], "the selection is left alone"

    rig.run(drive)

    assert rig.asked == ["Delete 3 bookmarks? This cannot be undone."]
    assert len(rig.store.all_bookmarks()) == 4
    assert rig.said[-1] == "No bookmarks were deleted."


def test_several_selected_bookmarks_go_after_yes(rig) -> None:
    def drive(listbox) -> None:
        _select(listbox, 0, 1, 2)
        _press_delete(listbox)
        assert listbox.GetCount() == 1

    rig.run(drive)

    assert len(rig.asked) == 1
    assert len(rig.store.all_bookmarks()) == 1
    assert "3 bookmarks" in rig.said[-1]


def test_other_keys_are_left_to_the_list(rig) -> None:
    def drive(listbox) -> None:
        _select(listbox, 0)
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(wx.WXK_F2)
        event.SetEventObject(listbox)
        listbox.GetEventHandler().ProcessEvent(event)
        assert listbox.GetCount() == 4

    rig.run(drive)

    assert rig.said == [] and rig.asked == []
