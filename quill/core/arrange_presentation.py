"""Shared presentation overlay for clients with their own row stores.

Rows are stable keys supplied by each client. Hiding is a projection, never
removal from the store; a pin is an overlay and does not rewrite normal sorting.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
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


def _name(raw: object) -> str:
    return " ".join(raw.split())[:80] if isinstance(raw, str) else ""


@dataclass(frozen=True, slots=True)
class NamedView:
    """Presentation-only data; names are local labels, never media metadata."""

    presentation: Presentation = Presentation()
    names: tuple[tuple[str, str], ...] = ()
    show_hidden: bool = False

    @classmethod
    def read(cls, raw: object) -> NamedView:
        if not isinstance(raw, dict):
            return cls()
        names = raw.get("names")
        return cls(
            Presentation.read(raw),
            tuple((k, _name(v)) for k, v in names.items() if isinstance(k, str) and k and _name(v))
            if isinstance(names, dict)
            else (),
            raw.get("show_hidden") is True,
        )

    def write(self) -> dict[str, object]:
        result = self.presentation.write()
        if self.names:
            result["names"] = dict(self.names)
        if self.show_hidden:
            result["show_hidden"] = True
        return result

    def rename(self, key: str, name: str) -> NamedView:
        names = tuple((k, v) for k, v in self.names if k != key)
        clean = _name(name)
        return replace(self, names=(*names, (key, clean)) if clean else names)

    def label(self, key: str, default: str) -> str:
        return self.presentation.label(
            key, dict(self.names).get(key, default), show_hidden=self.show_hidden
        )


@dataclass(frozen=True, slots=True)
class ViewCollection:
    """An active view and up to 32 named snapshots, independent of media data."""

    active: NamedView = NamedView()
    saved: tuple[tuple[str, NamedView], ...] = ()

    @classmethod
    def read(cls, raw: object) -> ViewCollection:
        if not isinstance(raw, dict):
            return cls()
        saved = raw.get("saved")
        views = (
            tuple((_name(k), NamedView.read(v)) for k, v in saved.items() if _name(k))
            if isinstance(saved, dict)
            else ()
        )
        return cls(NamedView.read(raw.get("active")), views[:32])

    def write(self) -> dict[str, object]:
        result: dict[str, object] = {}
        if self.active.write():
            result["active"] = self.active.write()
        if self.saved:
            result["saved"] = {name: view.write() for name, view in self.saved}
        return result

    def save(self, name: str) -> ViewCollection:
        clean = _name(name)
        if not clean:
            return self
        others = tuple((k, v) for k, v in self.saved if k.casefold() != clean.casefold())
        return replace(self, saved=(*others, (clean, self.active))[-32:])

    def restore(self, name: str) -> ViewCollection:
        view = next((v for k, v in self.saved if k == name), None)
        return replace(self, active=view) if view is not None else self


def project_items[T](items: list[T], view: NamedView, key: Callable[[T], str]) -> list[T]:
    """Project search results by provider-owned stable IDs. Never collapse duplicates."""
    values = {key(item): item for item in items}
    if "" in values or len(values) != len(items):
        return items
    return [values[k] for k in view.presentation.project(values, show_hidden=view.show_hidden)]
