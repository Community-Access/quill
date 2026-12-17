"""Partly played: one meaning of "in progress", said everywhere (owner, 2026-12-14).

A half-heard episode used to read "Downloaded" or "Streaming", the same as an
untouched one, and four places decided "in progress" four ways -- two of them
calling a place in the closing credits "in progress" while Continue Listening
called it finished. ``finish_window.is_in_progress`` is now the one answer,
and these tests hold each reader to it.
"""

from __future__ import annotations

from quill.core.podcasts import position_sync
from quill.core.podcasts.episode_availability import progress_words, status_words
from quill.core.podcasts.filtering import filter_episodes
from quill.core.podcasts.finish_window import in_progress_count, is_in_progress, window_for
from quill.core.podcasts.library_view import show_count_words
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.models_playlists import PlaylistRules
from quill.core.podcasts.playlists import count_smart_matches
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.podcasts.virtual_views import iter_virtual_view_pairs

HOUR = 3600


def _episode(guid: str, *, position_s: int = 0, length_s: int = HOUR, played: bool = False):
    return PodcastEpisode(
        guid=guid,
        title=guid.title(),
        audio_url=f"https://example.test/{guid}.mp3",
        duration_seconds=length_s,
        position_ms=position_s * 1000,
        played=played,
    )


def _library() -> tuple[PodcastLibrary, PodcastShow]:
    library = PodcastLibrary()
    show = PodcastShow(
        id="s1",
        title="A Show",
        feed_url="https://example.test/feed.xml",
        episodes=[
            _episode("untouched"),
            _episode("halfway", position_s=HOUR // 2),
            _episode("credits", position_s=HOUR - 20),  # inside the 60-second window
            _episode("finished", played=True),
        ],
    )
    library.add_show(show)
    return library, show


def test_the_one_rule_counts_the_closing_credits_as_finished() -> None:
    library, show = _library()
    window = window_for(library, show)
    assert window == 60  # the shipped finish window
    started = [e.guid for e in show.episodes if is_in_progress(e, window)]
    assert started == ["halfway"]
    # Without a window (nothing known), a saved place is all it takes.
    assert is_in_progress(show.episodes[2], 0)


def test_a_hidden_or_played_episode_is_never_in_progress() -> None:
    episode = _episode("x", position_s=600)
    assert is_in_progress(episode)
    episode.hidden = True
    assert not is_in_progress(episode)
    episode.hidden = False
    episode.played = True
    assert not is_in_progress(episode)


def test_the_filter_continue_listening_and_smart_playlists_agree() -> None:
    library, show = _library()
    window = window_for(library, show)
    assert [
        e.guid for e in filter_episodes(show.episodes, "in_progress", window_seconds=window)
    ] == ["halfway"]
    assert [e.guid for _s, e in iter_virtual_view_pairs(library, "continue_listening")] == [
        "halfway"
    ]
    # The AI's "episode_status": "in_progress" rule lands on the same predicate.
    assert count_smart_matches(library, PlaylistRules(episode_status="in_progress")) == 1


def test_the_status_cell_says_in_progress_and_the_time_left() -> None:
    _library_, show = _library()
    halfway = show.episodes[1]
    words = progress_words(halfway, 60)
    assert words == "in progress, 30 min left"
    assert status_words(downloaded_path="", played=False, progress=words) == (
        "Streaming, in progress, 30 min left"
    )
    assert status_words(downloaded_path="C:/x.mp3", played=False, present=True, progress=words) == (
        "Downloaded, in progress, 30 min left"
    )
    # Untouched, and inside the finish window, say nothing extra.
    assert progress_words(show.episodes[0], 60) == ""
    assert progress_words(show.episodes[2], 60) == ""
    assert status_words(downloaded_path="", played=False) == "Streaming"


def test_time_left_is_never_zero_minutes_or_a_guess() -> None:
    assert progress_words(_episode("a", position_s=HOUR - 30), 0) == (
        "in progress, less than a minute left"
    )
    assert progress_words(_episode("b", position_s=90, length_s=0), 0) == "in progress"


def test_a_podcast_says_how_many_are_in_progress_among_the_unplayed() -> None:
    library, show = _library()
    assert in_progress_count(library, show) == 1
    assert show_count_words(library, show) == "3 unplayed, 1 in progress"
    show.episodes[1].position_ms = 0
    assert show_count_words(library, show) == "3 unplayed"


def test_mark_as_unplayed_forgets_the_place_too() -> None:
    episode = _episode("x", position_s=900, played=True)
    position_sync.mark_played(episode, False)
    assert not episode.played and episode.position_ms == 0
    assert not is_in_progress(episode)


def test_forget_place_keeps_played_and_answers_what_it_forgot() -> None:
    episode = _episode("x", position_s=900)
    assert position_sync.forget_place(episode) == 900_000
    assert episode.position_ms == 0 and not episode.played
    assert episode.position_updated_at  # stamped, so a sync carries it
    assert position_sync.forget_place(episode) == 0
