"""How often QUILL Lite reads its own buffer, which is the whole point.

``GetValue()`` on a multiline control copies the entire document across the
wx/native boundary. QUILL Lite had five readers doing it -- the status bar's
counts, the heading cue's change detector, the list cue, the live spell check on
every navigation key-up, and autoformat on every keystroke -- so one pause in
typing cost three full scans and two marshals, and holding the Down arrow in a
50 MB file cost one of each per repeat (bad.md V2, V3, S8, T1).

Every test here counts reads. Nothing here checks that an answer is *right*:
that is what the rest of the suite is for, and a mirror that reads the buffer
for every question would pass all of it. These are the tests that fail if
somebody puts a ``GetValue()`` back.
"""

from __future__ import annotations

import wx

DOC = "# Title\n\nSome body text with wrods in it.\n\n## Section\n\nmore text here\n"


def test_moving_the_caret_never_reads_the_buffer_twice(lite_window) -> None:
    """The live spell check and the heading cue both ride the key-up hook.

    Between them they read the whole document twice per arrow press. They read
    the mirror now, so the first press pays once and every press after it pays
    nothing at all -- until the text actually changes.
    """
    win = lite_window(DOC, cursor=0, mode="plain")
    win.control.value_reads = 0

    for position in range(0, 40, 3):
        win.control.SetInsertionPoint(position)
        win.check_spelling_at_caret(wx.WXK_DOWN)
        win.announce_structure_at_caret()

    assert win.control.value_reads == 1


def test_an_edit_costs_exactly_one_more_read(lite_window) -> None:
    win = lite_window(DOC, cursor=0, mode="plain")
    win.check_spelling_at_caret(wx.WXK_DOWN)
    win.control.value_reads = 0

    win.control.SetInsertionPoint(0)
    win.control.WriteText("x")
    win.on_text_changed()
    win.check_spelling_at_caret(wx.WXK_DOWN)
    win.announce_structure_at_caret()

    assert win.control.value_reads == 1


def test_typing_a_run_of_characters_never_reads_the_buffer(lite_window) -> None:
    """Autoformat wants the one character behind the caret, and used to read the
    document to find it -- on the hottest path in the app. It asks the control
    for that one character now, the way QUILL has since #1346."""
    win = lite_window("hello", cursor=5, mode="plain")
    win.app.settings.autoformat = True
    win.control.value_reads = 0

    for letter in "world":
        win._autoformat(letter)

    assert win.control.value_reads == 0


def test_typing_a_letter_does_not_go_looking_for_an_abbreviation(lite_window) -> None:
    """An abbreviation is recognised by the character that *follows* it, so a
    letter cannot possibly expand anything -- and finding that out used to cost
    a full read of the document, per keystroke."""
    win = lite_window("btw", cursor=3, mode="plain")
    win.control.value_reads = 0
    win._maybe_expand()
    assert win.control.value_reads == 0


def test_the_mirror_follows_a_document_that_is_replaced_wholesale(lite_window) -> None:
    """``ChangeValue`` raises no text event, so the load paths invalidate by
    hand. A mirror that missed one would answer every question about the new
    file with the old one's text."""
    win = lite_window(DOC, cursor=0, mode="plain")
    assert win.doc_text.text == DOC

    win.control.ChangeValue("something else entirely")
    win.doc_text.invalidate()
    assert win.doc_text.text == "something else entirely"


def test_the_revision_moves_on_every_edit_and_not_on_a_caret_move(lite_window) -> None:
    """The heading cue's change detector used to be the document's *length*,
    measured by reading the whole buffer. The revision answers the same question
    for nothing -- and answers it correctly for an edit that happens to leave
    the length unchanged, which a length could never see."""
    win = lite_window("alpha", cursor=0, mode="plain")
    before = win.doc_text.revision

    win.control.SetInsertionPoint(3)
    assert win.doc_text.revision == before

    win.control.SetValue("bravo")  # same length, different document
    win.on_text_changed()
    assert win.doc_text.revision != before


# --------------------------------------------------------------------- #
# Select and Mark read the mirror too (#3241)
# --------------------------------------------------------------------- #

LONG = "".join(f"Line {n} is a sentence. And here is another one.\n" for n in range(1, 41))


def test_marking_and_coming_back_reads_the_document_once_not_per_command(lite_window) -> None:
    """F8, Set Mark, the marks' line numbers and Pop Mark each copied the whole
    document out of the control, some of them two or three times."""
    win = lite_window(LONG, cursor=LONG.index("Line 7 "), mode="plain")
    win.control.value_reads = 0

    win.cmd_start_selection()
    win.cmd_set_mark()
    win.control.SetInsertionPoint(LONG.index("Line 30 "))
    win.cmd_set_mark()
    win.cmd_pop_mark()
    win.cmd_pop_mark()

    assert win.control.value_reads == 1
    assert win.control.GetInsertionPoint() == LONG.index("Line 7 ")
    assert "Line 7." in win.announcements[-1]


def test_structural_selection_reads_nothing_more_once_the_mirror_is_filled(lite_window) -> None:
    caret = LONG.index("And here", LONG.index("Line 12 "))
    win = lite_window(LONG, cursor=caret, mode="plain")
    _ = win.doc_text.text
    win.control.value_reads = 0

    win.cmd_select_sentence()
    sentence = win.control.GetSelection()
    win.cmd_say_selection()
    win.cmd_select_block()
    win.cmd_shrink_selection()

    assert win.control.value_reads == 0
    # The same offsets the control's own text gives: the mirror is that text.
    start, end = sentence
    assert LONG[start:end].strip() == "And here is another one."


def test_a_selection_made_after_an_edit_uses_the_text_as_it_now_is(lite_window) -> None:
    win = lite_window("One two. Three four.\n", cursor=0, mode="plain")
    win.cmd_select_sentence()
    assert win.control.GetStringSelection().strip() == "One two."

    win.control.SetInsertionPoint(0)
    win.control.WriteText("Zero. ")  # the control raises its text event; the mirror drops
    win.control.SetInsertionPoint(len("Zero. On"))
    win.cmd_select_sentence()

    assert win.control.GetStringSelection().strip() == "One two."


def test_the_marks_list_numbers_its_lines_from_the_line_table(lite_window) -> None:
    win = lite_window(LONG, cursor=LONG.index("Line 3 "), mode="plain")
    assert win._line_of(LONG.index("Line 3 ")) == 3
    assert win._line_of(len(LONG) + 500) == LONG.count("\n") + 1
    win.control.value_reads = 0
    for number in (5, 15, 25, 35):
        assert win._line_of(LONG.index(f"Line {number} ")) == number
    assert win.control.value_reads == 0


def test_next_misspelling_walks_the_mirror_not_the_control(lite_window, monkeypatch) -> None:
    """Ctrl+F7 held down asked the control for the whole document per press."""
    import quill.core.spelling.navigation as navigation

    seen: list[str] = []
    monkeypatch.setattr(
        navigation,
        "step_misspelling",
        lambda text, *_a, **_k: (seen.append(text), (None, "No more misspellings"))[1],
    )
    win = lite_window(DOC, cursor=0, mode="plain")
    monkeypatch.setattr(win, "_require_spelling", lambda: True, raising=False)
    monkeypatch.setattr(win, "_spell_dictionary", lambda: None, raising=False)
    _ = win.doc_text.text
    win.control.value_reads = 0

    for _press in range(3):
        win.cmd_next_misspelling()

    assert win.control.value_reads == 0
    assert seen == [DOC, DOC, DOC]
