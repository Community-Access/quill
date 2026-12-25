"""Selection, bookmarks, and "what character am I on?".

Three editor features that a text box does not give you, all of them worth more
to a listener than to a reader, and all three built on wx-free QUILL cores that
already existed and are already tested:

* **Structural selection** -- :mod:`quill.core.selection`. Select the word, the
  line, the paragraph; or press Expand Selection repeatedly and walk outwards
  word to line to sentence to paragraph to block to document. Shift+arrow
  selects by *character*, which is the right tool for two letters and the wrong
  one for a paragraph; this is how you take hold of a structure without knowing
  where it starts.
* **Numbered bookmarks** -- :mod:`quill.core.numbered_bookmarks`, which lives in
  QUILL's own core rather than QUILL Lite's so the editor can adopt it too. A
  place you meant
  to come back to, with a number you can hold. There is no scrollbar thumb to
  remember the position of and no glance that finds the place again, so a
  bookmark is not a convenience here.

  **They survive closing the document, since 2026-09-09**, along with where
  the cursor was. That was the missing half of the same argument: "no
  scrollbar to remember the position of" does not stop being true when the
  window closes, and reopening a long file to find the nine places you marked
  gone is the same loss, merely deferred. The store is QUILL's own
  :class:`~quill.core.bookmarks.DocumentMemory`, keyed by file path and kept in
  QUILL Lite's data folder -- no sidecar file is written next to anybody's
  document.
* **Describe Character** -- :func:`quill.core.char_describe.describe_character`.
  What is actually under the cursor: its Unicode name, its code point, and a
  plain-language note for the invisibles that bite writers -- a non-breaking
  space, a smart quote, a zero-width joiner. A screen reader says "space" for
  four different characters, and this is the only way to tell which one broke
  the search.

Every one of them announces its outcome, because none of them moves focus and
therefore none of them produces anything the screen reader would say on its own.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.lite_dialogs import choose_bookmark, show_text_window
from quill.core.char_describe import describe_character
from quill.core.numbered_bookmarks import (
    MAX_BOOKMARKS,
    BookmarkSet,
    capture_anchor,
    label_for,
)
from quill.core.resume_place import (
    PLACE_NOTE_DELAY_MS,
    anchor_if_saved,
    lost_place_sentence,
    resume_place,
)
from quill.core.selection import expand_selection, line_span, paragraph_span, word_span
from quill.core.text_units import native_offset, text_index

__all__ = ["DocumentMarksMixin"]

#: The structural spans Select Word / Line / Paragraph take, and what to call
#: each when announcing how much was taken.
_SPANS: dict[str, Any] = {
    "word": word_span,
    "line": line_span,
    "paragraph": paragraph_span,
}


class DocumentMarksMixin:
    """Selection, bookmarks and character inspection for a document window."""

    # ------------------------------------------------------------------ #
    # Selection
    # ------------------------------------------------------------------ #

    def _select_span(self, kind: str) -> None:
        """Select the *kind* the caret is in, and say how much that was.

        Recorded for Reselect, which used to know only about Select Sentence
        and Select Block -- so the three commands people actually reach for
        were the three ``Ctrl+Shift+F8`` could not put back (bad.md L5).
        """
        text = self.control.GetValue()
        # The span is found in the text (one emoji, one character) and selected
        # in the control (one emoji, two positions). Used raw, every emoji
        # above the caret moved the selection a character to the left of the
        # word it was asked for -- and Ctrl+X then cut that (#3252).
        start, end = _SPANS[kind](text, text_index(text, self.control.GetInsertionPoint()))
        if end <= start:
            self._announce(f"No {kind} at the cursor")
            return
        start, end = native_offset(text, start), native_offset(text, end)
        self.control.SetSelection(start, end)
        self.control.ShowPosition(start)
        self._last_selection = (start, end)
        self._announce_span(start, end, scope=kind)
        self._touch_status()

    def cmd_select_word(self) -> None:
        self._select_span("word")

    def cmd_select_line(self) -> None:
        self._select_span("line")

    def cmd_select_paragraph(self) -> None:
        self._select_span("paragraph")

    def cmd_expand_selection(self) -> None:
        """Take the next structure outwards. Press it again to keep going.

        Word, then line, then sentence, then paragraph, then block, then the
        whole document. The scope is announced each time, so the sequence is
        something a listener can follow rather than guess at.
        """
        text = self.control.GetValue()
        start, end = self.control.GetSelection()
        if end <= start:
            start = end = self.control.GetInsertionPoint()
        grown = expand_selection(text, text_index(text, start), text_index(text, end))
        if grown is None:
            self._announce("The whole document is selected")
            return
        new_start, new_end, scope = grown
        new_start, new_end = native_offset(text, new_start), native_offset(text, new_end)
        self.control.SetSelection(new_start, new_end)
        self.control.ShowPosition(new_start)
        self._last_selection = (new_start, new_end)
        self._announce_span(new_start, new_end, scope=scope)
        self._touch_status()

    # ------------------------------------------------------------------ #
    # Describe Character
    # ------------------------------------------------------------------ #

    def cmd_describe_character(self) -> None:
        """Say exactly which character is under the cursor.

        The summary is spoken, because that is the answer nine times in ten. The
        detail -- category, code point in decimal, the note about what this
        character does to a search -- goes to the status bar's message cell, so
        it can be read again without opening anything.
        """
        self._announce(self._character_at_caret().summary)

    def _character_at_caret(self) -> Any:
        """The character the caret is on -- the one *after* any emoji before it."""
        text = self.control.GetValue()
        return describe_character(text, text_index(text, self.control.GetInsertionPoint()))

    def cmd_describe_character_detail(self) -> None:
        """The full character description, in a window that can be read line by line."""
        description = self._character_at_caret()
        show_text_window(self, "Character at the cursor", description.detail)
        self.control.SetFocus()

    # ------------------------------------------------------------------ #
    # Bookmarks
    # ------------------------------------------------------------------ #

    def _caret_index(self) -> int:
        """The caret as an index into the text.

        A bookmark's position is an index: that is what re-anchoring leaves in
        it, and what its label and anchor are taken at. The control counts an
        emoji as two positions, so the two are converted here and in
        :meth:`_go_to_bookmark` and nowhere else.
        """
        return text_index(self.doc_text.text, int(self.control.GetInsertionPoint()))

    def _set_bookmark(self, number: int) -> None:
        position = self._caret_index()
        text = self.doc_text.text
        # The anchor is the whole of L9's fix: a bookmark that remembers the
        # text around it can be *found* again after an edit, where one that
        # remembers only a number has to be guessed at.
        mark = self.bookmarks.set(
            number, position, label_for(text, position), capture_anchor(text, position)
        )
        self.persist_bookmarks()
        self._announce(f"Bookmark {mark.number} set: {mark.label}")

    def cmd_set_bookmark(self) -> None:
        """Drop a bookmark in the next free slot, or reuse slot 1 when full."""
        self._set_bookmark(self.bookmarks.next_free_number())

    def cmd_set_bookmark_1(self) -> None:
        self._set_bookmark(1)

    def cmd_set_bookmark_2(self) -> None:
        self._set_bookmark(2)

    def cmd_set_bookmark_3(self) -> None:
        self._set_bookmark(3)

    def cmd_set_bookmark_4(self) -> None:
        self._set_bookmark(4)

    def cmd_set_bookmark_5(self) -> None:
        self._set_bookmark(5)

    def cmd_set_bookmark_6(self) -> None:
        self._set_bookmark(6)

    def cmd_set_bookmark_7(self) -> None:
        self._set_bookmark(7)

    def cmd_set_bookmark_8(self) -> None:
        self._set_bookmark(8)

    def cmd_set_bookmark_9(self) -> None:
        self._set_bookmark(9)

    def _go_to_bookmark(self, mark: Any) -> None:
        position = native_offset(self.doc_text.text, mark.position)
        self._go_to(min(position, self.control.GetLastPosition()))
        self._announce(f"Bookmark {mark.number}: {mark.label}")

    def cmd_next_bookmark(self) -> None:
        mark = self.reanchored_bookmarks().next_after(self._caret_index())
        if mark is None:
            self._announce("No bookmarks in this document")
            return
        self._go_to_bookmark(mark)

    def cmd_previous_bookmark(self) -> None:
        mark = self.reanchored_bookmarks().previous_before(self._caret_index())
        if mark is None:
            self._announce("No bookmarks in this document")
            return
        self._go_to_bookmark(mark)

    def cmd_list_bookmarks(self) -> None:
        """The bookmark list: choose one to go there, or remove one from it."""
        marks = self.reanchored_bookmarks().all()
        if not marks:
            self._announce(
                f"No bookmarks in this document. Control Shift B sets one, or "
                f"Control Shift 1 to {MAX_BOOKMARKS} sets a numbered one."
            )
            return
        chosen = choose_bookmark(self, marks)
        if chosen is None:
            self.control.SetFocus()
            return
        action, number = chosen
        mark = self.bookmarks.get(number)
        if mark is None:
            self.control.SetFocus()
            return
        if action == "remove":
            self.bookmarks.clear(number)
            self.persist_bookmarks()
            self._announce(f"Bookmark {number} removed")
            self.control.SetFocus()
            return
        self._go_to_bookmark(mark)

    def cmd_clear_bookmarks(self) -> None:
        count = self.bookmarks.clear_all()
        self.persist_bookmarks()
        self._announce(
            f"Cleared {count} bookmark{'s' if count != 1 else ''}"
            if count
            else "No bookmarks to clear"
        )

    # ------------------------------------------------------------------ #
    # The one bookmark with no number
    # ------------------------------------------------------------------ #
    #
    # QUILL has had this since before QUILL Lite existed and QUILL Lite had
    # nothing like it, which is the wrong way round for a pair of editors whose
    # keys are meant to agree (bad.md P2.20). It is *not* a tenth numbered
    # bookmark and it is not a mark: a numbered bookmark is a place you mean to
    # keep, a mark is consumed when you go back to it, and this is a pin you
    # drop before going to look something up and then stop thinking about.
    #
    # No dialog, no label, no list, no persistence. Overwritten silently every
    # time it is set, because being overwritten is what it is for. QUILL's
    # wording, word for word, so somebody who moves between the two hears the
    # same two sentences.

    def cmd_set_temp_bookmark(self) -> None:
        """Ctrl+Alt+J: drop the single unnamed, one-shot jump point."""
        self.bookmarks.set_temporary(self.control.GetInsertionPoint())
        self._announce("Temporary bookmark set")

    def cmd_go_to_temp_bookmark(self) -> None:
        """Ctrl+Shift+J: go back to it, with no picker in the way."""
        position = self.bookmarks.temporary
        if position is None:
            self._announce("No temporary bookmark set")
            return
        self._go_to(min(position, self.control.GetLastPosition()))
        self._announce("Jumped to temporary bookmark")

    # ------------------------------------------------------------------ #
    # What this document remembers between sessions
    # ------------------------------------------------------------------ #

    def _memory_key(self) -> str | None:
        """This document's key in the store, or ``None`` when it has no file.

        An unsaved document is deliberately never persisted: there is nothing
        stable to key it by, and a scratch buffer that grew a row in a database
        would be a promise the next session cannot keep.
        """
        store = getattr(self.app, "document_memory", None)
        if store is None:
            return None
        return store.key_for(self.path)

    def restore_document_memory(self) -> None:
        """Put back this document's bookmarks and last cursor position.

        Called after a load, when ``self.path`` is finally known. Nothing is
        announced: the cursor moving is not an outcome the user asked for, and
        the screen reader reads the line it lands on by itself. What *would* be
        wrong is landing silently in the middle of a file with no explanation --
        so the status bar's Position cell is refreshed, which is where somebody
        checks.

        Positions are clamped to the document's length, because the file can
        have been changed by another program since the bookmarks were written
        and a bookmark past the end would send the caret nowhere.

        The cursor is found again by the text it was in (FUX-01,
        :mod:`quill.core.resume_place`), and the one case that *is* said is
        that text being gone: the cursor then starts its old line, and a
        listener told nothing would trust a place that is not theirs. It is
        said when you arrive in the window (:meth:`on_window_activated`), not
        here: the window is not shown yet, and the reader's own reading of it,
        another document's load, or the next open notice would cut it off.
        """
        key = self._memory_key()
        if key is None:
            return
        store = self.app.document_memory
        length = self.control.GetLastPosition()
        try:
            self.bookmarks = BookmarkSet.from_records(store.numbered_for(key))
            self.bookmarks.clamped_to(length)
            # The file can have changed since these were written: find each mark's
            # text again on first read rather than trusting the stored offset.
            self._bookmarks_need_reanchor = True
            last, anchor = store.last_position(key), store.last_anchor(key)
        except Exception:  # noqa: BLE001 - a bad row costs the memory, not the file
            return
        text = self.control.GetValue()
        place = resume_place(text, last if isinstance(last, int) else None, anchor)
        if place is not None:
            # An index into the text, as it was stored; the control's own
            # position for it is one further on for every emoji before it.
            position = native_offset(text, place.position)
            self.control.SetInsertionPoint(position)
            self.control.ShowPosition(position)
            self._place_on_arrival = lost_place_sentence(text, place.position) if place.lost else ""
            if getattr(self.app, "active_frame", None) is self:  # loaded after arriving
                self.on_window_activated()
        self._remembered_caret = self.control.GetInsertionPoint()
        self._tracked_length = length
        self._touch_status()

    def persist_bookmarks(self) -> None:
        """Write just the bookmarks, now, because one of them changed.

        Setting, removing or clearing a bookmark is a deliberate act somebody
        performs a handful of times in a session -- so a JSON write there costs
        nothing, and losing it to a crash costs exactly the thing a bookmark
        exists to protect. Until 2026-09-16 bookmarks were written only on
        close and after a save, so a Clear All followed by a crash came back
        with every bookmark still there (bad.md L10). QUILL writes on every Set
        and always has; this is QUILL Lite catching up to the better half.

        The CARET stays on the old cadence deliberately: it moves on every
        keystroke, and a file write per arrow key is the trade the original
        docstring was right to refuse.
        """
        key = self._memory_key()
        if key is None:
            return
        try:
            # Re-found in the text as it is now, so an edit made since the last read
            # is not written down as the old offsets (#3216).
            self.app.document_memory.set_numbered(key, self.reanchored_bookmarks().to_records())
        except Exception:  # noqa: BLE001 - a bookmark must never fail an edit
            pass

    def remember_document_memory(self) -> None:
        """Write this document's bookmarks and cursor position back to the store.

        Called when the window closes and after each save. The bookmarks are
        usually already current -- :meth:`persist_bookmarks` writes them the
        moment they change -- but the caret is not, and this is where it is
        caught up.
        """
        key = self._memory_key()
        if key is None:
            return
        store = self.app.document_memory
        try:
            store.set_numbered(key, self.reanchored_bookmarks().to_records())
            self._write_caret(key)
        except Exception:  # noqa: BLE001 - never let the store fail a close
            pass

    def on_window_activated(self) -> None:
        """The first arrival after a restore: scroll to the caret, say a lost place.

        Scrolled again because the window had no size when the caret was put
        back. The sentence is queued behind what the reader says on arrival
        (the window and the line), and said once.
        """
        note = getattr(self, "_place_on_arrival", None)
        if note is None:
            return
        self._place_on_arrival = None
        self.control.ShowPosition(self.control.GetInsertionPoint())
        if note:
            wx.CallLater(PLACE_NOTE_DELAY_MS, self._announce, note, interrupt=False)

    def remember_caret_if_moved(self) -> None:
        """Write the cursor position on the autosave tick, when it has moved.

        So a crash, a power cut or a sign-out costs at most one tick of
        reading position rather than everything since the window opened
        (FUX-01). Only when it moved, so a window left alone writes nothing.
        """
        key = self._memory_key()
        if key is None or self.control.GetInsertionPoint() == getattr(
            self, "_remembered_caret", None
        ):
            return
        try:
            self._write_caret(key)
        except Exception:  # noqa: BLE001 - a missed write must not interrupt typing
            pass

    def _write_caret(self, key: str) -> None:
        """Store the cursor and the text around it, while the text is what is saved.

        With unsaved changes the last place written stays: it is the one that
        can be found again in the file, and a place in text that is then
        discarded would be one nothing can check.
        """
        position = self.control.GetInsertionPoint()
        text, saved = self.control.GetValue(), getattr(self, "_clean_text", None)
        if saved is not None and text != saved:
            return
        index = text_index(text, position)
        anchor = anchor_if_saved(text, saved, index)
        self.app.document_memory.set_last_position(key, index, anchor=anchor)
        self._remembered_caret = position

    # ------------------------------------------------------------------ #
    # Keeping bookmarks honest
    # ------------------------------------------------------------------ #

    def _track_bookmarks(self, event: wx.CommandEvent) -> None:
        """Note that the text changed. Do nothing else.

        It used to infer a shift from the length change and the caret --
        "the document grew by nine characters and the caret is here, so
        everything after that moves nine". That is right for one insertion at
        the caret and wrong for every other edit there is: a Replace All, an
        undo, a paste over a selection, a reload that happens to change the
        length. And there was no loading guard, so opening a shorter file moved
        every bookmark in it (bad.md L9).

        A bookmark now remembers the text around it and is re-found when it is
        *read* (:meth:`~quill.core.numbered_bookmarks.BookmarkSet.reanchor`),
        which is also why this hook can be O(1): the search is over the
        document, and running it per character typed is the cost the document
        mirror exists to remove.
        """
        self._bookmarks_need_reanchor = True
        event.Skip()

    def reanchored_bookmarks(self):
        """The bookmark set, relocated to the current text if anything changed.

        Every reader goes through here rather than touching ``self.bookmarks``
        directly, because a bookmark read without re-anchoring is a bookmark
        that answers about the document as it was before the last edit -- and
        the failure mode of "some readers remembered" is one stale jump nobody
        can reproduce.
        """
        if getattr(self, "_bookmarks_need_reanchor", False):
            self._bookmarks_need_reanchor = False
            self.bookmarks.reanchor(self.doc_text.text)
        return self.bookmarks
