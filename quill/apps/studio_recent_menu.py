"""Quill Studio's Recently Played submenu.

Split out of ``studio.py`` (GATE-11). A book's title is the person's own words,
so it is escaped (an ``&`` is a character, not an access key), and the first
nine rows carry a digit so every row has a keyboard route.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.core.menu_text import escape_mnemonic

__all__ = ["fill_recent_submenu"]


def fill_recent_submenu(
    wx: Any,
    frame: Any,
    submenu: Any,
    books: Sequence[Any],
    open_book: Callable[[str], None],
) -> list[object]:
    """Fill *submenu* with one row per book; return the ids the caller must keep."""
    ids: list[object] = []
    for number, book in enumerate(books, start=1):
        item_id = wx.NewIdRef()
        shown = escape_mnemonic(book.title)
        submenu.Append(item_id, f"&{number} {shown}" if number <= 9 else shown)
        frame.Bind(wx.EVT_MENU, lambda _e, p=book.path: open_book(p), id=item_id)
        ids.append(item_id)
    return ids
