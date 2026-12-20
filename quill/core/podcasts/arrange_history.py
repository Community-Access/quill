"""Undo only the arrangement that changed. Never restore an old library image."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from quill.core import arrange
from quill.core.podcasts import arrange_tree, arrangements, places
from quill.core.podcasts.library_view import set_setting, setting

if TYPE_CHECKING:
    from quill.core.podcasts.subscriptions import PodcastLibrary


def _subject(library: PodcastLibrary, key: str) -> Any:
    kind, _, ident = key.partition(":")
    if kind == "folder":
        return library.find_folder(ident)
    if kind == "playlist":
        return next((p for p in library.playlists if p.id == ident), None)
    show_id, _, guid = ident.partition("\x00")
    show = library.find_show(show_id)
    if kind == "show":
        return show
    if kind == "episode" and show:
        return show.find_episode(guid)
    return None


def _name(library: PodcastLibrary, row: arrange.Row) -> tuple[str, ...]:
    if row.scope == "places":
        return (library.settings.view_names.get(row.key, ""),)
    obj = _subject(library, row.key)
    if obj is None:
        raise ValueError("The item is no longer in the library.")
    if row.key.startswith(("episode:", "show:")):
        # Feed titles can change independently. Store only the listener's alias.
        return (obj.title if obj.feed_title else "",)
    return (obj.name,)


def _restore_name(library: PodcastLibrary, row: arrange.Row, previous: str) -> None:
    if row.scope == "places":
        if previous:
            library.settings.view_names[row.key] = previous
        else:
            library.settings.view_names.pop(row.key, None)
        return
    obj = _subject(library, row.key)
    if row.key.startswith(("episode:", "show:")):
        from quill.core.podcasts.custom_names import rename

        rename(obj, previous)
    else:
        obj.name = previous


@dataclass(frozen=True)
class TreeOrder:
    """Projection inputs alone. No episodes, playback state or feed metadata."""

    shows: tuple[str, ...]
    folders: tuple[tuple[str, int], ...]
    mode: str
    folder_mode: str
    orders: object
    parent: str | None
    copies: tuple[str | None, ...]

    @classmethod
    def read(cls, library: PodcastLibrary, row: arrange.Row) -> TreeOrder:
        obj = _subject(library, row.key)
        if obj is None:
            raise ValueError("The item is no longer in the library.")
        return cls(
            tuple(s.id for s in library.shows),
            tuple((f.id, f.sort_order) for f in library.folders),
            library.settings.show_sort_mode,
            str(setting(library, "folder_sort_mode")),
            deepcopy(library.extra_settings.get(arrange_tree.ORDERS)),
            obj.parent_folder_id if row.key.startswith("folder:") else obj.folder_id,
            tuple(library.show_folder_copies.get(obj.id, ()))
            if row.key.startswith("show:")
            else (),
        )

    def restore(self, library: PodcastLibrary, row: arrange.Row) -> None:
        obj = _subject(library, row.key)
        if self.parent is not None and library.find_folder(self.parent) is None:
            raise ValueError("The original folder no longer exists.")
        if row.key.startswith("folder:"):
            from quill.core.podcasts.folder_actions import move_folder

            if obj.parent_folder_id != self.parent and not move_folder(
                library, obj.id, self.parent
            ):
                raise ValueError("The folder structure changed. Nothing moved.")
        else:
            obj.folder_id = self.parent
            if self.copies:
                library.show_folder_copies[obj.id] = list(self.copies)
            else:
                library.show_folder_copies.pop(obj.id, None)
        library.settings.show_sort_mode = self.mode
        set_setting(library, "folder_sort_mode", self.folder_mode)
        if self.orders is None:
            library.extra_settings.pop(arrange_tree.ORDERS, None)
        else:
            library.extra_settings[arrange_tree.ORDERS] = deepcopy(self.orders)
        by_id = {s.id: s for s in library.shows}
        library.shows[:] = [by_id[k] for k in self.shows]
        ranks = dict(self.folders)
        for folder in library.folders:
            folder.sort_order = ranks[folder.id]


@dataclass(frozen=True)
class Change:
    row: arrange.Row
    verb: str
    before: object
    after: object
    position: str = ""

    def undo(self, library: PodcastLibrary) -> str:
        """Refuse changed inputs rather than clobbering a newer edit."""
        row = self.row
        current = (
            arrangements.state(library, row.scope)
            if isinstance(self.after, arrange.ListState)
            else snapshot(library, row, self.verb, tree=isinstance(self.after, TreeOrder))
        )
        if current != self.after:
            raise ValueError("This list changed since that action. Nothing was undone.")
        if self.verb == "rename" and isinstance(self.before, tuple):
            _restore_name(library, row, self.before[0])
        elif isinstance(self.before, TreeOrder):
            self.before.restore(library, row)
        elif isinstance(self.before, arrange.ListState):
            arrangements.save(library, row.scope, self.before)
        elif row.scope == "places" and isinstance(self.before, str):
            library.settings.places_layout = self.before
        suffix = f" back to {self.position}" if self.position else ""
        return f"Undid {self.verb}. {row.name}{suffix}."


def snapshot(library: PodcastLibrary, row: arrange.Row, verb: str, *, tree: bool = False) -> object:
    if verb == "rename":
        return _name(library, row)
    if tree:
        return TreeOrder.read(library, row)
    if row.scope == "places" and verb in ("move", "hide", "show"):
        return library.settings.places_layout
    return arrangements.state(library, row.scope)


def hide_next(
    library: PodcastLibrary, ids: list[str], hidden: str
) -> tuple[places.PlacesLayout, str]:
    if hidden not in ids or len(ids) < 2:
        raise ValueError("That is the last place. It stays.")
    index = ids.index(hidden)
    layout = places.hide(places.decode(library.settings.places_layout), hidden)
    return layout, ids[index + 1 if index + 1 < len(ids) else index - 1]
