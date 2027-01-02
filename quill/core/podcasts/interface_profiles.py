"""Cast interface profiles change presentation, never operational feature settings."""

from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from quill.core.podcasts import (
    arrange_layouts,
    cast_features,
    launch_place,
    menu_mode,
    places,
    profile_shortcuts,
)
from quill.core.podcasts.menu_layout import ADVANCED_ROWS, STANDARD_ROWS

KEY = "cast_interface_profiles"
#: Which contents the built-in levels were saved with (:func:`upgrade_saved`).
LEVELS = 2
LEGACY = "current"
BUILTINS = ("simple", "standard", "advanced")
LABELS = {
    "simple": "Simple",
    "standard": "Standard",
    "advanced": "Advanced",
    LEGACY: "Keep current experience",
}
DESCRIPTIONS = {
    "simple": (
        "Just listen. New episodes come to the Inbox, and you add the ones you want to the "
        "Play Queue. Find podcasts, navigate chapters and download."
    ),
    "standard": (
        "Organize. Adds folders, Favorites, Playlists, Inbox folders, arranging, sharing "
        "and backups."
    ),
    "advanced": "Every command on a menu, including AI, layouts, feed tools and Quillins.",
    LEGACY: "Keep your existing menus, arrangement, pinned commands and starting view.",
}
# These are menu presentation choices only. Operational feature switches never
# read this list, and the command availability probe stays independent.
_SIMPLE_AREAS = frozenset({
    "queue",
    "downloads",
    "now_playing",
    "transcripts",
    "notes",
    "speed",
    "skipping",
    "find",
    "directory",
    "recently_played",
    "sleep_timer",
    "palette",
    "status_bar",
    "tutorials",
    "transitions",
    "tray",
    "inbox",
})
_STANDARD_EXTRA = frozenset({
    "playlists",
    "folders",
    "notifications",
    "personal_audio",
    "feed_check",
    "caught_up",
    "lineups",
    "keep_episode",
    "share",
    "statistics",
    "sync",
    "sound",
    "backups",
    "filters",
    "retention",
    "feed_timer",
})
BUTTON_AREAS = frozenset({"favorite_button", "unfollow_button", "chapter_buttons"})
# Only offer controls with actual presentation wiring. Other Customize Features
# switches affect work, privacy or persistent behavior and remain independent.
VISIBLE_AREAS = frozenset({
    "queue",
    "downloads",
    "personal_audio",
    "acb_media",
    "feed_check",
    "lineups",
    "inbox",
    "statistics",
    "watched_folders",
    "speed",
    "sleep_timer",
    "sound",
    "skipping",
    "notes",
    "now_playing",
    "keep_episode",
    "ai_features",
    "quillins",
    "spotify",
    "backups",
    "export_data",
    "credentials",
    "customizing",
    "retention",
    "sync",
    "global_hotkeys",
    "folders",
    "share",
    "scribe",
    "filters",
    "playlists",
    "notifications",
    "caught_up",
    "feed_timer",
})
EXTRA_AREAS = frozenset({
    "collections",
    "advanced_tools",
    "transcripts_detail",
    STANDARD_ROWS,
    ADVANCED_ROWS,
})
ALL_VISIBLE = VISIBLE_AREAS | BUTTON_AREAS | EXTRA_AREAS
ADVANCED_AREA = {
    "backup": "backups",
    "restore": "backups",
    "import_opml": "backups",
    "export_opml": "backups",
    "export_data": "export_data",
    "delete_all_data": "export_data",
    "directory_credentials": "credentials",
    "choose_columns": "customizing",
    "quick_actions": "customizing",
    "free_space": "retention",
    "housekeeping": "retention",
    "quillins": "quillins",
    "media_tools": "advanced_tools",
    "get_ffmpeg": "advanced_tools",
    "unlock_code": "advanced_tools",
    "prd": "advanced_tools",
}
SIMPLE_PLACES = (
    "podcasts",
    "inbox",
    "new_episodes",
    "continue_listening",
    "queue",
    "downloads",
)
#: What the built-in levels hid before 2.1.0, so an untouched one saved then takes
#: the new level and one somebody changed keeps exactly what it shows.
_OLD_SIMPLE = _SIMPLE_AREAS - {"inbox"}
_OLD_STANDARD = _OLD_SIMPLE | {
    "inbox",
    "playlists",
    "folders",
    "notifications",
    "personal_audio",
    "feed_check",
    "customizing",
    "caught_up",
    "lineups",
    "keep_episode",
}
_OLD_SIMPLE_PLACES = tuple(place for place in SIMPLE_PLACES if place != "inbox")


def _old_hidden(key: str) -> set[str]:
    visible = _OLD_STANDARD if key == "standard" else _OLD_SIMPLE
    hidden = set(cast_features.area_ids()) - visible
    hidden.update({"advanced_tools", "transcripts_detail"})
    if key == "simple":
        hidden.update({"favorite_button", "unfollow_button", "collections"})
    return hidden


def _upgraded(key: str, entry: dict[str, Any]) -> dict[str, Any]:
    """An untouched Simple or Standard saved by an earlier version, at its new level."""
    if key not in ("simple", "standard") or set(entry["hidden_areas"]) != _old_hidden(key):
        return entry
    fresh = preset(key)
    entry = dict(entry, hidden_areas=fresh["hidden_areas"], description=fresh["description"])
    if key == "simple":
        layout = dict(entry["layout"])
        old = places.decode(layout.get("places", ""))
        # The Inbox joins Simple's places unless the listener arranged them since.
        if set(places.DEFAULT_ORDER) - set(old.hidden) == set(_OLD_SIMPLE_PLACES):
            layout["places"] = fresh["layout"]["places"]
        if layout.get("launch") in ("", "podcasts"):
            layout["launch"] = fresh["layout"]["launch"]
        entry["layout"] = arrange_layouts.sanitize(layout)
    return entry


def preset(key: str) -> dict[str, Any]:
    if key not in BUILTINS:
        raise ValueError("Choose a built-in interface level.")
    visible = _SIMPLE_AREAS | (_STANDARD_EXTRA if key == "standard" else frozenset())
    hidden = set() if key == "advanced" else set(cast_features.area_ids()) - visible
    if key != "advanced":
        hidden.update({"advanced_tools", ADVANCED_ROWS})
    if key == "simple":
        hidden.update({"favorite_button", "collections", "transcripts_detail", STANDARD_ROWS})
    # Collections is a source within Podcasts, not a feature to activate.
    layout = arrange_layouts.sanitize({
        "version": arrange_layouts.VERSION,
        "menus": menu_mode.ADVANCED if key == "advanced" else menu_mode.SIMPLE,
        "places": places.encode(
            places.PlacesLayout(
                order=(
                    SIMPLE_PLACES + tuple(p for p in places.DEFAULT_ORDER if p not in SIMPLE_PLACES)
                )
                if key == "simple"
                else places.DEFAULT_ORDER,
                hidden=frozenset(set(places.DEFAULT_ORDER) - set(SIMPLE_PLACES))
                if key == "simple"
                else places.DEFAULT_HIDDEN,
            )
        ),
        "launch": launch_place.INBOX_THEN_QUEUE if key == "simple" else "",
    })
    return {
        "name": LABELS[key],
        "description": DESCRIPTIONS[key],
        "layout": layout,
        "hidden_areas": sorted(hidden),
        "full_context": False,
        "shortcuts": {},
    }


def _clean(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Invalid interface profile.")
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 120:
        raise ValueError("Choose a name of at most 120 characters.")
    hidden = data.get("hidden_areas", [])
    if not isinstance(hidden, list) or any(not isinstance(value, str) for value in hidden):
        raise ValueError("Invalid hidden features.")
    return {
        "name": name,
        "description": str(data.get("description", ""))[:500],
        "layout": arrange_layouts.sanitize(data.get("layout")),
        "hidden_areas": sorted(set(hidden) & (set(cast_features.area_ids()) | ALL_VISIBLE)),
        "full_context": bool(data.get("full_context", False)),
        "shortcuts": profile_shortcuts.sanitize(data.get("shortcuts")),
    }


def read(library: Any, mode: str) -> dict[str, Any]:
    raw = library.extra_settings.get(KEY)
    profiles = {key: preset(key) for key in BUILTINS}
    current = {
        "name": LABELS[LEGACY],
        "description": DESCRIPTIONS[LEGACY],
        "layout": arrange_layouts.snapshot(library, mode),
        "hidden_areas": [],
        "full_context": False,
        "shortcuts": {},
    }
    profiles[LEGACY] = current
    active = LEGACY
    offered = False
    if isinstance(raw, dict) and raw.get("version") == 1:
        entries = raw.get("profiles")
        if isinstance(entries, dict):
            for key, value in entries.items():
                if isinstance(key, str):
                    try:
                        profiles[key] = _upgraded(key, _clean(value))
                    except ValueError:
                        continue
        wanted = raw.get("active")
        if isinstance(wanted, str) and wanted in profiles:
            active = wanted
        offered = bool(raw.get("offered"))
    # Capture the current presentation: regular Arrange and layout edits belong
    # to the active profile, not the one the listener switches to next.
    profiles[active]["layout"] = current["layout"]
    return {
        "version": 1,
        "levels": LEVELS,
        "active": active,
        "offered": offered,
        "profiles": profiles,
    }


def upgrade_saved(library: Any) -> None:
    """Give untouched built-in levels saved before 2.1.0 their new contents, once.

    Run as a library is loaded, before the first menu is built. The active profile's
    places and opening place live in the library's own settings, so they move too.
    """
    raw = getattr(library, "extra_settings", {}).get(KEY)
    if not isinstance(raw, dict) or raw.get("version") != 1 or raw.get("levels") == LEVELS:
        return
    raw["levels"] = LEVELS
    entries = raw.get("profiles")
    if not isinstance(entries, dict):
        return
    for key in ("simple", "standard"):
        try:
            entry = _clean(entries.get(key))
        except ValueError:
            continue
        live = key == "simple" and raw.get("active") == key
        if live:
            entry["layout"]["places"] = library.settings.places_layout
            entry["layout"]["launch"] = library.settings.default_launch_view
        fresh = _upgraded(key, entry)
        if fresh is entry:
            continue
        entries[key] = fresh
        if live:
            library.settings.places_layout = fresh["layout"]["places"]
            if not launch_place.was_chosen(library, in_simple=True):
                library.settings.default_launch_view = fresh["layout"]["launch"]


def selected(library: Any) -> dict[str, Any]:
    """Cheap read for menu construction; no mutation, layout parsing or switching."""
    raw = getattr(library, "extra_settings", {}).get(KEY)
    if not isinstance(raw, dict) or raw.get("version") != 1:
        return {}
    values = raw.get("profiles")
    active = raw.get("active")
    if not isinstance(values, dict) or not isinstance(active, str):
        return {}
    value = values.get(active)
    return value if isinstance(value, dict) else {}


def area_visible(library: Any, area: str) -> bool:
    hidden = selected(library).get("hidden_areas", [])
    return not isinstance(hidden, list) or area not in hidden


def advanced_visible(library: Any, row: str, mode: str) -> bool:
    raw = getattr(library, "extra_settings", {}).get(KEY, {})
    area = ADVANCED_AREA.get(row)
    if isinstance(raw, dict) and raw.get("active") != LEGACY and selected(library) and area:
        return area_visible(library, area)
    return menu_mode.shows(mode, row)


def save(library: Any, state: dict[str, Any]) -> None:
    library.extra_settings[KEY] = deepcopy(state)


def switch(library: Any, state: dict[str, Any], key: str) -> str:
    """Apply the chosen layout and save all profiles together."""
    entry = _clean(state["profiles"][key])
    if key in BUILTINS and launch_place.was_chosen(library, in_simple=state["active"] == "simple"):
        # An opening place the listener picked outranks a built-in level's own.
        entry["layout"]["launch"] = library.settings.default_launch_view
    mode = arrange_layouts.apply(library, entry["layout"])
    state["active"] = key
    state["offered"] = True
    state["profiles"][key] = entry
    save(library, state)
    return mode


def duplicate(state: dict[str, Any], source: str, name: str) -> str:
    name = name.strip()
    if any(row["name"].casefold() == name.casefold() for row in state["profiles"].values()):
        raise ValueError("An interface profile already has that name.")
    value = deepcopy(state["profiles"][source])
    value.update(name=name, description=f"Your own interface, copied from {value['name']}.")
    key = uuid4().hex
    state["profiles"][key] = _clean(value)
    return key


def rename(state: dict[str, Any], key: str, name: str) -> None:
    if key in (*BUILTINS, LEGACY):
        raise ValueError("Duplicate a built-in level to give it a different name.")
    name = name.strip()
    if any(
        other != key and value["name"].casefold() == name.casefold()
        for other, value in state["profiles"].items()
    ):
        raise ValueError("An interface profile already has that name.")
    entry = dict(state["profiles"][key], name=name)
    state["profiles"][key] = _clean(entry)


def reset(state: dict[str, Any], key: str) -> None:
    if key not in BUILTINS:
        raise ValueError("Only built-in levels have a factory default. Copy another level instead.")
    state["profiles"][key] = preset(key)
