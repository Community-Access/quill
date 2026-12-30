"""Safe Cast-only keyboard profile overlays; family hotkeys remain global."""

from __future__ import annotations

from typing import Any

from quill.core.keymap_query import canonical_binding, find_keymap_conflicts
from quill.core.reserved_keys import reservation_for

# Only local menu-label bindings actually resolved through the keymap.
# Literal transport keys and the protected routes are not editable here.
EDITABLE = frozenset({
    "podcasts.browse",
    "podcasts.new_folder",
    "podcasts.lineups",
    "podcasts.go_to_position",
    "podcasts.where_am_i",
    "podcasts.time_remaining",
    "podcasts.say_now_playing",
    "podcasts.player_information",
    "podcasts.bookmark_note",
    "podcasts.episode_bookmarks",
    "podcasts.now_playing",
    "podcasts.mark_all_played",
    "podcasts.start_over",
    "podcasts.tutorials",
})
PROTECTED = frozenset({"Ctrl+Alt+Shift+G", "Ctrl+Shift+F6", "Alt+Shift+T"})


def sanitize(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    result: dict[str, str] = {}
    for key, value in raw.items():
        if key not in EDITABLE or not isinstance(value, str):
            continue
        if not value:
            result[key] = ""
            continue
        binding = canonical_binding(value)
        if binding and binding not in PROTECTED and not reservation_for(binding):
            result[key] = binding
    return result


def apply(base: dict[str, str], raw: Any) -> dict[str, str]:
    """An invalid or newly conflicting overlay never takes keys from the base."""
    overrides = sanitize(raw)
    candidate = {**base, **overrides}
    for key, binding in overrides.items():
        if binding and find_keymap_conflicts(candidate, key, binding):
            return dict(base)
    return candidate


def capture(base: dict[str, str], current: dict[str, str]) -> dict[str, str]:
    return sanitize({
        key: current.get(key, "") for key in EDITABLE if current.get(key, "") != base.get(key, "")
    })
