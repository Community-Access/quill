"""Simple sends every podcast to the Inbox, without overruling or flooding anybody."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from quill.core.podcasts import feed_read, settings_catalog
from quill.core.podcasts.feed_reader import FeedInfo
from quill.core.podcasts.inbox import (
    REMOVED_MARKER,
    in_inbox,
    inbox_key,
    inbox_pairs,
    set_in_inbox,
)
from quill.core.podcasts.inbox_everything import CHOSEN_KEY, start_at_newest, turn_on_for_simple
from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import LEVEL_GLOBAL
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library

NOW = datetime(2026, 6, 1, tzinfo=UTC)


def _episodes(*days: int) -> list[PodcastEpisode]:
    return [
        PodcastEpisode(
            guid=f"e{day}",
            title=f"Day {day}",
            audio_url=f"https://a.test/{day}.mp3",
            published=f"2026-05-{day:02d}T00:00:00+00:00",
        )
        for day in days
    ]


def _show(*days: int, ident: str = "s") -> PodcastShow:
    return PodcastShow(
        id=ident, title=ident, feed_url=f"https://a.test/{ident}", episodes=_episodes(*days)
    )


def _waiting(library: PodcastLibrary) -> list[str]:
    return [episode.guid for _show, episode in inbox_pairs(library)]


def _everything() -> PodcastLibrary:
    library = PodcastLibrary()
    library.settings = PodcastSettings(inbox_mode="exclude")
    return library


def _definition():
    found = settings_catalog.definition("inbox_mode")
    assert found is not None
    return found


def test_simple_turns_it_on_and_keeps_old_episodes_out() -> None:
    library = PodcastLibrary(shows=[_show(1, 3, 2), _show(ident="empty")])
    assert turn_on_for_simple(library)
    assert library.settings.inbox_mode == "exclude"
    assert _waiting(library) == ["e3"]
    # Nothing is deleted and nothing is marked played.
    assert [e.played for e in library.shows[0].episodes] == [False] * 3
    assert turn_on_for_simple(library) is False  # said once, not on every visit


def test_a_choice_the_listener_made_is_kept() -> None:
    library = PodcastLibrary(shows=[_show(1)])
    assert set_value(library, _definition(), "exclude", level=LEVEL_GLOBAL)
    assert set_value(library, _definition(), "include", level=LEVEL_GLOBAL)
    assert library.extra_settings[CHOSEN_KEY] is True
    assert turn_on_for_simple(library) is False
    assert library.settings.inbox_mode == "include"


def test_marks_from_an_older_cast_are_kept() -> None:
    library = PodcastLibrary(shows=[_show(1), _show(2, ident="other")])
    library.shows[0].route_to_inbox = True
    assert turn_on_for_simple(library) is False
    assert in_inbox(library, library.shows[0])
    assert not in_inbox(library, library.shows[1])


def test_existing_everything_setting_is_left_exactly_as_it_is() -> None:
    library = _everything()
    library.shows.append(_show(1, 2))
    assert turn_on_for_simple(library) is False
    assert sorted(_waiting(library)) == ["e1", "e2"]


def test_following_a_podcast_brings_only_its_newest() -> None:
    library = _everything()
    assert library.add_show(_show(4, 9, 7))
    assert _waiting(library) == ["e9"]


def test_following_by_marking_is_unchanged() -> None:
    library = PodcastLibrary()
    library.add_show(_show(4, 9, 7))
    assert library.inbox_assignments == {}
    library.shows[0].route_to_inbox = True
    assert len(_waiting(library)) == 3


def test_an_imported_podcasts_first_read_brings_one_and_later_ones_all_arrive() -> None:
    library = _everything()
    show = _show()
    library.add_show(show)
    feed_read.record_success(library, show, FeedInfo("s", "", "", _episodes(5, 4)), now=NOW)
    assert _waiting(library) == ["e5"]
    feed_read.record_success(library, show, FeedInfo("s", "", "", _episodes(7, 6, 5, 4)), now=NOW)
    assert sorted(_waiting(library)) == ["e5", "e6", "e7"]


def test_episodes_without_dates_keep_the_feeds_first() -> None:
    library = _everything()
    show = _show(1, 2)
    for episode in show.episodes:
        episode.published = ""
    library.add_show(show)
    assert _waiting(library) == ["e1"]


def test_what_was_filed_or_removed_by_hand_is_left_alone() -> None:
    library = _everything()
    show = _show(1, 2, 3)
    library.shows.append(show)
    library.inbox_assignments[inbox_key("s", "e1")] = "folder"
    library.inbox_assignments[inbox_key("s", "e2")] = REMOVED_MARKER
    assert start_at_newest(library, show) == 0
    assert library.inbox_assignments[inbox_key("s", "e1")] == "folder"


@pytest.mark.parametrize("back_in", [True, False])
def test_leaving_a_podcast_out_and_putting_it_back(back_in: bool) -> None:
    library = _everything()
    show = _show(1, 2)
    library.add_show(show)
    set_in_inbox(library, show, False)
    assert _waiting(library) == []
    set_in_inbox(library, show, back_in)
    assert _waiting(library) == (["e2"] if back_in else [])


def test_it_survives_saving(tmp_path) -> None:
    library = PodcastLibrary(shows=[_show(1, 2)])
    turn_on_for_simple(library)
    set_value(library, _definition(), "include", level=LEVEL_GLOBAL)
    save_library(tmp_path, library)
    again = load_library(tmp_path)
    assert again.extra_settings[CHOSEN_KEY] is True
    assert turn_on_for_simple(again) is False
