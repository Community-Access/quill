"""Exercise Podcast Manager > Search Everywhere without a window or network."""

import threading
from pathlib import Path
from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import transcripts
from quill.core.podcasts.filtering import SearchResult
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import search_everywhere_dialog as dialog
from quill.ui.podcasts.manager_search_everywhere import SearchEverywhereMixin


@pytest.fixture
def host(tmp_path, monkeypatch):
    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path)
    (tmp_path / "bad.txt").write_bytes(b"show\nep\n\xff")
    (tmp_path / "good.txt").write_text("show\nep\nBlue harbour", encoding="utf-8")
    ep = PodcastEpisode(guid="ep", title="Pilot", audio_url="https://example.org/1")
    show = PodcastShow(id="show", title="Show", episodes=[ep])
    owner = SearchEverywhereMixin()
    owner.dialog = Mock()
    owner._library = PodcastLibrary(shows=[show])
    owner._transport_host = None
    owner._announce = Mock()
    owner.refresh_tree = Mock()
    owner._restore_tree_anchor = Mock()
    owner._current_show = show
    owner._current_episodes = show.episodes
    owner._episodes = Mock()
    return owner


def test_search_skips_only_the_unreadable_cache_entry(host):
    assert transcripts.iter_cached_transcripts() == [("show", "ep", "Blue harbour")]


def test_go_to_uses_the_show_and_episode_returned_by_search(host):
    show = host._library.shows[0]
    host._select_search_result(SearchResult("transcript", show, show.episodes[0]))
    host._restore_tree_anchor.assert_called_once_with(("show", "show"))
    host._episodes.Focus.assert_called_once_with(0)


@pytest.fixture
def window(host, monkeypatch):
    ready = Queue()
    monkeypatch.setattr("quill.stability.task_manager.call_ui_safely", ready.put)
    monkeypatch.setattr(dialog, "apply_modal_ids", Mock())
    monkeypatch.setattr("quill.core.podcasts.episode_notes.load_episode_notes", lambda: [])

    def build(self, _parent, *, on_search, announce_cb, **kwargs):
        self._wx = SimpleNamespace(ID_OK=1, ID_CANCEL=2)
        self.dialog = Mock()
        self.dialog.IsBeingDeleted.return_value = False
        self._on_search = on_search
        self._announce = announce_cb
        self._recent = ()
        self._on_recent_changed = None
        self._query_ctrl = Mock()
        self._query_ctrl.GetValue.return_value = "harbour"
        self._list = Mock()
        self._list.GetSelection.return_value = 0
        self._status = Mock()
        self._results = []
        self._result = None
        self.dialog.owner = self

    monkeypatch.setattr(dialog.SearchEverywhereDialog, "__init__", build)

    def run(exercise):
        def modal(frame, *args, **kwargs):
            return exercise(frame.owner)

        monkeypatch.setattr("quill.ui.dialog_contract.show_modal_dialog", modal)
        host._on_search_everywhere()

    return run, ready


def test_open_is_immediate_and_only_a_worker_reads_the_cache(host, window, monkeypatch):
    run, ready = window
    reader = Path.read_text
    readers = []

    def observed(self, *args, **kwargs):
        if self.suffix == ".txt":
            readers.append(threading.get_ident())
        return reader(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", observed)

    def search(win):
        assert not readers
        win._on_search_click(None)
        ready.get(timeout=5)()
        assert readers and threading.get_ident() not in readers
        assert [r.kind for r in win._results] == ["transcript"]
        win._on_go(None)
        return win._wx.ID_OK

    run(search)
    host._episodes.Focus.assert_called_once_with(0)


def test_stale_cleared_and_closed_searches_do_not_publish(host, window):
    run, ready = window

    late = []

    def search(win):
        win._on_search_click(None)
        old = ready.get(timeout=5)
        win._query_ctrl.GetValue.return_value = "pilot"
        win._on_search_click(None)
        ready.get(timeout=5)()
        old()
        assert [r.kind for r in win._results] == ["episode"]
        win._on_search_click(None)
        cleared = ready.get(timeout=5)
        win._query_ctrl.GetValue.return_value = ""
        win._reset_results()
        cleared()
        assert not win._results
        win._query_ctrl.GetValue.return_value = "harbour"
        win._on_search_click(None)
        late.append(ready.get(timeout=5))
        return win._wx.ID_CANCEL

    run(search)
    calls = host._announce.call_count
    late[0]()
    assert host._announce.call_count == calls


def test_replaced_or_unfollowed_show_cannot_receive_an_old_episode_selection(host):
    show = host._library.shows[0]
    result = SearchResult("transcript", show, show.episodes[0])
    host._current_show = PodcastShow(id="other", title="Other", episodes=show.episodes)
    host._select_search_result(result)
    host._episodes.Select.assert_not_called()
    host._library.shows.clear()
    host._restore_tree_anchor.reset_mock()
    host._select_search_result(result)
    host._restore_tree_anchor.assert_not_called()


def test_worker_cancellation_stops_between_files(host, tmp_path):
    (tmp_path / "next.txt").write_text("show\nother\nAnother harbour", encoding="utf-8")
    rows = transcripts.cached_transcript_rows(cancel=Mock(side_effect=[False, False, True]))
    assert list(rows) == [("show", "ep", "Blue harbour")]


def test_results_resolve_against_the_live_library(host, window):
    run, ready = window

    def search(win):
        win._on_search_click(None)
        complete = ready.get(timeout=5)
        host._library.shows.clear()
        complete()
        assert not win._results
        return win._wx.ID_CANCEL

    run(search)
