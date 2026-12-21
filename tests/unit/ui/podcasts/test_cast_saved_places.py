"""Drive the Cast character hook, actual saved library, reports and worker snapshots."""

from types import SimpleNamespace

import pytest

from quill.core.podcasts import arrangements, places, saved_places
from quill.core.podcasts.models import PodcastEpisode
from quill.core.podcasts.subscriptions import load_library, save_library
from quill.ui.podcasts import arrange, favorite_lists, place_shortcuts
from quill.ui.podcasts.episode_list import CastEpisodeListMixin
from tests.unit.ui.podcasts.test_cast_arrange import _Host

wx = pytest.importorskip("wx")


@pytest.fixture
def host(tmp_path, monkeypatch):
    monkeypatch.setattr(arrange, "focused_area", lambda h: h.area)
    frame = _Host(tmp_path)
    frame.area = "tree"
    frame._current_place = "podcasts"
    frame._podcast_library.shows[0].episodes = [
        PodcastEpisode(guid="guid", title="On tape", audio_url="https://audio.invalid/tape.wav")
    ]
    return frame


def test_pin_to_places_move_to_one_hide_repin_and_jump_skip_disabled(host):
    assert host.key("L", alt=True, shift=True)
    target = saved_places.targets(load_library(host.path))[0]
    assert target.ref == "z" and host.said == ["Z added to Places."]
    host.area = "places"
    host._places.selected = target.key
    assert host.key(wx.WXK_HOME, alt=True)
    assert host._visible_places()[0].id == target.key
    assert host.key("1", alt=True)
    assert host.focused == "places" and host._current_place == target.key
    host._on_place_hide(target.key)
    assert host.key("1", alt=True)
    assert host._current_place == "inbox"
    host.area = "tree"
    host.selection = ("show", "z")
    assert host.key("L", alt=True, shift=True)
    assert saved_places.targets(load_library(host.path)) == [target]
    assert host._visible_places()[0].id == target.key
    for digit in range(1, 10):
        assert host.key(str(digit), alt=True)
        assert host._current_place == host._visible_places()[digit - 1].id
    assert not host.key("1", ctrl=True)
    assert not host.key("1", alt=True, ctrl=True)
    assert not host.key("1", alt=True, shift=True)


def test_number_follows_pin_group_and_a_missing_number_speaks_only_once(host):
    library = host._podcast_library
    pinned = arrangements.state(library, "places").toggle_pin("downloads")
    arrangements.save(library, "places", pinned)
    layout = places.layout_for(library)
    for row in list(layout.order):
        if row not in ("downloads", "favorites"):
            layout = places.hide(layout, row)
    library.settings.places_layout = places.encode(layout)
    assert host.key("1", alt=True)
    assert host._current_place == "downloads"
    assert host.key("9", alt=True)
    assert host._current_place == "downloads" and host.said == ["Only 2 places are shown."]


def test_cancel_at_both_prompts_is_silent_and_does_not_save(host, monkeypatch):
    monkeypatch.setattr(place_shortcuts, "_choose", lambda *_a: None)
    assert host.key("M", alt=True, shift=True)
    monkeypatch.setattr(place_shortcuts, "_choose", lambda *_a: 0)
    monkeypatch.setattr(place_shortcuts, "name_prompt", lambda *a, **kw: None)
    assert host.key("M", alt=True, shift=True)
    host._library_find_active = lambda: True
    host._library_find_query = lambda: "News"
    assert host.key("L", alt=True, shift=True)
    assert not host.said and not host.saved and not host._podcast_library.extra_settings
    assert host.selection == ("show", "z")


def test_save_find_uses_existing_worker_and_leaving_invalidates_its_answer(host, monkeypatch):
    host.area = "find"
    host._library_find_active = lambda: bool(host.query)
    host._library_find_query = lambda: host.query
    host.query = "sea shore"
    monkeypatch.setattr(place_shortcuts, "name_prompt", lambda *a, **kw: "Travel")
    assert host.key("L", alt=True, shift=True)
    target = saved_places.targets(load_library(host.path))[0]
    assert target.ref == "sea shore"
    calls = []
    host._find_box = SimpleNamespace(ChangeValue=lambda value: setattr(host, "query", value))
    host._run_library_find = lambda: calls.append(host.query)
    host._cancel_library_find = lambda: calls.append("cancel")
    host.query = ""
    host._current_place = target.key
    assert favorite_lists.open_saved(host, target, focus=True)
    assert host.focused == "tree" and calls == ["sea shore"]
    assert favorite_lists.leaving_search(host, "favorites")
    assert calls == ["sea shore", "cancel"] and host.query == "" and not host._find_return_place


def test_mixed_report_orders_episode_and_collection_and_deletes_only_reference(host, monkeypatch):
    host.selection = ("episode", "m\x00guid")
    assert host.key("G", alt=True, shift=True)
    monkeypatch.setattr(place_shortcuts, "_choose", lambda *_a: 0)
    monkeypatch.setattr(place_shortcuts, "name_prompt", lambda *a, **kw: "Sleep")
    assert host.key("M", alt=True, shift=True)
    host.selection = ("show", "a")
    assert host.key("G", alt=True, shift=True)
    assert len(host.said) == 3

    class Report(_Host, CastEpisodeListMixin):
        def _apply_list_columns(self, kind):
            self._list_kind = kind
            self._list_columns = [SimpleNamespace(id="title")]

        def save(self, **_kw):
            save_library(self.path, self._library)
            favorite_lists.fill(self, self._current_place)
            keep = self.__dict__.pop("_arrange_keep", None)
            if keep:
                self.index = self._list_rows.index(keep)

    report = Report(host.path)
    report._podcast_library = library = load_library(host.path)
    report.area = "list"
    report._current_place = "favorites"
    report._episodes = SimpleNamespace(
        GetFirstSelected=lambda: report.index,
        GetSelectedItemCount=lambda: 1,
        SetFocus=lambda: report.focus("list"),
        set_rows=lambda _n: None,
    )
    report.index = 1
    favorite_lists.fill(report, "favorites")
    assert [k for k, _ in report._list_rows] == ["show", "episode", "collection"]
    assert report._list_cell_text(1, 0) == "On tape, episode, M"
    assert report._list_cell_text(2, 0) == "Sleep, collection"
    assert report._list_winamp_rows() == [(library.shows[0], library.shows[0].episodes[0])]
    assert report.key(wx.WXK_HOME, alt=True)
    assert report.index == 0 and report.focused == "list"
    assert report.key(wx.WXK_END, alt=True, shift=True)
    assert report._list_cell_text(0, 0).endswith(", pinned")
    assert report.key("Z", ctrl=True)
    assert not report._list_cell_text(0, 0).endswith(", pinned")
    reopened = load_library(host.path)
    assert saved_places.references(reopened, "favorites")[0] == "episode:m\x00guid"
    report.index = 2
    assert report.key("L", alt=True, shift=True)
    target = saved_places.targets(load_library(host.path))[0]
    assert target.key in places.layout_for(library).order
    report._current_place = target.key
    favorite_lists.fill(report, target.key)
    report._remove_from_place(report._list_rows[0])
    assert not report._list_rows and library.shows[0].episodes[0].title == "On tape"
    assert saved_places.favorite_episodes(library) == ("episode:m\x00guid",)


def test_detached_large_view_returns_owner_guid_and_offset_for_a_live_row(host, tmp_path):
    from quill.ui.podcasts.view_preparation import prepare_view
    from quill.ui.podcasts.view_snapshot import view_snapshot_chunks

    library = host._podcast_library
    saved_places.toggle_favorite(library, "episode:m\x00guid")
    collection = saved_places.new_collection(library, "Tape", "episode:m\x00guid")
    snapshot = view_snapshot_chunks(library)
    with pytest.raises(StopIteration) as done:
        while True:
            next(snapshot)
    for key in ("favorites", collection.key):
        result = prepare_view(
            done.value.value,
            key,
            episode_filter="all",
            notifications_path=tmp_path / "missing.json",
        )
        assert result.pairs == [("m", "guid")] and result.offsets == [0]
        assert result.references[0] == "episode:m\x00guid"
