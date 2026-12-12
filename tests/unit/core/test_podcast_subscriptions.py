"""Tests for the podcast library store: subscriptions, folders, settings,
and episode merge (pure JSON persistence; no network)."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow
from quill.core.podcasts.subscriptions import (
    PodcastLibrary,
    load_library,
    merge_episodes,
    save_library,
)

_SHOW_A = PodcastShow(id="a1", title="Show A", feed_url="https://a.example.com/feed.xml")
_SHOW_B = PodcastShow(id="b1", title="Show B", feed_url="https://b.example.com/feed.xml")


def test_load_library_missing_file_returns_empty(tmp_path: Path) -> None:
    library = load_library(tmp_path)
    assert library.shows == []
    assert library.folders == []


def test_load_library_corrupt_file_returns_empty(tmp_path: Path) -> None:
    (tmp_path / "podcasts_library.json").write_text("not json", encoding="utf-8")
    library = load_library(tmp_path)
    assert library.shows == []


def test_add_show_and_find() -> None:
    library = PodcastLibrary()
    assert library.add_show(_SHOW_A) is True
    assert library.find_show("a1") is _SHOW_A
    assert library.find_show_by_feed_url("https://a.example.com/feed.xml") is _SHOW_A
    assert library.find_show("missing") is None


def test_add_show_refuses_duplicate_feed_url() -> None:
    library = PodcastLibrary()
    library.add_show(_SHOW_A)
    duplicate = PodcastShow(id="a2", title="Show A Again", feed_url=_SHOW_A.feed_url)
    assert library.add_show(duplicate) is False
    assert len(library.shows) == 1


def test_remove_show() -> None:
    library = PodcastLibrary()
    library.add_show(_SHOW_A)
    assert library.remove_show("a1") is True
    assert library.find_show("a1") is None
    assert library.remove_show("a1") is False


def test_add_folder_and_find() -> None:
    library = PodcastLibrary()
    folder = library.add_folder("News")
    assert library.find_folder(folder.id) is folder
    assert folder.parent_folder_id is None


def test_find_or_create_folder_path_creates_nested_chain() -> None:
    library = PodcastLibrary()
    leaf_id = library.find_or_create_folder_path(["Tech", "Deep Dives"])
    assert leaf_id is not None
    leaf = library.find_folder(leaf_id)
    assert leaf is not None and leaf.name == "Deep Dives"
    parent = library.find_folder(leaf.parent_folder_id)  # type: ignore[arg-type]
    assert parent is not None and parent.name == "Tech"
    assert len(library.folders) == 2


def test_find_or_create_folder_path_reuses_existing_folders() -> None:
    library = PodcastLibrary()
    first = library.find_or_create_folder_path(["Tech"])
    second = library.find_or_create_folder_path(["Tech"])
    assert first == second
    assert len(library.folders) == 1


def test_effective_settings_prefers_show_override() -> None:
    library = PodcastLibrary(settings=PodcastSettings(speed=1.0))
    show_with_override = PodcastShow(id="s1", title="S", settings=PodcastSettings(speed=2.0))
    show_without_override = PodcastShow(id="s2", title="S2")
    assert library.effective_settings(show_with_override).speed == 2.0
    assert library.effective_settings(show_without_override).speed == 1.0


def test_apply_show_override_sets_the_field_and_leaves_the_rest_inherited() -> None:
    """The field named is this show's own; nothing else becomes its opinion.

    Asserted through ``effective_settings`` rather than through
    ``show.settings``, because the storage changed and the behaviour is the
    point: an override is now a **sparse** map of the settings this show
    actually has an opinion about (``settings_resolver``), not a copy of the
    whole record.
    """
    library = PodcastLibrary(settings=PodcastSettings(speed=1.0, episode_sort_mode="date_newest"))
    show = PodcastShow(id="s1", title="S")
    library.apply_show_override(show, episode_sort_mode="date_oldest")
    assert library.effective_settings(show).episode_sort_mode == "date_oldest"
    assert library.effective_settings(show).speed == 1.0


def test_apply_show_override_leaves_unnamed_fields_following_the_default() -> None:
    """The half the old whole-record copy got wrong, now checkable.

    Cloning the effective record froze *every* setting at whatever the shared
    default happened to be that day, so changing a default afterwards stopped
    reaching this show. Only the field named is its own opinion now, which is
    the difference between "I have no opinion" and "I want exactly this".
    """
    library = PodcastLibrary(settings=PodcastSettings(speed=1.0))
    show = PodcastShow(id="s1", title="S")
    library.apply_show_override(show, episode_sort_mode="date_oldest")
    library.settings.speed = 1.75
    assert library.effective_settings(show).speed == 1.75
    assert library.effective_settings(show).episode_sort_mode == "date_oldest"


def test_apply_show_override_preserves_an_existing_override_field() -> None:
    """A show that already overrides speed must keep that override when a
    *different* field (sort mode) is changed -- the historical bug this
    replaces silently reset every unlisted field back to class defaults."""
    library = PodcastLibrary(settings=PodcastSettings())
    show = PodcastShow(id="s1", title="S", settings=PodcastSettings(speed=2.0))
    library.apply_show_override(show, episode_sort_mode="date_oldest")
    resolved = library.effective_settings(show)
    assert resolved.speed == 2.0
    assert resolved.episode_sort_mode == "date_oldest"


def test_merge_episodes_adds_new_and_updates_existing_metadata() -> None:
    existing = PodcastEpisode(
        guid="g1", title="Old Title", audio_url="https://x/e1.mp3", played=True, position_ms=5000
    )
    show = PodcastShow(id="s1", title="Show", episodes=[existing])
    fetched = [
        PodcastEpisode(guid="g1", title="New Title", audio_url="https://x/e1-updated.mp3"),
        PodcastEpisode(guid="g2", title="Episode Two", audio_url="https://x/e2.mp3"),
    ]
    new_count = merge_episodes(show, fetched)
    assert new_count == 1
    assert len(show.episodes) == 2
    updated = show.find_episode("g1")
    assert updated is not None
    assert updated.title == "New Title"
    assert updated.audio_url == "https://x/e1-updated.mp3"
    # local state preserved despite the feed refresh
    assert updated.played is True
    assert updated.position_ms == 5000


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    library = PodcastLibrary()
    library.add_show(_SHOW_A)
    folder = library.add_folder("News")
    show_in_folder = PodcastShow(id="c1", title="Show C", folder_id=folder.id, is_local=True)
    library.add_show(show_in_folder)
    save_library(tmp_path, library)

    reloaded = load_library(tmp_path)
    assert len(reloaded.shows) == 2
    assert reloaded.find_show("a1") is not None
    reloaded_c = reloaded.find_show("c1")
    assert reloaded_c is not None
    assert reloaded_c.folder_id == folder.id
    assert len(reloaded.folders) == 1
    assert reloaded.folders[0].name == "News"


def test_move_show_swaps_with_its_folder_sibling_only() -> None:
    """Custom order: moving swaps with the adjacent sibling in the SAME
    folder, leaving other folders' shows exactly where they were."""
    library = PodcastLibrary()
    folder = library.add_folder("News")
    a = PodcastShow(id="a", title="A", is_local=True)
    b = PodcastShow(id="b", title="B", folder_id=folder.id, is_local=True)
    c = PodcastShow(id="c", title="C", is_local=True)
    for show in (a, b, c):
        library.add_show(show)

    assert library.move_show("c", -1)  # up, over its top-level sibling a
    assert [s.id for s in library.shows] == ["c", "b", "a"]
    # b is alone in its folder: no sibling above or below to swap with.
    assert not library.move_show("b", -1)
    assert not library.move_show("b", 1)


def test_move_show_refuses_edges_and_strangers() -> None:
    library = PodcastLibrary()
    a = PodcastShow(id="a", title="A", is_local=True)
    b = PodcastShow(id="b", title="B", is_local=True)
    library.add_show(a)
    library.add_show(b)
    assert not library.move_show("a", -1)  # already at the top
    assert not library.move_show("b", 1)  # already at the bottom
    assert not library.move_show("nope", 1)
    assert not library.move_show("a", 2)  # only one-step moves exist
    assert [s.id for s in library.shows] == ["a", "b"]


# --- Finding #3246: a bad number in a saved library must not lose the library.
#
# ``json.loads`` accepts NaN, Infinity and 1e999, and a hand-edited or synced
# file can hold a string, null, a negative or a fraction where a number
# belongs. Before the fix a speed of Infinity raised OverflowError (and NaN
# ValueError) out of load_library, so Cast failed at startup instead of
# reading the file. Every valid entry must survive, only the bad field falls
# back, and loading never rewrites the file.

_BAD_NUMBERS = [
    "NaN",
    "Infinity",
    "-Infinity",
    "1e999",
    '"inf"',
    '"nan"',
    '"fast"',
    "null",
    "-5",
    "2.5",
    "1" + "0" * 400,
]


def _write_library_text(tmp_path: Path, bad: str) -> str:
    text = (
        '{"settings": {"speed": BAD, "skip_forward_seconds": BAD,'
        ' "eq_bass_db": BAD, "retention_count": BAD},'
        ' "shows": ['
        '{"id": "a1", "title": "Show A", "feed_url": "https://a.example.com/feed.xml",'
        ' "settings": {"speed": BAD},'
        ' "episodes": ['
        '{"guid": "g1", "title": "Bad numbers", "audio_url": "https://a.example.com/1.mp3",'
        ' "speed_override": BAD, "duration_seconds": BAD,'
        ' "position_seconds": BAD},'
        '{"guid": "g2", "title": "Good", "audio_url": "https://a.example.com/2.mp3",'
        ' "duration_seconds": 120, "speed_override": 1.5}]},'
        '{"id": "b1", "title": "Show B", "feed_url": "https://b.example.com/feed.xml"}],'
        ' "queue": [{"show_id": "a1", "episode_guid": "g2"}]}'
    ).replace("BAD", bad)
    (tmp_path / "podcasts_library.json").write_text(text, encoding="utf-8")
    return text


@pytest.mark.parametrize("bad", _BAD_NUMBERS, ids=lambda b: b if len(b) < 20 else "huge-int")
def test_load_library_keeps_every_entry_when_a_number_is_bad(tmp_path: Path, bad: str) -> None:
    text = _write_library_text(tmp_path, bad)

    library = load_library(tmp_path)

    assert [show.id for show in library.shows] == ["a1", "b1"]
    assert not library._revision.unreadable
    show = library.shows[0]
    assert [episode.guid for episode in show.episodes] == ["g1", "g2"]
    good = show.episodes[1]
    assert good.duration_seconds == 120
    assert good.speed_override == 1.5
    assert [item.episode_guid for item in library.queue] == ["g2"]
    for value in (
        library.settings.speed,
        library.settings.eq_bass_db,
        library.effective_settings(show).speed,
        show.episodes[0].speed_override,
    ):
        assert math.isfinite(value)
    # Loading only reads: the original bytes stay on disk untouched.
    assert (tmp_path / "podcasts_library.json").read_text(encoding="utf-8") == text


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "1e999", '"inf"'])
def test_non_finite_speed_falls_back_to_the_default(tmp_path: Path, bad: str) -> None:
    _write_library_text(tmp_path, bad)

    library = load_library(tmp_path)

    assert library.settings.speed == PodcastSettings().speed
    assert library.shows[0].episodes[0].speed_override == 0.0  # inherit
