"""Proofread a page by its doubtful lines (qs.md Part 5, item 7).

F7 and Shift+F7 move to the next and previous line the reading model was unsure
of, select it in the text and say it with its place in the list; Ctrl+F7 spells
the word at the cursor, letter by letter. The doubtful lines come from the
reading the page's text came from, so a page read before this existed, or a line
since corrected beyond recognition, simply has nothing to move to.
"""

import re

from quill.apps.scan_book import editor_offset
from quill.io.ocr import LOW_CONFIDENCE_THRESHOLD
from quill.ui.text_positions import text_index

#: Words a screen reader says for characters it would otherwise skip or slur.
SPOKEN = {" ": "space", ".": "period", ",": "comma", "-": "dash", "'": "apostrophe"}


def doubtful_spans(text, reading):
    """(start, end, line text) of each unsure line found in *text*, in order.

    Lines are searched for one after another from where the last was found, so
    a phrase that occurs twice is matched in reading order. A line no longer in
    the text (it was corrected) is left out.
    """
    if reading is None:
        return []
    spans, cursor = [], 0
    for line in reading.lines:
        words = line.text.strip()
        if not words or not 0 <= line.confidence < LOW_CONFIDENCE_THRESHOLD:
            continue
        found = text.find(words, cursor)
        if found < 0:
            continue
        spans.append((found, found + len(words), words))
        cursor = found + len(words)
    return spans


def spell(word):
    return " ".join(SPOKEN.get(c, c.upper() if c.isupper() else c) for c in word)


def word_at(text, index):
    """The word around *index* in *text*, or ""."""
    for match in re.finditer(r"[\w'’-]+", text):
        if match.start() <= index <= match.end():
            return match.group()
    return ""


class ScanProofread:
    def proofread_commands(self):
        return [
            ("next_check", "&Next line to check\tF7", lambda: self.step_check(1)),
            ("previous_check", "&Previous line to check\tShift+F7", lambda: self.step_check(-1)),
            ("spell_word", "Spe&ll the word at the cursor\tCtrl+F7", self.spell_at_cursor),
        ]

    def step_check(self, direction):
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        text = page.corrected
        spans = doubtful_spans(text, page.reading)
        if not spans:
            self.say("This page has no lines to check.")
            return
        here = text_index(self.editor, text, self.editor.GetSelection()[0])
        if direction > 0:
            ahead = [i for i, (start, _end, _t) in enumerate(spans) if start > here]
            pick, wrapped = (ahead[0], False) if ahead else (0, True)
        else:
            behind = [i for i, (start, _end, _t) in enumerate(spans) if start < here]
            pick, wrapped = (behind[-1], False) if behind else (len(spans) - 1, True)
        start, end, words = spans[pick]
        self.editor.SetSelection(
            editor_offset(self.editor, text, start), editor_offset(self.editor, text, end)
        )
        self.editor.ShowPosition(editor_offset(self.editor, text, start))
        self.editor.SetFocus()
        message = f"Line to check, {pick + 1} of {len(spans)}: {words}"
        if wrapped:
            message += f" Wrapped to the {'first' if direction > 0 else 'last'}."
        self.say(message)

    def spell_at_cursor(self):
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        text = self.editor.GetValue()
        first, last = self.editor.GetSelection()
        start = text_index(self.editor, text, first)
        end = text_index(self.editor, text, last)
        chosen = text[start:end].strip() if end > start else word_at(text, start)
        if not chosen:
            self.say("There is no word at the cursor.")
            return
        self.say(spell(chosen[:60]))
