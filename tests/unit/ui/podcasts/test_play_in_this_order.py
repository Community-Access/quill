"""Play in This Order, and Next Chapter past the last chapter (Earshot parity)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts.chapters import PodcastChapter
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.show_run import ShowRun, listed_order
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import show_actions
from quill.ui.podcasts.chapter_moves import step_chapter
from quill.ui.podcasts.player_checked_playback import PodcastCheckedPlaybackMixin
from quill.ui.podcasts.show_run_host import continue_show_run, play_in_this_order


def _library(sort: str = "date_oldest") -> tuple[PodcastLibrary, PodcastShow]:
    library = PodcastLibrary()
    show = PodcastShow(id="s", title="The Serial", feed_url="https://example.org/f")
    for number in (3, 1, 2):
        show.episodes.append(
            PodcastEpisode(
                guid=f"g{number}",
                title=f"Part {number}",
                audio_url=f"https://example.org/{number}.mp3",
                published=f"2026-01-0{number}T00:00:00Z",
            )
        )
    library.shows.append(show)
    library.settings.episode_sort_mode = sort
    return library, show


class _Host:
    def __init__(self, library: PodcastLibrary, episode_filter: str = "all") -> None:
        self._podcast_library = library
        self._podcast_controller = object()
        self._podcast_history = SimpleNamespace(episode_filter=episode_filter)
        self._podcast_show_run: ShowRun | None = None
        self.said: list[str] = []

    def _announce(self, message: str) -> None:
        self.said.append(message)


@pytest.fixture()
def started(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Any]]:
    log: list[tuple[str, Any]] = []

    def _start(_c: Any, _l: Any, _s: Any, episode: Any, **kw: Any) -> bool:
        log.append((episode.guid, kw.get("resume_ms")))
        return True

    monkeypatch.setattr(show_actions, "start_episode_playback", _start)
    return log


def test_it_plays_the_list_from_top_to_bottom_and_then_stops(started: list[Any]) -> None:
    library, show = _library()
    host = _Host(library)
    play_in_this_order(host, show)
    assert host.said == ["Playing 3 episodes of The Serial in order: Part 1"]
    assert continue_show_run(host, show, "g1")
    assert continue_show_run(host, show, "g2")
    assert [guid for guid, _ms in started] == ["g1", "g2", "g3"]
    assert host.said[-1] == "Up next in order: Part 3"
    assert continue_show_run(host, show, "g3")
    assert host.said[-1] == "That was the last episode in this order of The Serial."
    assert host._podcast_show_run is None
    assert not library.queue


@pytest.mark.parametrize(
    ("sort", "expected"),
    [("date_oldest", ["g1", "g2", "g3"]), ("date_newest", ["g3", "g2", "g1"])],
)
def test_the_podcasts_own_sort_decides(sort: str, expected: list[str]) -> None:
    library, show = _library(sort)
    assert [e.guid for e in listed_order(library, show)] == expected


def test_the_filter_decides_and_finishing_does_not_disturb_the_run(started: list[Any]) -> None:
    library, show = _library()
    show.find_episode("g1").played = True
    host = _Host(library, "unplayed")
    play_in_this_order(host, show)
    show.find_episode("g2").played = True  # it leaves the filtered list; the run goes on
    continue_show_run(host, show, "g2")
    assert [guid for guid, _ms in started] == ["g2", "g3"]


def test_hidden_episodes_are_left_out_and_an_empty_list_says_so(started: list[Any]) -> None:
    library, show = _library()
    for episode in show.episodes:
        episode.hidden = True
    host = _Host(library)
    play_in_this_order(host, show)
    assert host.said == ["The Serial has no episodes yet."]
    assert not started


def test_each_episode_starts_where_it_was_left(started: list[Any]) -> None:
    library, show = _library()
    show.find_episode("g1").position_ms = 90_000
    play_in_this_order(_Host(library), show)
    assert started == [("g1", 90_000)]


def test_playing_something_else_ends_the_run(started: list[Any]) -> None:
    library, show = _library()
    host = _Host(library)
    play_in_this_order(host, show)
    assert not continue_show_run(host, show, "g3")  # not the one the run was on
    assert host._podcast_show_run is None


def test_an_episode_removed_since_is_passed_over(started: list[Any]) -> None:
    library, show = _library()
    host = _Host(library)
    play_in_this_order(host, show)
    show.episodes = [e for e in show.episodes if e.guid != "g2"]
    continue_show_run(host, show, "g1")
    assert started[-1][0] == "g3"


# -- Next Chapter on the last chapter -----------------------------------------


class _Player(PodcastCheckedPlaybackMixin):
    def __init__(self, *, playing: bool, next_title: str = "") -> None:
        self._state = SimpleNamespace(
            show_id="s", episode_guid="g1", title="Part 1", state=None, message=""
        )
        self._playing = playing
        self._next_title = next_title
        self._engine = SimpleNamespace(close=lambda: None)
        self._enhance_relay = SimpleNamespace(stop=lambda: None)
        self._duration = SimpleNamespace(clear=lambda: None)
        self._on_state_changed = None
        self._outro_fired = False
        self.finished: list[tuple[str, str]] = []
        self._on_episode_finished = self._finished

    def _finished(self, show_id: str, guid: str) -> None:
        self.finished.append((show_id, guid))
        self._state.title = self._next_title

    @property
    def state(self) -> Any:
        return self._state

    def is_playing(self) -> bool:
        return self._playing

    def position_ms(self) -> int:
        return 70_000


def _chapter_host(player: _Player) -> Any:
    said: list[str] = []
    return SimpleNamespace(
        _podcast_current_chapters=[PodcastChapter(0, "One"), PodcastChapter(60_000, "Credits")],
        _podcast_controller=player,
        _announce=said.append,
        said=said,
    )


def test_next_chapter_on_the_last_one_finishes_a_playing_episode() -> None:
    player = _Player(playing=True)
    host = _chapter_host(player)
    step_chapter(host, 1)
    assert player.finished == [("s", "g1")]
    assert host.said == ["Finished Part 1."]


def test_when_another_episode_follows_only_that_is_said() -> None:
    player = _Player(playing=True, next_title="Part 2")
    host = _chapter_host(player)
    step_chapter(host, 1)
    assert player.finished == [("s", "g1")]
    assert host.said == []  # start_next already said "Up next"


def test_a_paused_episode_stays_where_it_is() -> None:
    player = _Player(playing=False)
    host = _chapter_host(player)
    step_chapter(host, 1)
    assert player.finished == []
    assert host.said == ["This is the last chapter."]
