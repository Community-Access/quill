"""Cast must drop old actions before preparing a large show (#3814)."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts.episode_list import CastEpisodeListMixin
from quill.ui.podcasts.places_host import CastPlacesHostMixin
from quill.ui.podcasts.view_preparation import CastViewPreparationMixin, PreparedView
from quill.ui.podcasts.winamp_mixin import CastWinampKeysMixin


class Host(
    CastEpisodeListMixin, CastPlacesHostMixin, CastViewPreparationMixin, CastWinampKeysMixin
):
    _winamp_rows = CastEpisodeListMixin._list_winamp_rows

    def _winamp_selected_index(self):
        return self._episodes.GetFirstSelected()


@pytest.fixture
def opened():
    host = Host()
    host._podcast_history = SimpleNamespace()
    host._content = Mock(LIST="list")
    host._content_is_list = lambda: True
    host._current_place = "favorites"
    host._list_kind = "episodes"
    host._list_columns = [SimpleNamespace(id="title", label="Title", width=0)]
    host._selected_episode_sort_mode = lambda: "newest_first"
    host._remembered_episode_row = lambda show: 0
    host._selection_button_chunks = lambda: iter(())
    host._refresh_selection_buttons = Mock()
    host._refresh_notes_pane = Mock()
    host._place_heading = lambda place: "Favorites"
    host._request_cast_view_preparation = Mock()
    host._announce = Mock()
    host._winamp_play_pair = Mock()
    # Even a queued event that still reports row zero must have no old target.
    host._episodes = Mock()
    host._episodes.GetFirstSelected.return_value = 0
    host._episodes.GetNextSelected.return_value = -1
    host._episodes.GetItemCount.side_effect = lambda: len(host._list_rows)
    old = PodcastEpisode(guid="old", title="Old", audio_url="https://example.org/old")
    new = PodcastEpisode(guid="new", title="New", audio_url="https://example.org/new")
    small = PodcastShow(id="s", title="Small", episodes=[old])
    large = PodcastShow(id="l", title="Large", episodes=[new] * 20_001)
    host._podcast_library = PodcastLibrary(shows=[small, large])
    host._activate_content_row(("show", small.id))
    assert host._winamp_rows() == [(small, old)]
    host._list_cell_cache = {0: {"title": "Old"}}
    host._list_items = [small]
    return host, large, new


def test_open_large_show_disarms_previous_selection_until_publication(opened):
    host, large, new = opened
    host._activate_content_row(("show", large.id))
    host._request_cast_view_preparation.assert_called_once_with("favorites")
    host._winamp_open()
    host._winamp_play_pair.assert_not_called()
    assert host._current_show is None
    assert not host._current_episodes and not host._pair_shows
    assert not host._list_rows and not host._list_items
    assert not host._list_cell_cache and host._list_cell_text(0, 0) == ""
    assert host._list_selected_data() is None and not host._selected_rows()
    host._episodes.set_rows.assert_called_with(0)
    host._content.set_heading.assert_called_with("Large (loading...)")

    for _ in host._cast_prepared_view_chunks(
        PreparedView(unheard={large.id: 20_001}),
        ("favorites", large.id, "", ""),
        None,
        pairs=[(large, new)],
    ):
        pass
    host._episodes.set_rows.assert_called_with(1)
    host._content.set_heading.assert_called_with("Large (20001 unplayed)")
    host._winamp_open()
    host._winamp_play_pair.assert_called_once_with(large, new)


def test_open_does_not_count_large_show_on_the_ui_thread(opened, monkeypatch):
    host, large, _ = opened
    count = Mock(return_value=0)
    monkeypatch.setattr("quill.core.podcasts.sorting.unheard_count", count)
    host._activate_content_row(("show", large.id))
    count.assert_not_called()


def test_cross_show_rows_are_already_gone_during_virtual_list_reset(opened):
    host, large, _ = opened
    host._fill_episodes_from_pairs(host._winamp_rows(), prepared=True)
    assert host._pair_shows
    # A synchronous callback from the native reset sees only the cleared state.
    during_reset = []
    host._episodes.set_rows.side_effect = lambda count: during_reset.append((
        count,
        host._list_selected_data(),
        host._selected_rows(),
        host._winamp_rows(),
    ))
    host._activate_content_row(("show", large.id))
    assert during_reset == [(0, None, [], [])]
    assert not host._pair_shows
