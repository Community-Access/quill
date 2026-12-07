"""Find next and Find previous: repeat the last Find across every page.

Find in all pages (Ctrl+F, :mod:`quill.apps.scan_book`) remembers what was
searched for. F3 and Shift+F3 search for it again from the caret, across all
pages, and wrap around at either end. The match is selected in its page's
editor and its page and position are spoken, because neither is on the control
the focus lands on. A search that finds nothing always says so.
"""

from weakref import ref

import wx

from quill.apps.scan_book import document_matches, editor_offset


def text_index(editor, text, position):
    """The index in *text* of an editor position: the reverse of ``editor_offset``."""
    _ok, column, line = editor.PositionToXY(position)
    lines = text.split("\n")
    if line >= len(lines):
        return len(text)
    row = lines[line]
    if wx.Platform == "__WXMSW__":
        # wxMSW columns count UTF-16 code units.
        column = len(row.encode("utf-16-le")[: column * 2].decode("utf-16-le", "ignore"))
    return sum(len(item) + 1 for item in lines[:line]) + min(column, len(row))


def step(matches, page, start, end, direction):
    """(index of the match to move to, whether the search wrapped around)."""
    if direction > 0:
        found = [i for i, m in enumerate(matches) if (m[0], m[1]) >= (page, end)]
        return (found[0], False) if found else (0, True)
    found = [i for i, m in enumerate(matches) if (m[0], m[2]) <= (page, start)]
    return (found[-1], False) if found else (len(matches) - 1, True)


class FindRepeat:
    find_query = ""

    def find_commands(self):
        return [
            ("find_pages", "&Find in all pages...\tCtrl+F", self.find_in_pages),
            ("find_next", "Find &next\tF3", self.find_next),
            ("find_previous", "Find pre&vious\tShift+F3", self.find_previous),
            ("find_back", "Return from document &match", self.return_from_match),
        ]

    def find_states(self):
        # Always enabled: a disabled row swallows F3 and says nothing. The
        # handler says why it cannot search.
        return {"find_next": True, "find_previous": True}

    def find_next(self):
        self.find_again(1)

    def find_previous(self):
        self.find_again(-1)

    def find_position(self):
        """(page index, selection start, selection end) in page-text indexes."""
        page = self.current
        number = next((i for i, item in enumerate(self.pages) if item is page), None)
        if number is None:
            return 0, 0, 0
        first, last = self.editor.GetSelection()
        return (number, *(text_index(self.editor, page.corrected, i) for i in (first, last)))

    def find_again(self, direction):
        if self.find_blocked():
            return
        query = self.find_query
        if not query:
            # Nothing has been searched for yet: F3 is Find.
            self.find_in_pages()
            return
        matches, capped = document_matches(self.pages, query)
        if not matches:
            self.say(f"No matches for {query}." + (" Search limit reached." if capped else ""))
            return
        page, start, end = self.find_position()
        pick, wrapped = step(matches, page, start, end, direction)
        number, first, last, _excerpt = matches[pick]
        here = (number, first, last) == (page, start, end)
        if self.find_origin is None and self.current is not None:
            self.find_origin = (ref(self.current), self.editor.GetSelection())
        if self.pages[number] is not self.current:
            self.select_page(number)
        text = self.current.corrected
        self.editor.SetSelection(*(editor_offset(self.editor, text, i) for i in (first, last)))
        self.editor.ShowPosition(editor_offset(self.editor, text, first))
        self.editor.SetFocus()
        total = f"the first {len(matches)}" if capped else str(len(matches))
        message = f"Page {number + 1}, match {pick + 1} of {total}."
        if here:
            message += " No other matches."
        elif wrapped:
            message += f" Wrapped to the {'first' if direction > 0 else 'last'} match."
        if capped:
            message += " Search limit reached. Narrow the search."
        self.say(message)
