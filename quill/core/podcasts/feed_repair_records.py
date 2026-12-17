"""Reading Feed Repair's saved records out of a library file (wx-free).

Kept apart from :mod:`subscriptions` so the library model stays inside its
size budget; :mod:`feed_repair_store` owns what the records mean.
"""

from __future__ import annotations

__all__ = ["feed_repairs_from"]


def feed_repairs_from(raw: object) -> dict[str, dict[str, object]]:
    """Feed Repair's per-show records; anything malformed is dropped."""
    if not isinstance(raw, dict):
        return {}
    return {
        str(show_id): {str(k): v for k, v in state.items()}
        for show_id, state in raw.items()
        if isinstance(state, dict) and state
    }
