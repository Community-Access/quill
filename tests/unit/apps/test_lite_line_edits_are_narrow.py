"""Line and comment commands write the lines they change and nothing else (#4713 row 4).

Every command in ``lite_window_lines`` used to select the whole document and
type a new one over it. That is one undo step, which was the point, but it is
also a rewrite of every line nobody asked to touch: Ctrl+Z put the caret at the
top of the file instead of back on the line, the view jumped, and the write
grew with the document rather than with the change.

What is pinned here is the *write*: what was selected and what was typed. Then
the same commands after an emoji, where the control's positions stop being the
text's indices (#3252) -- "the caret's line" used to drift towards the line
above, and that was the line that got deleted.
"""

from __future__ import annotations

from typing import Any

GRIN = "\U0001f600"


def _record_writes(win: Any) -> list[tuple[str, str]]:
    """``(text replaced, text written)`` for every write the command makes."""
    writes: list[tuple[str, str]] = []
    original = win.control.WriteText

    def write(value: str) -> None:
        writes.append((win.control.GetStringSelection(), value))
        original(value)

    win.control.WriteText = write
    return writes


def test_moving_a_line_writes_two_lines_not_the_document(lite_window: Any) -> None:
    text = "".join(f"line {n}\n" for n in range(200))
    win = lite_window(text, cursor=text.index("line 100"))
    writes = _record_writes(win)
    win.cmd_move_line_up()
    assert win.control.GetValue() == text.replace("line 99\nline 100\n", "line 100\nline 99\n")
    assert len(writes) == 1
    replaced, written = writes[0]
    assert len(replaced) < 40 and len(written) < 40


def test_undo_after_a_line_command_is_one_step_and_restores_the_text(lite_window: Any) -> None:
    text = "one\ntwo\nthree\n"
    win = lite_window(text, cursor=text.index("two"))
    win.cmd_delete_line()
    assert win.control.GetValue() == "one\nthree\n"
    win.control.Undo()
    assert win.control.GetValue() == text
    assert not win.control.CanUndo()


def test_commenting_lines_writes_only_the_markers(lite_window: Any) -> None:
    text = "import os\n\nvalue = 1\nother = 2\ntail = 3\n"
    win = lite_window(text, cursor=0, name="script.py")
    win.control.SetSelection(text.index("value"), text.index("tail") - 1)
    writes = _record_writes(win)
    win.cmd_toggle_line_comment()
    assert win.control.GetValue() == "import os\n\n# value = 1\n# other = 2\ntail = 3\n"
    assert writes == [("", "# "), ("", "# ")] or sorted(writes) == [("", "# "), ("", "# ")]
    assert win.announcements[-1] == "Commented 2 lines"
    assert win.control.GetStringSelection().rstrip("\n") == "# value = 1\n# other = 2"


def test_uncommenting_counts_the_lines_that_changed(lite_window: Any) -> None:
    """The old side was sliced by the new text's end, so the count ran short."""
    text = "# a = 1\n# b = 2\n# c = 3\nkeep = 4\n"
    win = lite_window(text, cursor=0, name="script.py")
    win.control.SetSelection(0, text.index("keep") - 1)
    win.cmd_toggle_line_comment()
    assert win.control.GetValue() == "a = 1\nb = 2\nc = 3\nkeep = 4\n"
    assert win.announcements[-1] == "Uncommented 3 lines"


# -- after an emoji ---------------------------------------------------------------


def test_delete_line_deletes_the_caret_line_after_emoji(lite_window_utf16: Any) -> None:
    text = f"{GRIN}{GRIN}{GRIN}{GRIN}\nkeep me\ndelete me\n"
    # The caret at the very start of "delete me": four emoji above it put the
    # raw position four past the index, but an index four short is "keep me".
    win = lite_window_utf16(text, cursor=text.index("delete me"))
    win.cmd_delete_line()
    assert win.control.GetValue() == f"{GRIN}{GRIN}{GRIN}{GRIN}\nkeep me\n"


def test_move_line_down_after_emoji_moves_that_line_and_keeps_the_caret_on_it(
    lite_window_utf16: Any,
) -> None:
    text = f"{GRIN} top\nalpha\nbeta\n"
    win = lite_window_utf16(text, cursor=text.index("alpha") + 2)
    win.cmd_move_line_down()
    after = f"{GRIN} top\nbeta\nalpha\n"
    assert win.control.GetValue() == after
    start = after.index("alpha")
    assert start <= win.control.caret_index() <= start + len("alpha")


def test_comment_toggle_after_emoji_marks_the_selected_line(lite_window_utf16: Any) -> None:
    text = f"note = '{GRIN}{GRIN}'\nvalue = 1\nother = 2\n"
    win = lite_window_utf16(text, cursor=text.index("value"), name="script.py")
    win.cmd_toggle_line_comment()
    assert win.control.GetValue() == f"note = '{GRIN}{GRIN}'\n# value = 1\nother = 2\n"
    assert win.control.selected_text().rstrip("\n") == "# value = 1"


def test_restoring_deleted_text_leaves_the_caret_after_all_of_it(
    lite_window_utf16: Any,
) -> None:
    text = f"party {GRIN}{GRIN}\nrest\n"
    win = lite_window_utf16(text, cursor=0)
    win.cmd_delete_line()
    assert win.control.GetValue() == "rest\n"
    win.cmd_restore_deletion()
    assert win.control.GetValue() == text
    assert win.control.caret_index() == len(f"party {GRIN}{GRIN}\n")
