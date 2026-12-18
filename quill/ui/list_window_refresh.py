from __future__ import annotations

from collections.abc import Sequence
from typing import Any


def refresh_list_window(holder: dict[str, Any], rows: Sequence[str]) -> None:
    """Refresh an open list window once, without touching it after it closes."""
    if holder.get("closed"):
        return
    window = holder.get("window")
    set_rows = getattr(window, "set_rows", None)
    if not callable(set_rows):
        return
    keep = window.selected() if hasattr(window, "selected") else None
    set_rows(list(rows), keep=keep)
