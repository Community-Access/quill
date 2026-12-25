"""After an emoji, a command still lands where it was aimed (#3195, #3252).

A Windows edit control counts positions in UTF-16 code units; Python counts
characters. They agree until the first emoji, which is one character and two
positions. Every command here read a caret from the control and used it as an
index into the text (or the other way round), so each emoji above the caret
moved the edit one character to the left of where it was asked for -- into the
neighbouring word, the neighbouring cell, or the middle of the emoji itself.

``lite_window_utf16`` is the same window over a control that counts as Windows
does and refuses a position between the two halves of a pair. One test a
command, grouped the way the tracker rows group them: abbreviations and
spelling-style actions first (#3195), then case changes, Enter in a list,
tables and the rest (#3252).
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core import transforms

GRIN = "\U0001f600"

# -- #3195: abbreviations, snippets, Delete ------------------------------------


def test_delete_removes_a_whole_emoji_not_half_of_it(lite_window_utf16: Any) -> None:
    win = lite_window_utf16(f"a{GRIN}b", cursor=1)
    win.cmd_delete()
    assert win.control.GetValue() == "ab"
    assert win.actions[-1][1] == "Deleted"


def test_delete_after_an_emoji_removes_one_ordinary_character(lite_window_utf16: Any) -> None:
    win = lite_window_utf16(f"{GRIN}abc", cursor=1)
    win.cmd_delete()
    assert win.control.GetValue() == f"{GRIN}bc"


def test_a_snippet_cursor_lands_at_its_placeholder_before_an_emoji(
    lite_window_utf16: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.abbreviations import AbbreviationLibrary

    library = AbbreviationLibrary(1, [])
    entry = library.add("sig", "Dear ${cursor}, thank you " + GRIN + GRIN)
    win = lite_window_utf16("", cursor=0)
    win.app.abbreviations = library
    monkeypatch.setattr("quill.apps.lite_dialogs.choose_from_rows", lambda *_a, **_k: entry.id)
    win.cmd_snippet_gallery()
    text = win.control.GetValue()
    assert text == "Dear , thank you " + GRIN + GRIN
    assert win.control.caret_index() == len("Dear ")


# -- #3252: case changes ---------------------------------------------------------


def test_a_case_change_takes_the_word_under_the_caret_after_an_emoji(
    lite_window_utf16: Any,
) -> None:
    text = f"{GRIN}{GRIN} alpha beta"
    win = lite_window_utf16(text, cursor=text.index("beta") + 1)
    win._apply_case(transforms.to_upper)  # noqa: SLF001
    assert win.control.GetValue() == f"{GRIN}{GRIN} alpha BETA"
    assert win.control.selected_text() == "BETA"


def test_a_case_change_of_a_selection_after_an_emoji(lite_window_utf16: Any) -> None:
    text = f"{GRIN} alpha beta"
    win = lite_window_utf16(text, cursor=0)
    start = win.control._native(text.index("alpha"))  # noqa: SLF001
    win.control.SetSelection(start, start + 5)
    win.cmd_upper_case()
    assert win.control.GetValue() == f"{GRIN} ALPHA beta"


# -- #3252: Enter in a list ------------------------------------------------------


def test_enter_in_a_list_continues_it_where_enter_was_pressed(
    lite_window_utf16: Any,
) -> None:
    text = f"{GRIN}{GRIN} notes\n- first item"
    win = lite_window_utf16(text, cursor=len(text), name="notes.md")
    win.app.settings.continue_lists_in_plain_text = True
    assert win._handle_list_return() is True  # noqa: SLF001
    assert win.control.GetValue() == text + "\n- "
    assert win.control.caret_index() == len(text) + 3


def test_enter_in_the_middle_of_a_list_item_splits_it_at_the_caret(
    lite_window_utf16: Any,
) -> None:
    text = f"- {GRIN} one two"
    win = lite_window_utf16(text, cursor=text.index("two"), name="notes.md")
    win.app.settings.continue_lists_in_plain_text = True
    assert win._handle_list_return() is True  # noqa: SLF001
    assert win.control.GetValue() == f"- {GRIN} one\n- two"


# -- #3252: headings and list markers --------------------------------------------


def test_demoting_a_heading_after_an_emoji_changes_that_heading(
    lite_window_utf16: Any,
) -> None:
    text = f"# Top {GRIN}{GRIN}{GRIN}\n\nbody\n\n## Second\nmore\n"
    caret = text.index("## Second") + 1
    win = lite_window_utf16(text, cursor=caret, name="notes.md")
    win.cmd_demote_heading()
    assert win.control.GetValue() == text.replace("## Second", "### Second")
    assert win.announcements[-1] == "Heading 3"
    # One hash went in ahead of the caret, and the caret kept its place in the line.
    assert win.control.caret_index() == caret + 1


def test_a_list_marker_goes_on_the_selected_line_and_only_that_line_is_written(
    lite_window_utf16: Any,
) -> None:
    text = f"{GRIN} title\nalpha\nbeta\n"
    win = lite_window_utf16(text, cursor=text.index("alpha"), name="notes.md")
    writes: list[str] = []
    original = win.control.WriteText
    win.control.WriteText = lambda value: (writes.append(value), original(value))[1]
    win.cmd_cycle_list_style()
    lines = win.control.GetValue().split("\n")
    assert lines[0] == f"{GRIN} title"
    assert lines[1].endswith("alpha") and lines[1] != "alpha"
    assert lines[2] == "beta"
    # The marker, not the document (#4713 row 4).
    assert writes == [lines[1].removesuffix("alpha")]


# -- #3252: tables ---------------------------------------------------------------

TABLE = f"{GRIN}{GRIN} people\n\n| Name | Age |\n| --- | --- |\n| Ada | 36 |\n| Bob | 41 |\n"


def test_a_table_move_lands_in_the_cell_after_an_emoji(lite_window_utf16: Any) -> None:
    win = lite_window_utf16(TABLE, cursor=TABLE.index("Ada"), name="people.md")
    win.cmd_table_next_cell()
    assert win.control.caret_index() == TABLE.index("36")


def test_tab_in_a_table_moves_by_cell_after_an_emoji(lite_window_utf16: Any) -> None:
    win = lite_window_utf16(TABLE, cursor=TABLE.index("Ada"), name="people.md")
    assert win._table_tab(backwards=False) is True  # noqa: SLF001
    assert win.control.caret_index() == TABLE.index("36")


def test_a_table_edit_after_an_emoji_changes_the_table_and_nothing_above_it(
    lite_window_utf16: Any,
) -> None:
    win = lite_window_utf16(TABLE, cursor=TABLE.index("Ada"), name="people.md")
    win.cmd_table_delete_row()
    after = win.control.GetValue()
    assert after.startswith(f"{GRIN}{GRIN} people\n\n| Name | Age |\n")
    assert "Ada" not in after
    assert "| Bob | 41 |" in after
