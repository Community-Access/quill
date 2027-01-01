from __future__ import annotations

from copy import deepcopy

import pytest

from quill.core.podcasts import interface_profiles as profiles
from quill.core.podcasts import places
from quill.core.podcasts.subscriptions import PodcastLibrary


def test_default_profiles_and_switching_keep_operational_state() -> None:
    library = PodcastLibrary()
    library.settings.view_names = {"favorites": "My special list"}
    unrelated = {"private": "unchanged"}
    library.extra_settings["other"] = unrelated
    original_queue = library.queue
    original_shows = library.shows
    state = profiles.read(library, "advanced")
    assert state["active"] == profiles.LEGACY
    assert not state["offered"]
    assert profiles.switch(library, state, "simple") == "simple"
    assert [row.id for row in places.visible(places.layout_for(library))] == list(
        profiles.SIMPLE_PLACES
    )
    assert not profiles.area_visible(library, "ai_features")
    assert profiles.area_visible(library, "chapter_buttons")
    assert "navigate chapters" in profiles.preset("simple")["description"]
    assert library.extra_settings["other"] is unrelated
    assert library.queue is original_queue and library.shows is original_shows
    library.settings.view_names = {"podcasts": "My podcasts"}
    state = profiles.read(library, "simple")
    profiles.switch(library, state, "advanced")
    assert profiles.area_visible(library, "ai_features")
    assert library.settings.view_names == {}
    profiles.switch(library, profiles.read(library, "advanced"), profiles.LEGACY)
    assert library.settings.view_names == {"favorites": "My special list"}
    profiles.switch(library, profiles.read(library, "advanced"), "simple")
    assert library.settings.view_names == {"podcasts": "My podcasts"}


def test_profile_copy_independence_and_reset() -> None:
    library = PodcastLibrary()
    state = profiles.read(library, "simple")
    original = deepcopy(state["profiles"]["simple"])
    key = profiles.duplicate(state, "simple", "Night listener")
    state["profiles"][key]["hidden_areas"].extend(["notes", "chapter_buttons"])
    state["profiles"][key]["layout"]["names"]["podcasts"] = "At night"
    assert state["profiles"]["simple"] == original
    profiles.switch(library, state, key)
    assert not profiles.area_visible(library, "notes")
    assert not profiles.area_visible(library, "chapter_buttons")
    assert "chapter_buttons" not in profiles.preset("simple")["hidden_areas"]
    assert library.settings.view_names == {"podcasts": "At night"}
    state = profiles.read(library, "simple")
    assert state["offered"]
    assert state["active"] == key
    assert state["profiles"][key]["name"] == "Night listener"
    profiles.reset(state, "simple")
    assert state["profiles"]["simple"] == original
    with pytest.raises(ValueError, match="already has"):
        profiles.duplicate(state, key, "night listener")
    with pytest.raises(ValueError):
        profiles.reset(state, key)


def test_existing_and_custom_layouts_preserve_policy() -> None:
    library = PodcastLibrary()
    settings = deepcopy(library.settings)
    state = profiles.read(library, "simple")
    profiles.switch(library, state, "standard")
    for key in (
        "places_layout",
        "view_names",
        "default_launch_view",
    ):
        setattr(settings, key, getattr(library.settings, key))
    assert settings == library.settings


def test_profile_visibility_allows_advanced_rows_in_simple() -> None:
    library = PodcastLibrary()
    state = profiles.read(library, "simple")
    profiles.switch(library, state, "simple")
    assert not profiles.advanced_visible(library, "backup", "simple")
    state = profiles.read(library, "simple")
    state["profiles"]["simple"]["hidden_areas"].remove("backups")
    profiles.switch(library, state, "simple")
    assert profiles.advanced_visible(library, "backup", "simple")
    assert not profiles.advanced_visible(library, "export_data", "simple")


def test_named_layout_retains_profile_visibility_without_activating() -> None:
    from quill.core.podcasts import arrange_layouts

    library = PodcastLibrary()
    layout = arrange_layouts.snapshot(library, "simple")
    layout["interface_visibility"] = {
        "hidden_areas": ["collections"],
        "full_context": True,
        "shortcuts": {},
    }
    arrange_layouts.save(library, "Quiet", layout)
    assert (
        arrange_layouts.named(library)["Quiet"]["interface_visibility"]
        == layout["interface_visibility"]
    )
    assert profiles.area_visible(library, "collections")


def test_profile_shortcuts_do_not_move_shared_or_reserved_bindings() -> None:
    from quill.core.podcasts import profile_shortcuts

    base = {
        "podcasts.browse": "Ctrl+Alt+B",
        "podcasts.where_am_i": "Ctrl+Shift+W",
        "app.go_to": "Ctrl+G",
        "podcasts.make_transcript": "Alt+Shift+T",
    }
    assert profile_shortcuts.apply(base, {"podcasts.browse": "Ctrl+G"}) == base
    assert profile_shortcuts.apply(base, {"podcasts.browse": "Alt+Shift+T"}) == base
    assert profile_shortcuts.apply(base, {"podcasts.browse": "Ctrl+Shift+F6"}) == base
    assert profile_shortcuts.apply(base, {"podcasts.browse": "Ctrl+Alt+Shift+G"}) == base
    assert profile_shortcuts.apply(base, {"app.go_to": "Ctrl+Shift+F12"}) == base
    other = profile_shortcuts.apply(base, {"podcasts.browse": "Ctrl+Shift+F12"})
    assert other["podcasts.browse"] == "Ctrl+Shift+F12"
    assert other["app.go_to"] == base["app.go_to"]
    assert profile_shortcuts.capture(base, other) == {"podcasts.browse": "Ctrl+Shift+F12"}
