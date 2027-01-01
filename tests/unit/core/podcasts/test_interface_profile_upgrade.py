"""Interface profiles saved before 2.1.0 grouped the menus.

Untouched Simple and Standard get their new contents once. Anything a listener
changed or made keeps what it showed.
"""

from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
from typing import Any

from quill.core.podcasts import cast_features, menu_layout, places
from quill.core.podcasts import interface_profiles as profiles
from quill.core.podcasts.subscriptions import PodcastLibrary

#: What 2.0 saved for Simple and Standard, written out here from that version.
_OLD_SIMPLE = {
    *"queue downloads now_playing transcripts notes speed skipping find directory".split(),
    *"recently_played sleep_timer palette status_bar tutorials transitions tray".split(),
}
_OLD_STANDARD = _OLD_SIMPLE | {
    *"inbox playlists folders notifications personal_audio feed_check customizing".split(),
    *"caught_up lineups keep_episode".split(),
}
_OLD_PLACES = ("podcasts", "new_episodes", "continue_listening", "queue", "downloads")


def _hidden(visible: set[str], *more: str) -> list[str]:
    return sorted((set(cast_features.area_ids()) - visible) | {"advanced_tools", *more})


def _entry(name: str, hidden: list[str], layout: str = "") -> dict[str, Any]:
    return {
        "name": name,
        "description": "Old words.",
        "hidden_areas": hidden,
        "compact": True,
        "shortcuts": {},
        "layout": {"version": 1, "places": layout, "launch": "podcasts", "menus": "simple"},
    }


def _places_layout() -> str:
    hidden = tuple(one for one in places.DEFAULT_ORDER if one not in _OLD_PLACES)
    return places.encode(places.PlacesLayout(hidden=hidden))


def _saved(active: str, **changes: dict[str, Any]) -> PodcastLibrary:
    library = PodcastLibrary()
    entries = {
        "simple": _entry(
            "Simple",
            _hidden(
                _OLD_SIMPLE,
                "transcripts_detail",
                "favorite_button",
                "unfollow_button",
                "collections",
            ),
            _places_layout(),
        ),
        "standard": _entry("Standard", _hidden(_OLD_STANDARD, "transcripts_detail")),
        "advanced": _entry("Advanced", []),
        **changes,
    }
    library.extra_settings[profiles.KEY] = {
        "version": 1,
        "active": active,
        "offered": True,
        "profiles": entries,
    }
    library.settings.places_layout = _places_layout() if active == "simple" else ""
    library.settings.default_launch_view = "podcasts"
    return library


def test_untouched_simple_and_standard_take_their_new_contents_once() -> None:
    library = _saved("simple")
    profiles.upgrade_saved(library)
    saved = library.extra_settings[profiles.KEY]["profiles"]
    for key in ("simple", "standard"):
        assert set(saved[key]["hidden_areas"]) == set(profiles.preset(key)["hidden_areas"]), key
    layout = places.decode(library.settings.places_layout)
    assert set(places.DEFAULT_ORDER) - set(layout.hidden) == set(profiles.SIMPLE_PLACES)
    assert "inbox" in profiles.SIMPLE_PLACES
    once = deepcopy(library.extra_settings)
    library.extra_settings[profiles.KEY]["profiles"]["simple"]["hidden_areas"].append("queue")
    changed = deepcopy(library.extra_settings)
    profiles.upgrade_saved(library)
    assert library.extra_settings == changed != once


def test_a_changed_level_and_a_custom_profile_keep_every_row_they_showed() -> None:
    mine = _entry("My Cast", _hidden(_OLD_SIMPLE | {"folders"}, "transcripts_detail"))
    changed = _entry(
        "Simple", _hidden(_OLD_SIMPLE - {"tray"}, "transcripts_detail"), _places_layout()
    )
    library = _saved("custom-1", simple=changed, **{"custom-1": mine})
    before = {
        key: list(entry["hidden_areas"])
        for key, entry in library.extra_settings[profiles.KEY]["profiles"].items()
    }
    layout = library.settings.places_layout
    profiles.upgrade_saved(library)
    after = library.extra_settings[profiles.KEY]["profiles"]
    assert after["simple"]["hidden_areas"] == before["simple"]
    assert after["custom-1"]["hidden_areas"] == before["custom-1"]
    assert library.settings.places_layout == layout
    state = profiles.read(library, "simple")
    assert state["active"] == "custom-1" and state["profiles"]["custom-1"]["name"] == "My Cast"
    chosen = profiles.selected(library)
    assert menu_layout.shows(chosen, "t", "folders")  # Folder rows, as it had before
    assert menu_layout.shows(chosen, "t")
    assert not menu_layout.shows(chosen, "t", "playlists")


def test_data_that_is_not_a_profile_is_left_alone() -> None:
    for raw in (None, "x", {"version": 9}, {"version": 1, "profiles": []}):
        library = SimpleNamespace(extra_settings={profiles.KEY: raw}, settings=None)
        profiles.upgrade_saved(library)
        assert profiles.selected(library) == {}
