"""Browse mode by misspelling and by page, and the page said once on crossing.

Two browse-mode keys, added 2026-10-17, in a module of their own because
``main_frame_browse.py`` is near the line cap (GATE-11):

* **M / Shift+M** -- the next or previous misspelled word. The same spelling
  data the Quick Nav panel lists as Misspellings
  (:func:`quill.core.spellcheck.list_misspellings`, with the user's
  dictionaries), so the panel and the key never disagree about what is wrong.
  The word itself is said with its line, because a caret moved by a command is
  not something every screen reader reads out.
* **F / Shift+F** -- the next or previous page, over the form feeds that mark
  page breaks (how QUILL's PDF reader separates pages, and how a BRF or a
  plain-text file with page breaks arrives). F for form feed: P is already
  Paragraph. Says "Page 5 of 12".

And one thing that is not a key: when the caret crosses a page break by any
movement -- an arrow, Page Down, a search -- "Page 5 of 12" is said **once**,
and not again until the caret is on a different page. The latch
(:class:`quill.core.navigation.PageLatch`) is what stops it being re-spoken on
every arrow key; a document without form feeds never says anything. F and
Shift+F settle the latch, so their own announcement is not followed by a
second one.

QUILL Lite has no browse mode, so it has neither key; its status bar shows
the same page count (:func:`quill.core.navigation.page_position`).

**What a keypress costs (#4706 row 4).** M used to hash the whole document on
every press to ask the spelling memo whether it had changed, copy the answer
and walk it from the top; the skip-container keys (the comma and full stop of
browse mode, out of a list or table) built a table of every line start with a
Python loop over every character. On a book that is a pause per key, and a
pause in browse mode is silence. Now:

* M keeps the misspellings it found for *this* text and this dictionary, and
  finds the neighbour by bisection. An edit, a newly learned word or another
  document is a different key, so the next press reads the text as it is now.
* The skip keys read only the lines of the list or table the caret is in
  (:func:`container_skip_target`), by searching outwards from the caret.
"""

from __future__ import annotations

import re
from bisect import bisect_left, bisect_right
from collections.abc import Callable
from typing import Any

from quill.core.browser_preview import guess_preview_kind
from quill.core.marks import line_column_for_position
from quill.core.navigation import PageLatch, page_starts, page_target

__all__ = ["BrowsePagesMixin", "container_skip_target"]

_TABLE_LINE = re.compile(r"^\s*\|.+\|\s*$|^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
_HTML_LIST_LINE = re.compile(r"<li(?:\s+[^>]*)?>|<(?:ul|ol)(?:\s+[^>]*)?>", re.IGNORECASE)
_HTML_TABLE_LINE = re.compile(r"<table(?:\s+[^>]*)?>", re.IGNORECASE)


def container_skip_target(
    text: str, cursor: int, kind_of: Callable[[str], str | None], *, reverse: bool
) -> tuple[str | None, int | None]:
    """Where a skip out of the list or table at *cursor* lands.

    Returns ``(kind, target)``: *kind* is None when the caret's line is in no
    container, and *target* is None when the container runs to that end of the
    document. *kind_of* names a line's container (``"list"``, ``"table"``) or
    returns None. Only the container's own lines and the one beyond are read.
    """
    position = max(0, min(cursor, len(text)))

    def line_from(start: int) -> tuple[str, int]:
        end = text.find("\n", start)
        if end == -1:
            end = len(text)
        return text[start:end].rstrip("\r\n"), end

    top = text.rfind("\n", 0, position) + 1
    line, bottom_end = line_from(top)
    kind = kind_of(line)
    if kind is None:
        return None, None
    if reverse:
        while top > 0:
            above = text.rfind("\n", 0, top - 1) + 1
            if kind_of(text[above : top - 1].rstrip("\r\n")) != kind:
                return kind, above
            top = above
        return kind, None
    while bottom_end < len(text):  # a newline ends this line, so a next one exists
        below = bottom_end + 1
        line, end = line_from(below)
        if kind_of(line) != kind:
            return kind, below
        bottom_end = end
    return kind, None


class BrowsePagesMixin:
    """Misspelling and page navigation for browse mode, mixed into MainFrame."""

    # ------------------------------------------------------------------ #
    # M and Shift+M
    # ------------------------------------------------------------------ #

    def _browse_misspelling(self, *, reverse: bool) -> None:
        text = self._browse_text()  # type: ignore[attr-defined]
        found, starts = self._browse_misspellings(text)
        if not found:
            self._quill_feedback(  # type: ignore[attr-defined]
                "No misspelled words in this document.",
                status_message="No misspellings found",
                sound_kind="error",
            )
            return
        cursor = int(self.editor.GetInsertionPoint())  # type: ignore[attr-defined]
        wrap = bool(getattr(self.settings, "browse_mode_wrap", True))  # type: ignore[attr-defined]
        # The neighbour by bisection: the first start after the caret, or the
        # last one before it.
        index = bisect_left(starts, cursor) - 1 if reverse else bisect_right(starts, cursor)
        if 0 <= index < len(found):
            target = found[index]
        else:
            target = (found[-1] if reverse else found[0]) if wrap else None
        if target is None:
            direction = "previous" if reverse else "next"
            self._quill_feedback(  # type: ignore[attr-defined]
                f"No {direction} misspelled word.",
                status_message=f"No {direction} misspelling",
                sound_kind="error",
            )
            return
        self._browse_land(target.start)
        self.editor.SetSelection(target.start, target.end)  # type: ignore[attr-defined]
        line, _column = line_column_for_position(text, target.start)
        message = f"Misspelled: {target.word}, line {line}"
        self._quill_feedback(message, status_message=message, sound_kind="move")  # type: ignore[attr-defined]

    def _browse_misspellings(self, text: str) -> tuple[list[Any], list[int]]:
        """The misspellings of *text* and their starts, kept while nothing changed.

        Kept for this document, this dictionary and this exact text. The text
        is compared, not hashed: for the same string object that is free, and
        for an equal copy it is a memory compare, a small fraction of what
        hashing it cost on every press. Anything else -- an edit, a word taught
        to the dictionary, another tab -- misses and is read afresh.
        """
        from quill.core.spellcheck import list_misspellings

        document = getattr(self, "document", None)
        path = getattr(document, "path", None)
        try:
            dictionary = self._spell_dictionary()  # type: ignore[attr-defined]
            key = (id(document), path, id(dictionary), len(dictionary))
            kept = getattr(self, "_browse_misspellings_kept", None)
            if kept is not None and kept[0] == key and (kept[1] is text or kept[1] == text):
                return kept[2], kept[3]
            found = list_misspellings(text, dictionary, filename=path)
        except Exception:  # noqa: BLE001 - a spell-check hiccup never breaks browse mode
            return [], []
        starts = [item.start for item in found]
        # The dictionary itself is held so its id cannot be reused by another.
        self._browse_misspellings_kept = (key, text, found, starts, dictionary)
        return found, starts

    # ------------------------------------------------------------------ #
    # Skip out of a list or table
    # ------------------------------------------------------------------ #

    def _browse_container_kind(self, line: str) -> str | None:
        if self._parse_list_manager_line(line) is not None:  # type: ignore[attr-defined]
            return "list"
        if _TABLE_LINE.match(line):
            return "table"
        if _HTML_LIST_LINE.search(line):
            return "list"
        if _HTML_TABLE_LINE.search(line):
            return "table"
        return None

    def _browse_skip_container(self, *, reverse: bool) -> None:
        text = self._browse_text()  # type: ignore[attr-defined]
        cursor = int(self.editor.GetInsertionPoint())  # type: ignore[attr-defined]
        kind, target = container_skip_target(
            text, cursor, self._browse_container_kind, reverse=reverse
        )
        if kind is None or target is None:
            if kind is None:
                noun = "list or table at cursor"
            else:
                noun = "previous line before container" if reverse else "next line after container"
            self._browse_not_found(  # type: ignore[attr-defined]
                noun,
                guess_preview_kind(self.document.path, text),  # type: ignore[attr-defined]
            )
            return
        self._browse_land(target)
        line, column = line_column_for_position(text, target)
        label = "previous line before" if reverse else "next line after"
        self._browse_feedback_move(f"Moved to {label} {kind}", line, column)  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ #
    # F and Shift+F
    # ------------------------------------------------------------------ #

    def _browse_page(self, *, reverse: bool) -> None:
        text = self._browse_text()  # type: ignore[attr-defined]
        starts = page_starts(text)
        if len(starts) < 2:
            self._quill_feedback(  # type: ignore[attr-defined]
                "This document has no page breaks.",
                status_message="No page breaks",
                sound_kind="error",
            )
            return
        cursor = int(self.editor.GetInsertionPoint())  # type: ignore[attr-defined]
        target = page_target(starts, cursor, forward=not reverse)
        if target is None and bool(getattr(self.settings, "browse_mode_wrap", True)):  # type: ignore[attr-defined]
            target = starts[-1] if reverse else starts[0]
        if target is None:
            direction = "previous" if reverse else "next"
            self._quill_feedback(  # type: ignore[attr-defined]
                f"No {direction} page.", status_message=f"No {direction} page", sound_kind="error"
            )
            return
        self._browse_land(target)
        page = bisect_right(starts, target)
        self._page_latch().settle(page, getattr(self, "document", None))
        message = f"Page {page} of {len(starts)}"
        self._quill_feedback(message, status_message=message, sound_kind="move")  # type: ignore[attr-defined]

    def _browse_land(self, target: int) -> None:
        """Move the caret the way every browse jump does: Back returns from it."""
        self._record_location_before_jump()  # type: ignore[attr-defined]
        self._move_point(target)  # type: ignore[attr-defined]
        self.editor.SetFocus()  # type: ignore[attr-defined]
        self._location_ring.record(target)  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ #
    # The page said once, on crossing
    # ------------------------------------------------------------------ #

    def _page_latch(self) -> PageLatch:
        latch = getattr(self, "_browse_page_latch", None)
        if latch is None:
            latch = PageLatch()
            self._browse_page_latch = latch
        return latch

    def _cached_page_starts(self) -> list[int]:
        """The page starts, re-read only when the document or its length changed,
        so an arrow key in a long PDF is not a read of the whole text."""
        editor: Any = getattr(self, "editor", None)
        document = getattr(self, "document", None)
        key = (id(document), int(editor.GetLastPosition()))
        cached = getattr(self, "_browse_page_starts_cache", None)
        if cached is not None and cached[0] == key:
            return list(cached[1])
        starts = page_starts(self._browse_text())  # type: ignore[attr-defined]
        self._browse_page_starts_cache = (key, starts)
        return starts

    def _maybe_announce_page_crossing(self) -> None:
        """Say "Page N of M" when the caret has just crossed a page break."""
        try:
            starts = self._cached_page_starts()
            if len(starts) < 2:
                return
            page = bisect_right(starts, int(self.editor.GetInsertionPoint()))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - a dead control mid-close; a cue never raises
            return
        if self._page_latch().crossed(page, getattr(self, "document", None)):
            self._announce(f"Page {page} of {len(starts)}")  # type: ignore[attr-defined]
