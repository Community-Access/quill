"""The Cast tree's sibling lists. A copied subscription has one row per parent."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any

from quill.core.arrange import Move, Row, ordered, replace_visible
from quill.core.podcasts import folder_actions, folder_membership
from quill.core.podcasts.sorting import sort_shows

if TYPE_CHECKING:
    from quill.core.podcasts.library_view import Node
    from quill.core.podcasts.subscriptions import PodcastLibrary

ROOT = "tree:root"
FLAT = "tree:flat"
LOOSE = "tree:loose"
BRANCH = "tree:folder:"
ORDERS = "cast_tree_orders"


def scope_for(parent: str | None, layout: str) -> str:
    if layout == "podcasts_only":
        return FLAT
    if parent is not None:
        return BRANCH + parent
    return ROOT


def _orders(library: PodcastLibrary) -> dict[str, list[str]]:
    raw = getattr(library, "extra_settings", {}).get(ORDERS)
    return raw if isinstance(raw, dict) else {}


def project(library: PodcastLibrary, scope: str, nodes: list[Node]) -> list[Node]:
    """Apply just this parent's custom order. Virtual rows never enter the order."""
    from quill.core.podcasts import arrangements

    rows = _custom(library, scope, nodes)
    pins = set(arrangements.state(library, scope).pinned)
    if not pins:
        return rows
    for node in rows:
        if f"{node.kind}:{node.id}" in pins:
            node.label += ", pinned"
    return arrangements.project(library, scope, rows, lambda n: f"{n.kind}:{n.id}")


def _custom(library: PodcastLibrary, scope: str, nodes: list[Node]) -> list[Node]:
    if getattr(getattr(library, "settings", None), "show_sort_mode", "") != "custom":
        return nodes
    saved = _orders(library).get(scope)
    if not saved:
        return nodes
    # A later explicit folder sort takes precedence over stored folder positions.
    from quill.core.podcasts.library_view import setting

    if any(n.kind == "folder" for n in nodes) and setting(library, "folder_sort_mode") != "custom":
        saved = (
            [key for key in saved if isinstance(key, str) and key.startswith("show:")]
            if isinstance(saved, list)
            else []
        )
        shows = {f"show:{n.id}": n for n in nodes if n.kind == "show"}
        ordered_shows = iter(shows[key] for key in ordered(shows, saved))
        return [next(ordered_shows) if n.kind == "show" else n for n in nodes]
    by_key = {f"{node.kind}:{node.id}": node for node in nodes}
    return [by_key[key] for key in ordered(by_key, saved)]


def tree_groups(shape: Sequence[Any], layout: str) -> dict[str, tuple[str, ...]]:
    """Use the exact rendered order, including mixed lists and hidden-show filters."""
    from quill.core.podcasts.library_view import NO_FOLDER

    groups = {}

    def visit(rows: Sequence[Any], scope: str) -> None:
        keys = []
        for (kind, key), _opened, children in rows:
            if kind == "group" and key == NO_FOLDER:
                visit(children, LOOSE)
            elif kind in ("folder", "show"):
                keys.append(f"{kind}:{key}")
                if kind == "folder":
                    visit(children, BRANCH + key)
        groups[scope] = tuple(keys)

    visit(shape, scope_for(None, layout))
    return groups


def parent_id(scope: str) -> str | None:
    if scope.startswith(BRANCH):
        return scope[len(BRANCH) :]
    if scope in (ROOT, LOOSE, FLAT):
        return None
    raise ValueError("Choose a destination in Podcasts.")


def identify(library: PodcastLibrary, scope: str, key: str) -> Row:
    """Validate the exact subscription placement again before any mutation."""
    kind, _, item_id = key.partition(":")
    parent = parent_id(scope)
    if parent is not None and library.find_folder(parent) is None:
        raise ValueError("That folder is no longer available.")
    if kind == "show":
        show = library.find_show(item_id)
        if show and (scope == FLAT or parent in folder_membership.placements(library, show)):
            return Row(scope, key, show.title)
    if kind == "folder":
        folder = library.find_folder(item_id)
        if folder and folder.parent_folder_id == parent and scope not in (FLAT, LOOSE):
            return Row(scope, key, folder.name)
    raise ValueError("That row has changed. Choose it again.")


def _transfer(library: PodcastLibrary, row: Row, target: str) -> None:
    """Only a deliberate drop on a row in another branch can change a parent."""
    from quill.core.podcasts.library_view import setting

    kind, _, key = row.key.partition(":")
    parent = parent_id(target)
    if FLAT in (row.scope, target):
        raise ValueError("Choose a row in the same list.")
    if kind == "show":
        if target == ROOT and setting(library, "library_layout") == "folders_only":
            raise ValueError("Choose a podcast inside the destination folder.")
        show = library.find_show(key)
        if show is None or parent in folder_membership.placements(library, show):
            raise ValueError("The podcast is already in that folder. Choose another folder.")
        folder_membership.move_to(library, show, parent, source=parent_id(row.scope))
    elif target == LOOSE or not folder_actions.move_folder(library, key, parent):
        raise ValueError("Choose a different folder outside the one you picked up.")


def save_move(
    library: PodcastLibrary,
    groups: Mapping[str, tuple[str, ...]],
    row: Row,
    target: str,
    move: Move,
) -> tuple[str, str] | tuple[str, str, str | None]:
    """Commit a validated plan once, returning the selection key for the redraw."""
    from quill.core.podcasts.library_view import set_setting, setting

    if row.key not in groups.get(row.scope, ()) or target not in groups:
        raise ValueError("The list changed. Pick up the item again.")
    identify(library, row.scope, row.key)
    expected = set(groups[target]) | {row.key}
    if set(move.order) != expected or len(move.order) != len(expected):
        raise ValueError("The destination changed. Choose it again.")
    kind, _, key = row.key.partition(":")
    if not move.changed:
        raise ValueError("The row is already in that position.")
    if row.scope != target:
        _transfer(library, row, target)
    # Freeze what the listener saw, without saving an intermediate sort change.
    mode = library.settings.show_sort_mode
    saved = dict(_orders(library)) if mode == "custom" else {}
    if mode != "custom":
        library.shows[:] = sort_shows(library.shows, mode)
        library.settings.show_sort_mode = "custom"
    if setting(library, "folder_sort_mode") != "custom":
        set_setting(library, "folder_sort_mode", "custom")
        ranks = {
            key[7:]: index
            for siblings in groups.values()
            for index, key in enumerate(siblings)
            if key.startswith("folder:")
        }
        for folder in library.folders:
            if folder.id in ranks:
                folder.sort_order = ranks[folder.id]
    if row.scope != target:
        saved[row.scope] = [s for s in groups[row.scope] if s != row.key]
    previous = saved.get(target, [])
    previous = [s for s in previous if isinstance(s, str)] if isinstance(previous, list) else []
    saved[target] = list(replace_visible(tuple(dict.fromkeys(previous)), move.order))
    library.extra_settings[ORDERS] = saved
    _remember_folders(library, move.order)
    # Keep the original show order useful for older clients, but never change
    # another placement of a shared subscription as a side effect.
    if not library.show_folder_copies and target != FLAT:
        ids = [s[5:] for s in move.order if s.startswith("show:")]
        by_id = {show.id: show for show in library.shows}
        if len(by_id) == len(library.shows) and all(show_id in by_id for show_id in ids):
            library.shows[:] = [by_id[item] for item in replace_visible(tuple(by_id), ids)]
    if kind == "show" and library.show_folder_copies.get(key):
        return kind, key, parent_id(target)
    return kind, key


def _remember_folders(library: PodcastLibrary, rows: Sequence[str]) -> None:
    ranks = {key[7:]: i for i, key in enumerate(rows) if key.startswith("folder:")}
    for folder in library.folders:
        if folder.id in ranks:
            folder.sort_order = ranks[folder.id]
