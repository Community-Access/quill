"""Named Cast arrangements: export only presentation data, never library contents."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import replace
from typing import Any

from quill.core.arrange import ListState
from quill.core.podcasts import (
    archive_arrange,
    arrangements,
    launch_place,
    menu_mode,
    my_commands,
    place_views,
)

KEY = "cast_named_layouts"
VERSION = 1


def _mapping(raw: object) -> dict[str, Any]:
    return {k: v for k, v in raw.items() if isinstance(k, str)} if isinstance(raw, dict) else {}


def _places(raw: object) -> str:
    if not raw:
        return ""
    try:
        decoded = json.loads(raw) if isinstance(raw, str) else None
    except ValueError as exc:
        raise ValueError("Invalid place order in layout.") from exc
    if not isinstance(decoded, dict):
        raise ValueError("Invalid place order in layout.")
    clean: dict[str, list[str]] = {}
    for key in ("order", "hidden"):
        values = decoded.get(key, [])
        if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
            raise ValueError("Invalid place order in layout.")
        clean[key] = list(dict.fromkeys(values))
    from quill.core.podcasts.places import DEFAULT_ORDER

    if set(DEFAULT_ORDER).issubset(clean["hidden"]):
        raise ValueError("A layout must show at least one built-in place.")
    return json.dumps(clean)


def sanitize(raw: object) -> dict[str, Any]:
    """Normalize only the fields the layout owns. Unsupported versions are errors."""
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import EPISODES

    if not isinstance(raw, dict) or raw.get("version") != VERSION:
        raise ValueError("This is not a supported Cast layout file.")
    lists = {scope: ListState.read(v).write() for scope, v in _mapping(raw.get("lists")).items()}
    views: dict[str, Any] = {}
    for scope, entry in _mapping(raw.get("views")).items():
        result = place_views.PlaceView.read(entry).write()
        if isinstance(entry, dict) and isinstance(entry.get("columns"), dict):
            result["columns"] = ColumnLayouts.from_dict(
                {EPISODES.id: EPISODES}, entry["columns"]
            ).to_dict()
        if isinstance(entry, dict) and isinstance(entry.get("speech"), dict):
            result["speech"] = ColumnLayouts.from_dict(
                {EPISODES.id: EPISODES}, entry["speech"]
            ).to_dict()
        if result:
            views[scope] = result
    result = {
        "version": VERSION,
        "places": _places(raw.get("places")),
        "names": {k: v for k, v in _mapping(raw.get("names")).items() if isinstance(v, str)},
        "lists": {k: v for k, v in lists.items() if v},
        "views": views,
        "hidden_rows": {
            scope: sorted(archive_arrange._keys(value))
            for scope, value in _mapping(raw.get("hidden_rows")).items()
        },
        "show_hidden": sorted(archive_arrange._keys(raw.get("show_hidden"))),
        "my_commands": list(my_commands.normalize(raw.get("my_commands"))),
        "context_commands": {
            scope: list(my_commands.normalize(value))
            for scope, value in _mapping(raw.get("context_commands")).items()
        },
        "launch": launch_place.view_at(launch_place.index_for(str(raw.get("launch", "")))),
        "menus": menu_mode.normalize_mode(raw.get("menus")),
    }
    visibility = raw.get("interface_visibility")
    if isinstance(visibility, dict):
        from quill.core.podcasts.interface_profiles import ALL_VISIBLE
        from quill.core.podcasts.profile_shortcuts import sanitize as sanitize_shortcuts

        hidden = visibility.get("hidden_areas", [])
        if not isinstance(hidden, list) or any(not isinstance(area, str) for area in hidden):
            raise ValueError("Invalid profile visibility.")
        result["interface_visibility"] = {
            "hidden_areas": sorted(set(hidden) & ALL_VISIBLE),
            "full_context": bool(visibility.get("full_context", False)),
            "shortcuts": sanitize_shortcuts(visibility.get("shortcuts")),
        }
    return result


def snapshot(library: Any, mode: str) -> dict[str, Any]:
    return sanitize({
        "version": VERSION,
        "places": library.settings.places_layout,
        "names": library.settings.view_names,
        "lists": library.extra_settings.get(arrangements.LISTS),
        "views": library.extra_settings.get(place_views.KEY),
        "hidden_rows": library.extra_settings.get(archive_arrange.HIDDEN),
        "show_hidden": library.extra_settings.get(archive_arrange.SHOW_HIDDEN),
        "my_commands": library.extra_settings.get(my_commands.KEY),
        "context_commands": library.extra_settings.get(my_commands.PINS),
        "launch": library.settings.default_launch_view,
        "menus": mode,
    })


def named(library: Any) -> dict[str, Any]:
    return deepcopy(_mapping(library.extra_settings.get(KEY)))


def save(library: Any, name: str, data: object, *, replace: bool = False) -> None:
    name = name.strip()
    if not name or len(name) > 120:
        raise ValueError("Choose a layout name of at most 120 characters.")
    layouts = named(library)
    if name in layouts and not replace:
        raise ValueError("A layout with that name already exists.")
    layouts[name] = sanitize(data)
    library.extra_settings[KEY] = layouts


def apply(library: Any, data: object) -> str:
    """Replace only presentation fields; return the menu mode for the host."""
    layout = sanitize(data)  # Validate before mutating any live data.
    library.settings.places_layout = layout["places"]
    library.settings.view_names = layout["names"]
    library.settings.default_launch_view = layout["launch"]
    for key, value in (
        (arrangements.LISTS, layout["lists"]),
        (place_views.KEY, layout["views"]),
        (archive_arrange.HIDDEN, layout["hidden_rows"]),
        (archive_arrange.SHOW_HIDDEN, layout["show_hidden"]),
        (my_commands.KEY, layout["my_commands"]),
        (my_commands.PINS, layout["context_commands"]),
    ):
        if value:
            library.extra_settings[key] = value
        else:
            library.extra_settings.pop(key, None)
    return str(layout["menus"])


def _row_name(library: Any, key: str) -> str:
    """Resolve a row key for the review, without exposing feed URLs or GUIDs."""
    kind, _, ident = key.partition(":")
    if kind == "show":
        show = library.find_show(ident)
        return show.title if show else "Unavailable podcast"
    if kind == "episode":
        show_id, _, guid = ident.partition("\x00")
        show = library.find_show(show_id)
        episode = next((ep for ep in show.episodes if ep.guid == guid), None) if show else None
        return episode.title if episode else "Unavailable episode"
    folder = next((f for f in (*library.folders, *library.inbox_folders) if f.id == ident), None)
    return folder.name if folder else "Unavailable row"


def _detail_key(verb: str, scope: str, row: str) -> str:
    return f"detail:{json.dumps([verb, scope, row], ensure_ascii=False)}"


def changes(library: Any, mode: str) -> list[tuple[str, str]]:
    """Describe only active arrangement differences; named layouts are retained."""
    from quill.core.podcasts import places

    data = snapshot(library, mode)
    result: list[tuple[str, str]] = []
    if data["places"]:
        result.append(("places", "Places order and hidden places"))
    if data["names"]:
        result.append(("names", f"Renamed places ({len(data['names'])})"))
        for scope, name in sorted(data["names"].items()):
            result.append((_detail_key("name", scope, ""), f"Name of {name}"))
    layout = places.layout_for(library)
    defaults = places.layout_for(library, reset_order=True)
    for scope in sorted(layout.hidden ^ defaults.hidden):
        result.append((
            _detail_key("place_hidden", scope, ""),
            f"Visibility of {places.label(library, scope)}",
        ))
    for scope, value in sorted(data["lists"].items()):
        label = places.label(library, scope) if places.place(scope, library) else scope
        result.append((
            f"list:{scope}",
            f"{label}: {len(value.get('order', []))} ordered, "
            f"{len(value.get('pinned', []))} pinned",
        ))
        for key in value.get("pinned", []):
            result.append((
                _detail_key("pin", scope, key),
                f"{label}: pin {_row_name(library, key)}",
            ))
        for key in value.get("order", []):
            result.append((
                _detail_key("order", scope, key),
                f"{label}: order of {_row_name(library, key)}",
            ))
    for scope in sorted(data["views"]):
        label = places.label(library, scope) if places.place(scope, library) else scope
        result.append((f"view:{scope}", f"{label}: customized view"))
    for scope, value in sorted(data["hidden_rows"].items()):
        if value:
            label = places.label(library, scope) if places.place(scope, library) else scope
            result.append((f"hidden:{scope}", f"{label}: {len(value)} hidden rows"))
            for key in value:
                result.append((
                    _detail_key("hidden", scope, key),
                    f"{label}: hidden {_row_name(library, key)}",
                ))
    for name in sorted(named(library)):
        result.append((_detail_key("layout", "", name), f"Saved layout {name} (remove snapshot)"))
    for scope in data["show_hidden"]:
        result.append((
            _detail_key("reveal", scope, ""),
            f"Showing hidden rows in {places.label(library, scope)}",
        ))
    if data["my_commands"] or data["context_commands"]:
        result.append(("commands", "My Commands and context pins"))
    if data["launch"]:
        result.append(("launch", "Custom startup place"))
    if data["menus"] != "simple":
        result.append(("menus", "Advanced menu mode"))
    return result


def reset(library: Any, mode: str, category: str) -> str:
    """Reset one recorded customization or all active customizations, never saved layouts."""
    from quill.core.podcasts import places

    valid = {key for key, _label in changes(library, mode)}
    if category != "all" and category not in valid:
        raise ValueError("That customization is no longer present.")
    if category.startswith("detail:"):
        verb, scope, row = json.loads(category[len("detail:") :])
        if verb in ("pin", "order"):
            state = arrangements.state(library, scope)
            field = "pinned" if verb == "pin" else "order"
            arrangements.save(
                library,
                scope,
                replace(state, **{field: tuple(k for k in getattr(state, field) if k != row)}),
            )
        elif verb == "hidden":
            archive_arrange.set_hidden(library, scope, row, False)
        elif verb == "name":
            names = dict(library.settings.view_names)
            names.pop(scope, None)
            library.settings.view_names = names
        elif verb == "place_hidden":
            layout = places.layout_for(library)
            defaults = places.layout_for(library, reset_order=True)
            hidden = set(layout.hidden)
            (hidden.add if scope in defaults.hidden else hidden.discard)(scope)
            library.settings.places_layout = places.encode(
                replace(layout, hidden=frozenset(hidden))
            )
        elif verb == "layout":
            layouts = named(library)
            layouts.pop(row, None)
            if layouts:
                library.extra_settings[KEY] = layouts
            else:
                library.extra_settings.pop(KEY, None)
        elif verb == "reveal":
            if archive_arrange.showing_hidden(library, scope):
                archive_arrange.toggle_show_hidden(library, scope)
        return mode
    if category in ("all", "places"):
        library.settings.places_layout = places.encode(places.layout_for(library, reset_order=True))
    if category in ("all", "names"):
        library.settings.view_names = {}
    for prefix, setting in (
        ("list:", arrangements.LISTS),
        ("view:", place_views.KEY),
        ("hidden:", archive_arrange.HIDDEN),
    ):
        if category == "all":
            library.extra_settings.pop(setting, None)
        elif category.startswith(prefix):
            scope = category[len(prefix) :]
            values = _mapping(library.extra_settings.get(setting))
            values.pop(scope, None)
            if values:
                library.extra_settings[setting] = values
            else:
                library.extra_settings.pop(setting, None)
    if category in ("all", "commands"):
        library.extra_settings.pop(my_commands.KEY, None)
        library.extra_settings.pop(my_commands.PINS, None)
    if category == "all":
        library.extra_settings.pop(archive_arrange.SHOW_HIDDEN, None)
    if category in ("all", "launch"):
        library.settings.default_launch_view = ""
    return "simple" if category in ("all", "menus") else mode
