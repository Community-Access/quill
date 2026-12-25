"""Selection, bookmarks and Describe Character after an emoji (#3252, #3216).

All three read the caret from the control and looked it up in the text. The
control counts an emoji as two positions and the text counts it as one
character, so each emoji above the caret moved the answer one character to the
left: Select Word took the end of the word before, Describe Character named the
neighbour, and a bookmark was labelled and anchored one character away from
where it was dropped -- and then reloaded there.
"""

from __future__ import annotations

from typing import Any

GRIN = "\U0001f600"


def test_select_word_takes_the_word_under_the_caret(lite_window_utf16: Any) -> None:
    text = f"{GRIN}{GRIN}{GRIN} alpha beta gamma"
    win = lite_window_utf16(text, cursor=text.index("beta"))
    win.cmd_select_word()
    assert win.control.selected_text() == "beta"


def test_select_line_takes_the_whole_line(lite_window_utf16: Any) -> None:
    text = f"{GRIN}{GRIN}\nsecond line\nthird\n"
    win = lite_window_utf16(text, cursor=text.index("second") + 3)
    win.cmd_select_line()
    assert win.control.selected_text().rstrip("\n") == "second line"


def test_expand_selection_grows_from_the_word_it_started_on(lite_window_utf16: Any) -> None:
    text = f"{GRIN}{GRIN} one two three.\nnext line\n"
    win = lite_window_utf16(text, cursor=text.index("two") + 1)
    win.cmd_expand_selection()
    assert win.control.selected_text() == "two"
    win.cmd_expand_selection()
    assert "two" in win.control.selected_text()
    assert win.control.selected_text().startswith(GRIN)  # the line, from its first character


def test_describe_character_names_the_character_the_caret_is_on(
    lite_window_utf16: Any,
) -> None:
    text = f"{GRIN}{GRIN}aZ"
    win = lite_window_utf16(text, cursor=text.index("Z"))
    win.cmd_describe_character()
    assert "Z" in win.announcements[-1]
    assert "LATIN CAPITAL LETTER Z" in win.announcements[-1].upper()


def test_a_bookmark_is_labelled_and_found_where_it_was_dropped(lite_window_utf16: Any) -> None:
    text = f"{GRIN}{GRIN}{GRIN} intro\nfirst target line\nsecond line\n"
    here = text.index("first target")
    win = lite_window_utf16(text, cursor=here)
    win.cmd_set_bookmark()
    assert "first target line" in win.announcements[-1]

    win.control.SetInsertionPoint(0)
    win.cmd_next_bookmark()
    assert win.control.caret_index() == here


def test_a_bookmark_after_emoji_survives_an_edit_above_and_a_save(
    lite_window_utf16: Any,
) -> None:
    """#3216 in the control's own units: re-anchored, saved, and read back right."""
    from quill.core.numbered_bookmarks import BookmarkSet

    text = f"{GRIN} intro\nthe marked sentence is here\nlast\n"
    win = lite_window_utf16(text, cursor=text.index("the marked"))
    win.cmd_set_bookmark()

    edited = f"{GRIN}{GRIN} a new line above\n" + text
    win.control.ChangeValue(edited)
    win.on_text_changed()

    records = win.reanchored_bookmarks().to_records()
    assert records[0]["position"] == edited.index("the marked")

    # A later session: the records come back and the jump lands on the sentence.
    win.bookmarks = BookmarkSet.from_records(records)
    win._bookmarks_need_reanchor = True  # noqa: SLF001
    win.control.SetInsertionPoint(0)
    win.cmd_next_bookmark()
    assert win.control.caret_index() == edited.index("the marked")
