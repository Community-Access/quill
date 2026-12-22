"""Shared presentation overlay for clients with their own row stores.

Rows are stable keys supplied by each client. Hiding is a projection, never
removal from the store; a pin is an overlay and does not rewrite normal sorting.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

from quill.core.arrange import ListState


def key_tuple(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, (list, tuple)):
        return ()
    return tuple(dict.fromkeys(key for key in raw if isinstance(key, str) and key))


@dataclass(frozen=True, slots=True)
class Presentation:
    rows: ListState = ListState()
    hidden: tuple[str, ...] = ()

    @classmethod
    def read(cls, raw: object) -> Presentation:
        if not isinstance(raw, dict):
            return cls()
        return cls(ListState.read(raw), key_tuple(raw.get("hidden")))

    def write(self) -> dict[str, object]:
        result = self.rows.write()
        if self.hidden:
            result["hidden"] = list(self.hidden)
        return result

    def toggle_pin(self, key: str) -> Presentation:
        return replace(self, rows=self.rows.toggle_pin(key))

    def set_hidden(self, key: str, hidden: bool) -> Presentation:
        values = tuple(item for item in self.hidden if item != key)
        return replace(self, hidden=(*values, key) if hidden else values)

    def project(self, rows: Iterable[str], *, show_hidden: bool = False) -> tuple[str, ...]:
        hidden = set() if show_hidden else set(self.hidden)
        return self.rows.project(key for key in rows if key not in hidden)

    def label(self, key: str, title: str, *, show_hidden: bool = False) -> str:
        value = self.rows.label(key, title)
        return f"{value}, hidden" if show_hidden and key in self.hidden else value

    def prune(self, keys: Iterable[str]) -> Presentation:
        """Only call with a full authoritative row inventory."""
        members = set(keys)
        return Presentation(
            ListState(
                tuple(k for k in self.rows.order if k in members),
                tuple(k for k in self.rows.pinned if k in members),
            ),
            tuple(k for k in self.hidden if k in members),
        )
