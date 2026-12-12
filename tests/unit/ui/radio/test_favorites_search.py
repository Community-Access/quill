"""Drive Manage Favorites through its actual text and timer bindings, offline."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation
from quill.ui.radio import favorites_manager_dialog as manager

wx = pytest.importorskip("wx")


class _Timer:
    def __init__(self, owner):
        self.owner = owner
        self.running = False

    def StartOnce(self, delay):  # noqa: N802
        assert 100 <= delay <= 500
        self.running = True
        return True

    def IsRunning(self):  # noqa: N802
        return self.running

    def Stop(self):  # noqa: N802
        self.running = False


@pytest.fixture
def panel(monkeypatch):
    store = RadioFavoritesStore()
    store.add(RadioStation(name="Jazz One", stream_url="one"), folder="Music")
    store.add(RadioStation(name="Jazz Two", stream_url="two"))
    store.add(RadioStation(name="News", stream_url="three"))
    tree, search, owner = Mock(), Mock(), Mock()
    search.GetValue.return_value = ""
    owner.IsBeingDeleted.return_value = False
    owner.GetId.return_value = 17
    first = Mock()
    tree.GetFirstChild.return_value = (first, None)
    timer = _Timer(owner)
    for widget in ("BoxSizer", "StaticText", "Button"):
        monkeypatch.setattr(wx, widget, Mock())
    for widget, control in (
        ("Dialog", owner),
        ("TextCtrl", search),
        ("TreeCtrl", tree),
        ("Timer", timer),
    ):
        monkeypatch.setattr(wx, widget, Mock(return_value=control))
    monkeypatch.setattr(manager, "dip_size", Mock())
    monkeypatch.setattr(manager, "bind_close_button", Mock())
    monkeypatch.setattr(manager, "apply_readable_tree_colours", Mock())
    monkeypatch.setattr(manager.favorites_details, "build", Mock())
    monkeypatch.setattr(manager.FavoritesManagerDialog, "_on_selection_changed", Mock())
    said = []
    dialog = manager.FavoritesManagerDialog(
        None, favorites=store, controller=None, announce_cb=said.append
    )
    search_events = {c.args[0]: c.args[1] for c in search.Bind.call_args_list}
    owner_events = {c.args[0]: c.args[1] for c in owner.Bind.call_args_list}
    tree.reset_mock()

    def type_text(value):
        search.GetValue.return_value = value
        search_events[wx.EVT_TEXT](Mock())

    def expire():
        timer.running = False
        owner_events[wx.EVT_TIMER](Mock())

    return SimpleNamespace(
        dialog=dialog,
        tree=tree,
        search=search,
        said=said,
        timer=timer,
        type=type_text,
        expire=expire,
        owner=owner,
        owner_events=owner_events,
        search_events=search_events,
    )


def test_typing_announces_only_the_settled_result_and_keeps_focus(panel):
    for value in ("j", "ja", "jaz", "jazz"):
        panel.type(value)
    assert not panel.said
    panel.tree.DeleteAllItems.assert_not_called()
    panel.expire()
    panel.tree.DeleteAllItems.assert_called_once()
    assert panel.tree.AppendItem.call_count == 2
    assert panel.said == ["2 matches for jazz"]
    panel.dialog._status.SetLabel.assert_called_with(panel.said[-1])
    panel.tree.SetFocus.assert_not_called()
    panel.type("jazz one")
    panel.expire()
    assert panel.said[-1] == "1 match for jazz one"
    panel.type("nothing")
    panel.expire()
    assert panel.said[-1] == "No matches for nothing"
    panel.type("")
    panel.expire()
    assert panel.said[-1] == "3 favorites, 1 folder"


def test_tab_applies_pending_query_before_the_tree_is_used(panel):
    panel.type("jazz")
    event = Mock()
    panel.search_events[wx.EVT_KILL_FOCUS](event)
    event.Skip.assert_called_once()
    assert not panel.timer.running
    panel.expire()
    panel.tree.DeleteAllItems.assert_called_once()
    assert panel.said == ["2 matches for jazz"]
    panel.type("news")
    panel.dialog._refresh_tree(keep_key="three")
    panel.expire()
    assert panel.tree.DeleteAllItems.call_count == 2
    assert panel.said == ["2 matches for jazz"]


def test_child_destruction_does_not_cancel_search_but_owner_destruction_does(panel):
    panel.type("jazz")
    destroy = panel.owner_events[wx.EVT_WINDOW_DESTROY]
    destroy(Mock(GetId=lambda: 18))
    assert panel.timer.running
    destroy(Mock(GetId=lambda: 17))
    assert not panel.timer.running
    panel.owner.IsBeingDeleted.return_value = True
    panel.expire()
    panel.tree.DeleteAllItems.assert_not_called()
    assert not panel.said


def test_queued_event_for_earlier_query_waits_for_the_new_pause(panel):
    panel.type("ja")
    panel.type("news")
    panel.owner_events[wx.EVT_TIMER](Mock())
    panel.tree.DeleteAllItems.assert_not_called()
    assert panel.timer.running
    panel.expire()
    assert panel.said == ["1 match for news"]
    assert panel.tree.SetItemData.call_args.args[-1] == ("station", "three")
