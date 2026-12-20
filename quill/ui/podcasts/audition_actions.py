"""Keep-discovery-open and go-to-playing actions for Cast."""

from __future__ import annotations

from typing import Any


def keep_results_open(host: Any, state: object, *, enabled: bool) -> bool:
    """Set Keep Results Open and return the resulting state."""
    if hasattr(state, "keep_results_open"):
        state.keep_results_open = enabled
    return enabled


def go_to_playing_item(host: Any, state: object) -> str:
    """Resolve the playing item and focus it if it is still in results."""
    key = getattr(state, "playing_key", "") if state is not None else ""
    visible = getattr(state, "visible_keys", ()) if state is not None else ()
    if not key or key not in visible:
        host._announce("The playing item is no longer in the results.")
        return ""
    host._announce("The playing item is selected.")
    return key
