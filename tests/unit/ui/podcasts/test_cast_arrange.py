"""Drive the real frame's key hook and Cast persistence without touching the clipboard."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.podcasts import library_view, places
from quill.core.podcasts.models import PodcastFolder, PodcastShow
from quill.core.podcasts.sorting import sort_shows
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui.podcasts import arrange
from quill.ui.podcasts.places_host import CastPlacesHostMixin

wx = pytest.importorskip("wx")


class _Host(CastPlacesHostMixin):
    """Only native controls are replaced. The order and actual saved file are real."""

    def __init__(self, path):
        self.path = path
        self.frame = object()
        self.said = []
        self._announce = self.said.append
        self.saved = []
        self.area = "places"
        self.focused = None
        self._current_place = "inbox"
        self._podcast_library = library = PodcastLibrary()
        self._places = SimpleNamespace(
            selected="inbox", select=self._select_place, focus=lambda: self.focus("places")
        )
        self._shows_tree = SimpleNamespace(
            GetSelection=lambda: self.selection,
            GetItemParent=lambda item: SimpleNamespace(IsOk=lambda: True),
            GetItemData=lambda _item: self.parent,
            SetFocus=lambda: self.focus("tree"),
        )
        self._library_find_active = self._content_is_list = lambda: False
        self._refresh_sort_mode_menu = lambda: None
        self._selected_tree_data = lambda: self.selection
        self._cast_area_enabled = lambda area: area != "playlists"
        self._place_label = lambda key: places.label(library, key)
        self._cast_tree_items = {}
        self.selection = ("show", "z")
        self.parent = None
        self._places.set_rows = lambda _rows, keep: self._select_place(keep)
        self._save_podcast_library = self.save
        for key in ("m", "a", "z"):
            library.add_show(PodcastShow(id=key, title=key.upper(), is_local=True))
        self.redraw()

    def redraw(self):
        library = self._podcast_library

        def shape(nodes):
            return tuple(((n.kind, n.id), n.open, shape(n.children)) for n in nodes)

        shows = sort_shows(library.shows, library.settings.show_sort_mode)
        self._cast_tree_shape = shape(library_view.library_nodes(library, shows))

    def _select_place(self, place):
        self._places.selected = place
        return True

    def show_place(self, place, *, focus):
        self._current_place = place

    def focus(self, area):
        self.focused = area

    def save(self, *, keep_key=None, refresh_now=False):
        self.saved.append(keep_key)
        save_library(self.path, self._podcast_library)
        if keep_key:
            assert refresh_now
            self.selection = keep_key[:2]
            self.redraw()

    def key(self, key, *, ctrl=False, alt=False, shift=False):
        from quill.ui.podcasts.main_panel import CastMainPanelMixin

        event = wx.KeyEvent(wx.EVT_CHAR_HOOK.typeId)
        event.SetKeyCode(ord(key) if isinstance(key, str) else key)
        event.SetControlDown(ctrl)
        event.SetAltDown(alt)
        event.SetShiftDown(shift)
        CastMainPanelMixin._on_main_char_hook(self, event)
        return not event.GetSkipped()


@pytest.fixture
def host(tmp_path, monkeypatch):
    monkeypatch.setattr(arrange, "focused_area", lambda frame: frame.area)
    return _Host(tmp_path)


def test_places_use_visible_positions_without_moving_disabled_or_hidden_slots(host):
    layout = places.hide(host._places_layout(), "new_episodes")
    host._podcast_library.settings.places_layout = places.encode(layout)
    count = len(host._visible_places())
    assert host.key(wx.WXK_DOWN, alt=True, shift=True)
    assert host.said == [f"Inbox, 2 of {count}."]
    assert host.key(wx.WXK_UP, alt=True)
    assert host.key(wx.WXK_END, alt=True)
    assert host._visible_places()[-1].id == "inbox"
    assert host._places.selected == "inbox"
    assert host.focused == "places"
    after = places.decode(load_library(host.path).settings.places_layout)
    for key in ("playlists", "new_episodes"):
        assert after.order.index(key) == layout.order.index(key)
    assert host.key(wx.WXK_HOME, alt=True)
    assert host._places_layout() == layout
    assert len(host.saved) == len(host.said) == 4


def test_pick_up_arrow_drop_uses_no_clipboard_and_selects_the_moved_place(host):
    assert host.key("X", ctrl=True)
    assert host.said == ["Picked up Inbox. Move to where it goes, then paste."]
    assert not host.saved
    assert not host.key(wx.WXK_DOWN)
    host._current_place = host._places.selected = "favorites"
    assert host.key("V", ctrl=True)
    ids = [entry.id for entry in host._visible_places()]
    assert ids.index("inbox") == ids.index("favorites") + 1
    assert host._places.selected == host._current_place == "inbox"
    assert host.said[-1] == f"Inbox, now after Favorites, 4 of {len(ids)}."
    assert len(host.said) == 2 and len(host.saved) == 1
    assert not host.key("V", ctrl=True, shift=True)  # Move to Folder still owns it.


def test_cancel_text_fields_and_other_shortcuts_never_consume_the_row(host):
    assert host.key("X", ctrl=True)
    host.area = ""
    for key in ("X", "V"):
        assert not host.key(key, ctrl=True)
    host.area = "places"
    assert not host.key(wx.WXK_UP, ctrl=True, alt=True)
    assert host.key(wx.WXK_ESCAPE)
    assert not host.key(wx.WXK_ESCAPE)
    assert not host.key("V", ctrl=True)
    assert not host.saved and host._places.selected == "inbox"
    assert host.said[-1] == "Pick up cancelled. Nothing moved."


def test_position_cancel_and_current_are_silent_or_one_outcome_without_sort_change(
    host, monkeypatch
):
    host.area = "tree"
    initial = host._cast_tree_shape
    answers = iter([None, 3, 1])

    def choose(parent, name, current, total):
        assert (parent, name, current, total) == (host.frame, "Z", 3, 3)
        return next(answers)

    monkeypatch.setattr(arrange, "choose_position", choose)
    assert host.key(wx.WXK_HOME, alt=True, shift=True)
    assert not host.said and not host.saved
    assert host.focused == "tree" and host.selection == ("show", "z")
    assert host.key(wx.WXK_HOME, alt=True, shift=True)
    assert host.said == ["Z is already 3 of 3."]
    assert not host.saved
    assert host._podcast_library.settings.show_sort_mode == "title_az"
    assert host._cast_tree_shape == initial
    assert host.key(wx.WXK_HOME, alt=True, shift=True)
    assert host.said[-1] == "Z, 1 of 3."
    assert host.saved == [("show", "z")]
    assert [item.id for item in load_library(host.path).shows] == ["z", "a", "m"]
    assert host._cast_tree_shape[1][0] == ("show", "a")


def test_drop_before_in_another_folder_keeps_the_row_and_names_one_outcome(host):
    host.area = "tree"
    library = host._podcast_library
    library.folders = [PodcastFolder(id="news", name="News")]
    library.find_show("a").folder_id = "news"
    host.redraw()
    assert host.key("X", ctrl=True)
    host.selection = ("show", "a")
    host.parent = ("folder", "news")
    assert host.key("V", ctrl=True, shift=True)
    assert load_library(host.path).find_show("z").folder_id == "news"
    assert host.saved == [("show", "z")]
    assert host.selection == ("show", "z") and host.focused == "tree"
    assert len(host.said) == 2 and host.said[-1] == "Z, now before A, 1 of 2."


def test_changes_during_dialog_and_stale_pickup_fail_without_a_save(host, monkeypatch):
    host.area = "tree"

    def choose(*_args):
        host.selection = ("show", "m")
        return 2

    monkeypatch.setattr(arrange, "choose_position", choose)
    arrange.run(host, "position")
    assert "changed" in host.said[-1]
    assert host.key("X", ctrl=True)
    host._podcast_library.remove_show("m")
    host.selection = ("show", "z")
    host.redraw()
    assert host.key("V", ctrl=True)
    assert not host.saved and "Nothing moved" in host.said[-1]
