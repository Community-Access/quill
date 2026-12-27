"""Quill Radio's Audiobookshelf branch: the shared rows, as Radio's browse nodes.

Every row is built by :mod:`quill.core.audiobookshelf.browse`, which Quill
Player uses too; this module only translates. A folder stays a folder; a play
row, an action and a note become *action* rows, so activating one goes through
Radio's action dispatch (``quill/ui/radio/abs_radio.py``), which opens the
listening session off the UI thread before anything plays.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable

from quill.core.audiobookshelf import browse as abs_browse
from quill.core.radio.browse_nodes import BrowseNode, action, folder

__all__ = ["FOLDER_KINDS", "HANDLERS", "ROW_KINDS", "SOURCE_ID", "SOURCE_LABEL", "rows_for"]

SOURCE_ID = abs_browse.ROOT_ID
SOURCE_LABEL = "Audiobookshelf"

#: The kinds that open (registered into ``browse_sources._HANDLERS``).
FOLDER_KINDS = (
    abs_browse.ROOT_ID,
    "absserver",
    "abslib",
    "abslist",
    "absprog",
    "abssearchresults",
    "absbook",
    "absshow",
)

#: The kinds that are rows to activate (handled by Radio's action dispatch).
ROW_KINDS = (
    "absplay",
    abs_browse.ACTION_CONNECT,
    abs_browse.ACTION_SERVERS,
    "abssearch",
    "absretry",
    "abssignin",
    "abssend",
    "absnote",
)


def _translate(row: abs_browse.AbsNode) -> BrowseNode:
    if row.kind == abs_browse.FOLDER:
        return folder(row.node_id, row.label, note=row.note)
    return action(row.node_id, row.label, note=row.note)


def rows_for(node_id: str, *, safe_mode: bool = False) -> list[BrowseNode]:
    """Radio's rows for one Audiobookshelf folder (worker thread)."""
    from quill.core.paths import app_data_dir

    data_dir = app_data_dir()  # the family's shared folder: one server list for every app
    return [_translate(row) for row in abs_browse.children(node_id, data_dir, safe_mode=safe_mode)]


def _handler(kind: str) -> Callable[..., list[BrowseNode]]:
    def handle(args: list[str], *, safe_mode: bool = False) -> list[BrowseNode]:
        return rows_for(abs_browse.make_id(kind, *args), safe_mode=safe_mode)

    return handle


#: Registered into ``browse_sources._HANDLERS``.
HANDLERS: dict[str, Callable[..., list[BrowseNode]]] = {
    kind: _handler(kind) for kind in FOLDER_KINDS
}
