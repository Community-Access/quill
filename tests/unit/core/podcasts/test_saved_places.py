"""Personal places reference live library IDs, never copies or network results."""

from copy import deepcopy

import pytest

from quill.core.podcasts import arrangements, places
from quill.core.podcasts import saved_places as shortcuts
from quill.core.podcasts.models import Playlist, PodcastEpisode, PodcastFolder, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library


def _library():
    library = PodcastLibrary()
    library.folders = [PodcastFolder("f", "Albums"), PodcastFolder("g", "Child", "f")]
    for sid in ("a", "b"):
        show = PodcastShow(id=sid, title="Same name", is_local=True)
        show.episodes = [
            PodcastEpisode(
                guid="shared",
                title="Side A",
                audio_url="https://audio.invalid/episode.mp3",
                position_ms=3700,
            )
        ]
        library.add_show(show)
    library.shows[0].folder_id = "g"
    library.show_folder_copies["b"] = ["g"]
    library.add_playlist(Playlist(id="p", name="Talks"))
    return library


def test_same_names_are_distinct_hide_rename_move_show_reopen_and_reset(tmp_path):
    library = _library()
    targets = [
        shortcuts.pin(library, *args)
        for args in (
            ("show", "a"),
            ("show", "b"),
            ("playlist", "p"),
            ("folder", "f"),
            ("search", "bonus", "Special"),
            ("filter", "downloads", "Downloaded"),
        )
    ]
    keys = [s.key for s in targets]
    assert len(set(keys)) == 6
    assert shortcuts.references(library, keys[3]) == ("show:a", "show:b")
    assert places.count(library, keys[3]) == 2
    changed = places.hide(places.move(places.layout_for(library), keys[1], -100), keys[0])
    library.settings.places_layout = places.encode(changed)
    library.settings.view_names[keys[1]] = "Station B"
    save_library(tmp_path, library)
    other = load_library(tmp_path, strict=True)
    assert places.layout_for(other) == changed
    shown = places.visible(changed, library=other, enabled=lambda area: area != "playlists")
    assert shown[0].id == keys[1] and not {keys[0], keys[2]}.intersection(r.id for r in shown)
    assert places.label(other, keys[1]) == "Station B"
    assert shortcuts.pin(other, "show", "a").key == keys[0]
    assert keys[0] not in places.layout_for(other).hidden
    with pytest.raises(ValueError, match="already"):
        shortcuts.pin(other, "show", "b")
    assert places.layout_for(other, reset_order=True).order == places.DEFAULT_ORDER + tuple(keys)


def test_hand_picked_mix_respects_the_owner_hidden_state_and_file(tmp_path):
    library = _library()
    first, second = library.shows
    audio = tmp_path / "recording.wav"
    audio.write_bytes(b"original")
    episode = second.episodes[0]
    episode.downloaded_path = str(audio)
    key = arrangements.episode_key(second.id, episode.guid)
    assert shortcuts.toggle_favorite(library, key)
    assert shortcuts.toggle_favorite(library, "show:a")
    row = shortcuts.new_collection(library, "For the car", key)
    assert row.key not in places.layout_for(library).order
    shortcuts.update_collection(library, row.key, "show:a", add=True)
    assert shortcuts.pin(library, "collection", row.key).key == row.key
    with pytest.raises(ValueError, match="Already"):
        shortcuts.update_collection(library, row.key, key, add=True)
    with pytest.raises(ValueError, match="already"):
        shortcuts.new_collection(library, " for THE CAR ", "show:a")
    assert shortcuts.favorite_count(library) == 3
    assert shortcuts.referenced_episodes(library, shortcuts.references(library, row.key)) == [
        (second, episode)
    ]
    episode.hidden = True
    assert shortcuts.favorite_count(library) == 2
    assert places.count(library, row.key) == 1
    episode.hidden = False
    assert not shortcuts.toggle_favorite(library, key)
    assert places.count(library, row.key) == 2
    shortcuts.update_collection(library, row.key, key, add=False)
    assert shortcuts.references(library, row.key) == ("show:a",)
    assert episode.position_ms == 3700 and audio.read_bytes() == b"original"
    assert first.episodes[0].guid == episode.guid and first.episodes[0].downloaded_path == ""


def test_saved_filter_is_live_but_independent_of_the_current_show_filter():
    library = _library()
    item = shortcuts.pin(library, "filter", "personal_audio", "Ready", mode="not_downloaded")
    assert places.count(library, item.key) == 2
    library.shows[1].episodes[0].downloaded_path = "local.wav"
    assert [show.id for show, _ in shortcuts.filtered_pairs(library, item)] == ["a"]
    library.shows[0].episodes[0].hidden = True
    assert places.count(library, item.key) == 0


def test_missing_and_legacy_sources_do_not_open_a_similarly_named_row():
    library = _library()
    chosen = shortcuts.pin(library, "show", "a")
    library.shows.pop(0)
    library.extra_settings[shortcuts.SHORTCUTS]["personal-future"] = {"unknown": "preserve"}
    assert places.count(library, chosen.key) == 0
    assert shortcuts.targets(library) == [chosen]
    before = deepcopy(library.extra_settings)
    with pytest.raises(ValueError):
        shortcuts.pin(library, "show", "a")
    assert before == library.extra_settings
    assert places.layout_for(PodcastLibrary()) == places.PlacesLayout()
