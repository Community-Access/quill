"""Audition and search-result state shared by Radio and Cast."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AuditionState:
    query: str = ""
    filters: dict[str, str] = field(default_factory=dict)
    provider: str = ""
    page: int = 1
    focused_key: str = ""
    playing_key: str = ""
    selected_keys: set[str] = field(default_factory=set)
    keep_results_open: bool = True
    visible_keys: tuple[str, ...] = ()
    revision: int = 0

    def begin_search(self, query: str, filters: dict[str, str], provider: str = "") -> int:
        self.query = query
        self.filters = dict(filters)
        self.provider = provider
        self.page = 1
        self.focused_key = ""
        self.selected_keys.clear()
        self.visible_keys = ()
        self.revision += 1
        return self.revision

    def replace_results(self, revision: int, keys: tuple[str, ...]) -> bool:
        """Reject late responses from an older search."""
        if revision != self.revision:
            return False
        existing = set(self.visible_keys)
        additions = tuple(key for key in keys if key not in existing)
        self.visible_keys = tuple(dict.fromkeys(self.visible_keys + additions))
        return True

    def reset_results(self, keys: tuple[str, ...]) -> None:
        self.visible_keys = keys
        if self.focused_key not in keys:
            self.focused_key = ""

    def preview(self, key: str) -> bool:
        """Select a result for preview without changing the playing item."""
        if key not in self.visible_keys:
            return False
        self.focused_key = key
        return True

    def mark_playing(self, key: str) -> None:
        self.playing_key = key

    def go_to_playing(self) -> str:
        """Return the playing key for an explicit Go to Playing Item action."""
        return self.playing_key if self.playing_key in self.visible_keys else ""

    def next_new_page(
        self, old_keys: tuple[str, ...], new_keys: tuple[str, ...]
    ) -> tuple[str, ...]:
        """Append one page, never duplicate a result already on screen."""
        combined = list(old_keys)
        for key in new_keys:
            if key not in combined:
                combined.append(key)
        return tuple(combined)


def result_key(item: Any) -> str:
    for name in ("episode_id", "station_uuid", "stream_url", "feed_url", "id"):
        value = str(getattr(item, name, "") or "").strip()
        if value:
            return f"{name}:{value}"
    return ""
