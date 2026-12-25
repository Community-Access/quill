"""Getting from one misspelling to the next, and seeing them all at once.

Split out of :mod:`quill.apps.lite_window_spelling` under GATE-11, and the line
is a real one: that module is about *judging* a word -- the dictionary, the live
check, how a misspelling is said aloud -- and this is about *finding* one.

Three commands, and they answer three different questions. Ctrl+F7 answers
"where is the next one", the list answers "how many are there and which do I
want", and both of them then hand the word to the voicing the other module owns.

The sentence for "there are none in this direction" is
:func:`quill.core.spellcheck.no_misspelling_message`, shared with QUILL: a bare
"No further misspellings" reads as "your document is clean", which is a lie when
seven are sitting behind the caret (bad.md S9).
"""

from __future__ import annotations

from quill.apps.lite_dialogs import choose_from_rows

__all__ = ["DocumentSpellingNavigationMixin"]


class DocumentSpellingNavigationMixin:
    """Next, previous, and the whole list."""

    def cmd_misspelling_list(self) -> None:
        """Every misspelling in the document, as one list you can jump from.

        Ctrl+F7 N times is the alternative, and it answers a different question:
        it moves you to the next one, and this tells you how many there are and
        lets you choose. QUILL Lite already builds exactly this data for its live
        check; it had no way to show it (bad.md 4.2, Tier 2).

        Ignored words are left out, because a list that offers you the word you
        just chose to skip is a list you have to re-skip on every visit.
        """
        from quill.core.spelling.navigation import listed_misspellings, misspelling_rows

        if not self._require_spelling():
            return
        text = self.doc_text.text
        items = listed_misspellings(
            text, self._spell_dictionary(), self.spell_ignores, filename=self.path
        )
        if not items:
            self._announce("No misspellings found")
            return
        rows = misspelling_rows(text, items)
        chosen = choose_from_rows(
            self,
            title="Misspellings",
            label="&Misspelled words in this document:",
            help_text=(
                "Every word the dictionary does not know, in document order, "
                "with the line it is on. Choose one and press Enter to go to it."
            ),
            rows=rows,
        )
        if chosen is None:
            self.control.SetFocus()
            return
        item = items[int(chosen)]
        self._go_to(item.start)
        self.control.SetSelection(item.start, item.end)
        self._announce(f"Misspelling: {item.word}")

    def cmd_next_misspelling(self) -> None:
        """Ctrl+F7: move to the next word that is not in the dictionary."""
        self._go_to_misspelling(forward=True)

    def cmd_previous_misspelling(self) -> None:
        """Ctrl+Shift+F7: move to the previous one."""
        self._go_to_misspelling(forward=False)

    def _go_to_misspelling(self, *, forward: bool) -> None:
        # The walk, the ignores and the sentence for "none this way" are shared
        # with QUILL Scan (quill.core.spelling.navigation, 2026-12-22).
        from quill.core.spelling.navigation import step_misspelling

        if not self._require_spelling():
            return
        item, message = step_misspelling(
            self.doc_text.text,  # the mirror, not a whole-document read (#3241)
            self.control.GetInsertionPoint(),
            self._spell_dictionary(),
            self.spell_ignores,
            forward=forward,
            filename=self.path,
        )
        if item is None:
            self._announce(message)
            return
        # Selected rather than merely arrived at: the word is then what Shift+F7
        # acts on, and what the reader reads on arrival.
        self.control.SetSelection(item.start, item.end)
        self._touch_status()
        self._announce(message)
        # And then the letters, after a pause. The reader has just said the
        # word, which for a misspelling is the one piece of information that
        # does not help: "recieve" and "receive" are the same sound. The pause
        # is what makes this free for somebody who does not need it -- the next
        # press of Ctrl+F7 cancels it unheard.
        self._spell_after_landing(item.word)
