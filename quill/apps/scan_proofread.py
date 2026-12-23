"""Proofread a page by its doubtful lines (qs.md Part 5, item 7).

Ctrl+Alt+. and Ctrl+Alt+, move to the next and previous line the reading model
was unsure of, select it in the text and say it with its place in the list;
Ctrl+Alt+; spells the word at the cursor, letter by letter. They were on F7,
Shift+F7 and Ctrl+F7 until 2026-12-22, when Scan took the family's spelling
keys (wv.md Q1; keymap.py says why), and on Ctrl+F8, Ctrl+Shift+F8 and Alt+F8
until 2026-12-23, when Scan gave the F8 row back its meaning in QUILL and QUILL
Lite (rule 2): F8 extends a selection, Ctrl+F8 copies all (Scan's Copy page
text), Ctrl+Shift+F8 reselects and Alt+F8 reads all. Ctrl+Alt+. and Ctrl+Alt+,
are Next and Previous Problem in both editors -- the next place a checker
flagged -- which is what a doubtful line is, so the pair takes that chord
(rule 2). Ctrl+Alt+; beside them is free in both editors and in Scan, and keeps
the word-level check with the line-level one. The doubtful lines come from the
reading the page's text came from, so a page read before this existed, or a line
since corrected beyond recognition, simply has nothing to move to.
"""

import re
from dataclasses import replace

import wx

from quill.apps.scan_book import editor_offset
from quill.apps.scan_spelling import ScanSpelling
from quill.io.ocr import LOW_CONFIDENCE_THRESHOLD
from quill.io.scanning.document import ScanBookmark, bookmark_label
from quill.io.scanning.geometry import reading_line_location, working_geometry
from quill.io.scanning.headings import heading_spans
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.text_positions import text_index

#: Words a screen reader says for characters it would otherwise skip or slur.
SPOKEN = {" ": "space", ".": "period", ",": "comma", "-": "dash", "'": "apostrophe"}
_SENTENCE_END = re.compile(r"(?<=[.!?…])[\"'”’\\)\\]]*\\s+(?=[\"'“‘\\(\\[]*[A-Z0-9])")


def line_at_selection(reading, text, start, end):
    """Find one unambiguous OCR line containing the selection, without guessing."""
    if reading is None or reading.text != text or not 0 <= start <= end <= len(text):
        return None
    candidates = []
    for index, line in enumerate(reading.lines):
        words = line.text.strip()
        if not words:
            continue
        first = text.find(words)
        if first < 0 or text.find(words, first + 1) >= 0:
            continue
        last = first + len(words)
        if first <= start < last and end <= last:
            candidates.append(index)
    return candidates[0] if len(candidates) == 1 else None


def original_line_description(page, start, end):
    """Describe a recognized line's position in the original stored picture."""
    from quill.io.scanning.geometry import reading_line_location

    reading = page.reading
    index = line_at_selection(reading, page.corrected, start, end)
    if index is None or reading is None or reading.geometry is None:
        return None
    polygon = reading_line_location(page, index, original=True)
    if polygon is None:
        return None
    width, height = reading.geometry.original_size
    xs, ys = zip(*polygon, strict=True)
    left, right = min(xs) / width * 100, max(xs) / width * 100
    top, bottom = min(ys) / height * 100, max(ys) / height * 100
    return (
        f"Original stored picture: {left:.0f} to {right:.0f} percent from the left, "
        f"{top:.0f} to {bottom:.0f} percent from the top. "
        "Position is approximate and refers to the picture before orientation."
    )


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


def sentence_spans(text):
    starts = [0] if text.strip() else []
    starts.extend(match.end() for match in _SENTENCE_END.finditer(text))
    found = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        while start < end and text[start].isspace():
            start += 1
        if start < end:
            found.append((start, end, text[start:end].strip()))
    return found


def spell(word):
    return " ".join(SPOKEN.get(c, c.upper() if c.isupper() else c) for c in word)


def word_at(text, index):
    """The word around *index* in *text*, or ""."""
    for match in re.finditer(r"[\w'’-]+", text):
        if match.start() <= index <= match.end():
            return match.group()
    return ""


class ScanProofread(ScanSpelling):
    def proofread_commands(self):
        return [
            ("next_check", "&Next line to check\tCtrl+Alt+.", lambda: self.step_check(1)),
            (
                "previous_check",
                "&Previous line to check\tCtrl+Alt+,",
                lambda: self.step_check(-1),
            ),
            ("spell_word", "Spe&ll the word at the cursor\tCtrl+Alt+;", self.spell_at_cursor),
            ("next_heading", "Next &heading\tF11", lambda: self.step_heading(1)),
            ("previous_heading", "Previous h&eading\tShift+F11", lambda: self.step_heading(-1)),
            ("text_location", "Locate text on page picture", self.locate_text_on_picture),
            ("picture_location", "Find text at page region", self.find_text_at_picture_region),
            ("add_bookmark", "A&dd bookmark at cursor", self.add_bookmark),
            # QUILL's and QUILL Lite's bookmark keys (rule 2), free in Scan.
            ("next_bookmark", "Next boo&kmark\tF2", lambda: self.step_bookmark(1)),
            ("previous_bookmark", "Previous book&mark\tShift+F2", lambda: self.step_bookmark(-1)),
            ("next_sentence", "Next se&ntence", lambda: self.step_sentence(1)),
            ("previous_sentence", "Pre&vious sentence", lambda: self.step_sentence(-1)),
        ]

    def step_sentence(self, direction):
        if not self.pages:
            self.say("There are no sentences to move through.")
            return
        current_page = self.pages.index(self.current) if self.current in self.pages else 0
        first = self.editor.GetSelection()[0] if self.current is not None else 0
        here = (
            current_page,
            text_index(self.editor, self.current.corrected, first)
            if self.current is not None
            else 0,
        )
        entries = [
            (page_number, start, end, words)
            for page_number, page in enumerate(self.pages)
            for start, end, words in sentence_spans(page.corrected)
        ]
        if not entries:
            self.say("There are no recognized sentences to move through.")
            return
        if direction > 0:
            ahead = [entry for entry in entries if (entry[0], entry[1]) > here]
            chosen = ahead[0] if ahead else entries[0]
        else:
            behind = [entry for entry in entries if (entry[0], entry[1]) < here]
            chosen = behind[-1] if behind else entries[-1]
        page_number, start, end, words = chosen
        self.select_page(page_number)
        text = self.pages[page_number].corrected
        self.editor.SetSelection(
            editor_offset(self.editor, text, start),
            editor_offset(self.editor, text, end),
        )
        self.editor.ShowPosition(editor_offset(self.editor, text, start))
        self.editor.SetFocus()
        self.say(f"Page {page_number + 1}. {words[:500]}")

    def add_bookmark(self):
        page = self.current
        if page is None or self.busy:
            return
        first, last = self.editor.GetSelection()
        start = text_index(self.editor, page.corrected, first)
        end = text_index(self.editor, page.corrected, last)
        with wx.TextEntryDialog(
            self,
            "Name this reading position or selection:",
            "Add bookmark",
        ) as dialog:
            if show_modal_dialog(dialog, "Add bookmark") != wx.ID_OK:
                return
            name = dialog.GetValue().strip()[:200]
        if not name:
            self.say("Bookmark name cannot be empty.")
            return
        context = page.corrected[
            max(0, start - 30) : min(len(page.corrected), max(end, start) + 90)
        ]
        added = ScanBookmark(name, start, end if end > start else None, context)
        page.bookmarks = (
            *(mark for mark in page.bookmarks if bookmark_label(mark) != name),
            added,
        )
        self.unsaved = True
        self.say(f"Bookmark {name} added to page {self.pages.index(page) + 1}.")

    def step_bookmark(self, direction):
        if not self.pages:
            self.say("There are no bookmarks in this session.")
            return
        entries = []
        for page_number, page in enumerate(self.pages):
            for bookmark in page.bookmarks:
                if isinstance(bookmark, ScanBookmark):
                    entries.append((
                        page_number,
                        bookmark.start,
                        bookmark.end or bookmark.start,
                        bookmark.name,
                    ))
                elif isinstance(bookmark, str) and bookmark:
                    entries.append((page_number, 0, 0, bookmark))
        if not entries:
            self.say("There are no bookmarks in this session.")
            return
        current_page = self.pages.index(self.current) if self.current in self.pages else 0
        first = self.editor.GetSelection()[0]
        here = (
            current_page,
            text_index(self.editor, self.current.corrected, first)
            if self.current is not None
            else 0,
        )
        if direction > 0:
            ahead = [entry for entry in entries if (entry[0], entry[1]) > here]
            chosen = ahead[0] if ahead else entries[0]
        else:
            behind = [entry for entry in entries if (entry[0], entry[1]) < here]
            chosen = behind[-1] if behind else entries[-1]
        page_number, start, end, name = chosen
        page = self.pages[page_number]
        self.select_page(page_number)
        text = page.corrected
        self.editor.SetSelection(
            editor_offset(self.editor, text, min(start, len(text))),
            editor_offset(self.editor, text, min(end, len(text))),
        )
        self.editor.ShowPosition(editor_offset(self.editor, text, min(start, len(text))))
        self.editor.SetFocus()
        mark = next(
            (bookmark for bookmark in page.bookmarks if bookmark_label(bookmark) == name),
            None,
        )
        lost = isinstance(mark, ScanBookmark) and mark.lost
        self.say(
            f"Bookmark {name}, page {page_number + 1}."
            + (" Original location changed; review this bookmark." if lost else "")
        )

    def locate_text_on_picture(self):
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        if self.busy:
            self.say("Wait for the current operation to finish.")
            return
        text = self.editor.GetValue()
        if text != page.corrected:
            self.say("Picture location unavailable while page text is changing.")
            return
        selection = self.editor.GetSelection()
        start, end = (text_index(self.editor, text, position) for position in selection)
        snapshot = replace(page)
        self.busy = True
        self.say("Checking the original picture location.")

        def finished(result):
            self.busy = False
            if result.exception():
                self.say(f"Could not check the picture location: {result.exception()}")
                return
            if (
                self.current is not page
                or not any(current is page for current in self.pages)
                or page.image != snapshot.image
                or page.replacement != snapshot.replacement
                or page.turns != snapshot.turns
                or page.geometry != snapshot.geometry
                or page.reading != snapshot.reading
                or page.corrected != snapshot.corrected
                or page.text_image_stale != snapshot.text_image_stale
                or self.editor.GetValue() != text
                or self.editor.GetSelection() != selection
            ):
                self.say("Page or reading position changed. Picture location was not shown.")
                return
            self.say(
                result.result()
                or "Picture location unavailable for this text. "
                "Choose one unchanged recognized line with a known position."
            )

        self.worker(lambda: original_line_description(snapshot, start, end), finished)

    def find_text_at_picture_region(self):
        page = self.current
        reading = page.reading if page is not None else None
        geometry = working_geometry(page) if page is not None else None
        if page is None or reading is None or geometry is None:
            self.say("Picture-to-text navigation is unavailable for this page.")
            return
        with wx.TextEntryDialog(
            self,
            "Describe a region in the working picture: left, top, width and height, "
            "each a percentage from 0 to 100.",
            "Find text at page region",
        ) as dialog:
            dialog.SetValue("0 0 100 100")
            if show_modal_dialog(dialog, "Find text at page region") != wx.ID_OK:
                return
            raw = dialog.GetValue().replace(",", " ").split()
        try:
            left, top, width, height = (float(value) for value in raw)
        except (TypeError, ValueError):
            self.say("Enter four percentages for the picture region.")
            return
        if (
            len(raw) != 4
            or not all(0 <= value <= 100 for value in (left, top, width, height))
            or width <= 0
            or height <= 0
            or left + width > 100
            or top + height > 100
        ):
            self.say("The picture region must stay within 0 to 100 percent.")
            return
        region = (
            left * geometry.size[0] / 100,
            top * geometry.size[1] / 100,
            (left + width) * geometry.size[0] / 100,
            (top + height) * geometry.size[1] / 100,
        )
        matches = []
        for index, line in enumerate(reading.lines):
            polygon = reading_line_location(page, index)
            if polygon is None:
                continue
            xs, ys = zip(*polygon, strict=True)
            center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            if region[0] <= center[0] <= region[2] and region[1] <= center[1] <= region[3]:
                words = line.text.strip()
                if words and page.corrected.count(words) == 1:
                    matches.append((index, page.corrected.find(words), len(words), words))
        if len(matches) != 1:
            self.say(
                "Picture region did not identify one unchanged recognized line. "
                "Narrow the region or use the OCR text."
            )
            return
        _index, start, length, words = matches[0]
        self.editor.SetSelection(
            editor_offset(self.editor, page.corrected, start),
            editor_offset(self.editor, page.corrected, start + length),
        )
        self.editor.SetFocus()
        self.say(f"Selected text from picture region: {words}")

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
        self.step_to(text, spans, direction, "Line to check")

    def step_heading(self, direction):
        """F11 and Shift+F11: the next or previous line that looks like a heading."""
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        text = page.corrected
        spans = heading_spans(text, page.reading.lines if page.reading else [])
        if not spans:
            self.say("No headings found on this page.")
            return
        self.step_to(text, spans, direction, "Heading")

    def step_to(self, text, spans, direction, noun):
        """Select the next or previous of *spans* from the cursor and say it."""
        first, last = self.editor.GetSelection()
        here = text_index(self.editor, text, first)
        # A bare cursor sitting on a match finds it (a page's title, at the very
        # start); a selection is the one already found, so the next is beyond it.
        on_it = first == last
        if direction > 0:
            ahead = [
                i
                for i, (start, _end, _t) in enumerate(spans)
                if start > here or (on_it and start == here)
            ]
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
        message = f"{noun}, {pick + 1} of {len(spans)}: {words}"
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
