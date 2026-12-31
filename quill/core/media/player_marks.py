"""Snapshot-based, occurrence-specific marking for the Player playlist."""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.media.player_playlist import Item


class TrackMarks:
    """Each source position has its own mark, including repeated files/titles.

    Keep strong references to the source occurrences. If the playlist changes
    while the dialog is open, fail closed rather than targeting another row.
    """

    def __init__(self, items: Sequence[Item], labels: Sequence[str], lengths: Sequence[int]):
        self.items = tuple(items)
        self.labels = tuple(labels)
        self.lengths = tuple(lengths)
        self.checked: set[int] = set()

    def visible(self, filter_text: str) -> list[int]:
        query = filter_text.casefold().strip()
        return [i for i, label in enumerate(self.labels) if query in label.casefold()]

    def set_checked(self, rows: Sequence[int], checked: bool) -> None:
        for row in rows:
            if 0 <= row < len(self.items):
                if checked:
                    self.checked.add(row)
                else:
                    self.checked.discard(row)

    def invert(self) -> None:
        self.checked = set(range(len(self.items))) - self.checked

    def rows(self) -> list[int]:
        return sorted(self.checked)

    def totals(self) -> tuple[int, int, int]:
        known = [self.lengths[i] for i in self.rows() if self.lengths[i] > 0]
        return len(self.checked), sum(known), len(self.checked) - len(known)

    def matches(self, current: Sequence[Item]) -> bool:
        return len(current) == len(self.items) and all(
            a is b for a, b in zip(self.items, current, strict=True)
        )


def move_group(size: int, selected: Sequence[int], position: int) -> tuple[list[int], list[int]]:
    """Return old indexes in new order, and marked indexes at new position."""
    chosen = sorted(set(selected))
    rest = [i for i in range(size) if i not in chosen]
    start = max(0, min(len(rest), position))
    return rest[:start] + chosen + rest[start:], list(range(start, start + len(chosen)))
