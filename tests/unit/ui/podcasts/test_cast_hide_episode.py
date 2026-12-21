"""Hide Episode and Show Hidden Episodes (podcastfix.md item 6).

A hidden episode leaves the podcast's list (and the Podcast Manager's, which
is the same ``visible_episodes`` door), is saved with the library, survives a
refresh, and comes back with Show Hidden Episodes on the podcast's menu. The
episode list answers Ctrl+Delete; a download the publisher took down (404 or
410) names Hide Episode as the next step.
"""

from __future__ import annotations

import urllib.error
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

from quill.core.podcasts import download_queue, feed_auth, quick_actions
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.show_policy import visible_episodes
from quill.core.podcasts.subscriptions import PodcastLibrary, merge_episodes
from quill.ui.podcasts import hide_episode, manager_menus
from quill.ui.podcasts.episode_search import EpisodeSearchMixin


def _episode(title: str) -> PodcastEpisode:
    return PodcastEpisode(guid=title, title=title, audio_url=f"https://example.test/{title}.mp3")


class _NoDownloads:
    def get(self, _item_id: str) -> None:
        return None


class _Host(EpisodeSearchMixin):
    """As much of the episode list's contract as these paths touch."""

    def __init__(self, library: PodcastLibrary, show: PodcastShow) -> None:
        self._library = library
        self._current_show = show
        self._safe_mode = False
        self._download_queue = _NoDownloads()
        self.said: list[str] = []
        self.changed = 0
        self.filled = 0
        self.selected: tuple[PodcastShow, PodcastEpisode] | None = None

    def _download_item_id(self, episode: PodcastEpisode) -> str:
        return episode.guid

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _on_library_changed(self) -> None:
        self.changed += 1

    def _fill_episodes(self, _show: object) -> None:
        self.filled += 1

    def _selected_episode(self) -> tuple[PodcastShow, PodcastEpisode] | None:
        return self.selected

    def _selected_episode_filter(self) -> str:
        return "all"

    def _episode_search_query(self) -> str:
        return ""


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> _Host:
    # This synthetic host never claims the process-wide Undo slot. A prior
    # real Radio or Cast frame in the worker must not provide one for it.
    from quill.ui import undo_last_ui

    monkeypatch.setattr(undo_last_ui, "_slot", None)
    show = PodcastShow(
        id="s1",
        title="A Show",
        feed_url="https://example.test/feed.xml",
        episodes=[_episode("Kept"), _episode("Taken Down")],
    )
    return _Host(PodcastLibrary(shows=[show]), show)


def _titles(host: _Host) -> list[str]:
    show = host._current_show
    return [e.title for e in visible_episodes(host._library, show, list(show.episodes))]


# -- the flag ---------------------------------------------------------------------


def test_hidden_is_saved_only_when_set_and_an_old_library_loads_unhidden() -> None:
    episode = _episode("One")
    assert "hidden" not in episode.to_dict()  # a library of thousands grows by nothing
    episode.hidden = True
    data = episode.to_dict()
    assert data["hidden"] is True
    restored = PodcastEpisode.from_dict(data)
    assert restored is not None and restored.hidden
    del data["hidden"]
    old = PodcastEpisode.from_dict(data)
    assert old is not None and not old.hidden


def test_a_refresh_keeps_an_episode_hidden(host: _Host) -> None:
    show = host._current_show
    show.episodes[1].hidden = True
    merge_episodes(show, [_episode("Kept"), _episode("Taken Down"), _episode("New")])
    assert show.find_episode("Taken Down").hidden  # type: ignore[union-attr]
    assert _titles(host) == ["Kept", "New"]


# -- the commands -----------------------------------------------------------------


def test_hide_takes_it_out_of_the_list_and_says_how_to_bring_it_back(host: _Host) -> None:
    show = host._current_show
    hide_episode.hide(host, show, show.episodes[1])
    assert _titles(host) == ["Kept"]
    assert host.changed == 1 and host.filled == 1
    assert host.said == [
        "Taken Down is hidden. Show Hidden Episodes, on A Show's menu, brings it back."
    ]
    hide_episode.hide(host, show, show.episodes[1])  # already hidden: nothing more
    assert host.changed == 1 and len(host.said) == 1


def test_the_lists_key_hides_the_selected_row(host: _Host) -> None:
    show = host._current_show
    host.selected = (show, show.episodes[0])
    hide_episode.hide_selected(host)
    assert _titles(host) == ["Taken Down"]
    host.selected = None
    hide_episode.hide_selected(host)  # no row: nothing happens
    assert host.changed == 1


def test_show_hidden_brings_every_one_back(host: _Host, monkeypatch: pytest.MonkeyPatch) -> None:
    show = host._current_show
    for episode in show.episodes:
        episode.hidden = True
    assert _titles(host) == []
    offered: list[list[str]] = []

    def choose(_host: Any, _show: PodcastShow, hidden: list[PodcastEpisode]) -> Any:
        offered.append([episode.title for episode in hidden])
        return list(hidden)  # the chooser's first row: all of them

    monkeypatch.setattr(hide_episode, "_choose_hidden", choose)
    assert hide_episode.show_hidden(host, show) == 2
    assert offered == [["Kept", "Taken Down"]]
    assert _titles(host) == ["Kept", "Taken Down"]
    assert host.said == ["2 hidden episodes are back in A Show's list."]


def test_show_hidden_with_nothing_hidden_says_so_and_saves_nothing(host: _Host) -> None:
    assert hide_episode.show_hidden(host, host._current_show) == 0
    assert host.said == ["No episode of A Show is hidden."]
    assert host.changed == 0


def test_undo_arrange_reuses_hide_undo_once_in_the_owning_list(host, monkeypatch):
    from quill.core.undo_last import UndoHistory
    from quill.ui import undo_last_ui
    from quill.ui.podcasts import arrange

    monkeypatch.setattr(undo_last_ui, "_slot", UndoHistory())
    host._arrange_scope = "episodes:s1"
    host.undo_last_action = lambda: undo_last_ui.UndoLastMixin.undo_last_action(host)
    episode = host._current_show.episodes[1]
    hide_episode.hide(host, host._current_show, episode)
    assert episode.hidden and len(host.said) == 1
    host._arrange_scope = "personal_audio"
    arrange.run(host, "undo", "list")
    assert episode.hidden and "No arrangement" in host.said[-1]
    host._arrange_scope = "episodes:s1"
    arrange.run(host, "undo", "list")
    assert not episode.hidden and len(host.said) == 3
    assert host._arrange_keep == ("episode", "s1\x00Taken Down")
    assert undo_last_ui.slot().peek() is None


# -- the menus --------------------------------------------------------------------


def test_the_episode_menu_offers_hide_with_the_lists_key(host: _Host) -> None:
    show = host._current_show
    resolved = manager_menus.episode_actions(host, show, show.episodes[1])["hide"]
    assert resolved.label == "Hide &Episode\tCtrl+Delete"
    resolved.run()
    assert show.episodes[1].hidden
    assert "hide" in {action.id for action in quick_actions.EPISODE_ACTIONS}


def test_show_hidden_is_dimmed_with_a_reason_until_something_is_hidden(host: _Host) -> None:
    show = host._current_show
    before = manager_menus.show_actions(host, show)["show_hidden"]
    assert not before.enabled and before.reason == "No episode of this podcast is hidden."
    show.episodes[0].hidden = True
    after = manager_menus.show_actions(host, show)["show_hidden"]
    assert after.enabled and after.label == "Show &Hidden Episodes"
    after.run()
    assert not show.episodes[0].hidden


# -- the natural next step after a take-down ---------------------------------------


@pytest.mark.parametrize("code", [404, 410])
def test_a_taken_down_episode_names_hide_episode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, code: int
) -> None:
    import threading

    def opener(*_a: Any, **_k: Any) -> None:
        raise urllib.error.HTTPError("https://cdn.example/1.mp3", code, "Gone", Message(), None)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", opener)
    with pytest.raises(download_queue.DownloadRefusedError) as caught:
        download_queue._fetch_chunked(
            "https://cdn.example/1.mp3",
            tmp_path / "1.mp3",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda _d, _t: None,
        )
    said = str(caught.value)
    assert f"HTTP {code}" in said
    assert "Hide Episode (Ctrl+Delete)" in said and "Show Hidden Episodes" in said
