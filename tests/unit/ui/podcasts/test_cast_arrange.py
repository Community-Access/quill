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


def test_pins_and_undo_are_local_to_the_focused_list(host):
    from quill.core.podcasts import arrangements

    host._places.selected = "downloads"
    assert host.key(wx.WXK_END, alt=True, shift=True)
    assert host._visible_places()[0].id == "downloads"
    assert host.said == ["Downloads, 1 of 1 pinned."]
    host.area = "tree"
    assert host.key(wx.WXK_END, alt=True, shift=True)
    assert host._cast_tree_shape[0][0] == ("show", "z")
    assert host._podcast_library.settings.show_sort_mode == "title_az"
    assert host.focused == "tree"
    host.selection = ("show", "m")
    assert host.key(wx.WXK_END, alt=True, shift=True)
    assert host.key(wx.WXK_HOME, alt=True)
    assert host._cast_tree_shape[0][0] == ("show", "m")
    assert host.said[-1] == "M, 1 of 2 pinned."
    assert host.key("Z", ctrl=True)
    assert host._cast_tree_shape[0][0] == ("show", "z")
    host.area = "places"
    assert host.key("Z", ctrl=True)
    reopened = load_library(host.path)
    assert not arrangements.state(reopened, "places").pinned
    assert arrangements.state(reopened, "tree:root").pinned == ("show:z", "show:m")
    assert host._places.selected == "downloads" and host.focused == "places"
    assert len(host.saved) == len(host.said) == 6
    assert not host.key("Z", ctrl=True)


def test_pins_and_undo_use_the_selected_parent_even_in_the_same_tree(host):
    host.area = "tree"
    library = host._podcast_library
    library.folders = [PodcastFolder(id="news", name="News")]
    library.find_show("a").folder_id = "news"
    host.redraw()
    assert host.key(wx.WXK_END, alt=True, shift=True)
    host.selection = ("show", "a")
    host.parent = ("folder", "news")
    assert not host.key("Z", ctrl=True)
    assert host.key(wx.WXK_END, alt=True, shift=True)
    host.selection = ("show", "z")
    host.parent = None
    assert host.key("Z", ctrl=True)
    from quill.core.podcasts import arrangements

    assert arrangements.state(library, "tree:folder:news").pinned == ("show:a",)
    assert not arrangements.state(library, "tree:root").pinned


def test_drop_never_silently_changes_pin_group(host):
    host._places.selected = "downloads"
    arrange.run(host, "pin")
    assert host.key("X", ctrl=True)
    host._places.selected = "favorites"
    assert host.key("V", ctrl=True)
    assert "same group" in host.said[-1] and len(host.saved) == 1
    assert host.key(wx.WXK_ESCAPE)
    assert len(host.saved) == 1


def test_ctrl_z_restores_folder_membership_without_replacing_episodes_or_notes(host):
    library = host._podcast_library
    host.area = "tree"
    library.folders = [PodcastFolder(id="news", name="News")]
    library.find_show("a").folder_id = "news"
    host.redraw()
    originals = list(library.shows)
    assert host.key("X", ctrl=True)
    host.selection = ("show", "a")
    host.parent = ("folder", "news")
    assert host.key("V", ctrl=True)
    assert library.find_show("z").folder_id == "news"
    library.find_show("z").is_favorite = True
    assert host.key("Z", ctrl=True)
    assert library.shows == originals
    assert library.find_show("z").folder_id is None
    assert library.find_show("z").is_favorite
    assert library.settings.show_sort_mode == "title_az"
    assert host.selection == ("show", "z") and host.focused == "tree"
    assert len(host.said) == 3 and "Undid move" in host.said[-1]


def test_undo_place_hide_rename_and_cancel_preserve_focus(host, monkeypatch):
    from quill.ui.podcasts import folder_prompt

    library = host._podcast_library
    keys = [entry.id for entry in host._visible_places()]
    host._places.selected = host._current_place = "downloads"
    answers = iter([None, "For the road"])
    monkeypatch.setattr(folder_prompt, "name_prompt", lambda *_a, **_kw: next(answers))
    host._on_place_rename("downloads")
    assert not host.saved and not host.said
    host._on_place_rename("downloads")
    assert places.label(library, "downloads") == "For the road"
    host._on_place_hide("downloads")
    assert host._places.selected == keys[keys.index("downloads") + 1]
    assert host.key("Z", ctrl=True)
    assert host._places.selected == "downloads" and host.focused == "places"
    assert places.label(library, "downloads") == "For the road"
    assert host.key("Z", ctrl=True)
    assert places.label(load_library(host.path), "downloads") == "Downloads"
    assert len(host.saved) == len(host.said) == 4


def test_a_later_destructive_undo_keeps_priority_and_text_shortcuts_are_untouched(
    host, monkeypatch
):
    from quill.ui.podcasts import arrange_undo

    monkeypatch.setattr(arrange_undo, "_latest", lambda: None)
    arrange.run(host, "pin")
    monkeypatch.setattr(arrange_undo, "_latest", lambda: object())
    assert not host.key("Z", ctrl=True)
    host.area = ""
    assert not host.key(wx.WXK_END, alt=True, shift=True)
    assert len(host.saved) == len(host.said) == 1


@pytest.mark.parametrize(
    "scope", ["episodes:m", "playlists", "personal_audio", "continue_listening"]
)
def test_pin_on_cast_report_survives_refill_and_undo_restores_exact_key(host, scope):
    from quill.core.podcasts import arrangements
    from quill.core.podcasts.models import Playlist, PodcastEpisode
    from quill.ui.podcasts.episode_list import CastEpisodeListMixin

    class Report(_Host, CastEpisodeListMixin):
        def _apply_list_columns(self, kind):
            self._list_kind = kind
            self._list_columns = [SimpleNamespace(id="title"), SimpleNamespace(id="state")]

        def _episode_row_values(self, ep, _show):
            return {"title": ep.title, "state": "ready"}

        def _episode_show_filter(self):
            return "all"

        def refill(self):
            if scope == "playlists":
                self._fill_playlist_rows()
            elif scope == "episodes:m":
                self._fill_episodes(show, prepared_episodes=list(show.episodes))
            else:
                self._fill_episodes_from_pairs([(show, e) for e in show.episodes])

        def save(self, **kwargs):
            assert kwargs["refresh_now"]
            self.saved.append(self._arrange_keep)
            save_library(self.path, self._library)
            self.refill()
            self.index = self._list_rows.index(self._arrange_keep)

    report = Report(host.path)
    report.area = "list"
    report._list_kind = ""
    report._current_place = scope
    report._library_find_active = lambda: False
    report._podcast_library_is_large = lambda: False
    report._episodes = SimpleNamespace(
        GetFirstSelected=lambda: report.index,
        GetSelectedItemCount=lambda: 1,
        SetItemCount=lambda _: None,
        Refresh=lambda: None,
        set_rows=lambda _: None,
        SetFocus=lambda: report.focus("report"),
    )
    show = report._library.find_show("m")
    for i in range(3):
        show.episodes.append(PodcastEpisode(guid=str(i), title=f"Part {i}", audio_url=f"u{i}"))
        report._library.add_playlist(Playlist(id=str(i), name=f"Mix {i}"))
    report.refill()
    report.index = 2
    original = list(report._list_rows)
    key = original[-1]
    assert report.key(wx.WXK_END, alt=True, shift=True)
    assert report._list_rows[0] == key
    assert report._list_selected_data() == key and report.focused == "report"
    assert report._list_cell_text(0, 0).count("pinned") == 1
    assert "pinned" not in report._list_cell_text(0, 1)
    assert arrangements.state(load_library(report.path), scope).pinned == (":".join(key),)
    assert report.key("Z", ctrl=True)
    assert report._list_rows == original and report._list_selected_data() == key
    assert "pinned" not in report._list_cell_text(2, 0)
    assert len(report.saved) == len(report.said) == 2
    report._episodes.GetSelectedItemCount = lambda: 2
    assert report.key(wx.WXK_END, alt=True, shift=True)
    assert len(report.saved) == 2 and "just one" in report.said[-1]
