"""QUILL Lite's folds stay with their section after an edit (#3223).

Through the commands the keys are bound to. The engine has its own tests
(``tests/unit/core/test_fold_set.py``); what is pinned here is that the window
*uses* it -- that the state a listener hears on Ctrl+Shift+Right is the state
of the section they are on, not of whatever now sits at two remembered numbers.
"""

from __future__ import annotations

from typing import Any

DOC = "# One\nalpha\n\n# Two\nbeta\n\n# Three\ngamma\n"


def _edit(window: Any, text: str, cursor: int) -> None:
    """Change the document the way an edit does: new text, then the text hook."""
    window.control.ChangeValue(text)
    window.control.SetInsertionPoint(cursor)
    window.on_text_changed()


def test_a_folded_section_is_still_folded_after_typing_above_it(lite_window: Any) -> None:
    win = lite_window(DOC, cursor=DOC.index("beta"), name="notes.md")
    win.cmd_toggle_fold()
    assert win.announcements[-1] == 'Folded: 3 lines under "Two"'

    edited = "A paragraph typed at the top.\n\n" + DOC
    _edit(win, edited, 0)
    win.cmd_next_fold()  # One
    win.cmd_next_fold()  # Two
    assert win.announcements[-1] == '"Two", folded, 3 lines'

    # And the toggle still reaches it: this is an unfold, not a second fold.
    win.cmd_toggle_fold()
    assert win.announcements[-1] == 'Unfolded: "Two"'
    win.cmd_unfold_all()
    assert win.announcements[-1] == "Nothing is folded"


def test_deleting_a_section_does_not_fold_the_one_that_took_its_place(lite_window: Any) -> None:
    text = "# Aaa\nxxxx\n# Bbb\nyyyy\n# Ccc\nzzzz\n"
    win = lite_window(text, cursor=0, name="notes.md")
    win.cmd_toggle_fold()
    assert win.announcements[-1].startswith('Folded: 2 lines under "Aaa"')

    _edit(win, text[len("# Aaa\nxxxx\n") :], 0)
    win.cmd_next_fold()
    win.cmd_previous_fold()
    assert win.announcements[-1] == '"Bbb", expanded, 2 lines'
    win.cmd_unfold_all()
    assert win.announcements[-1] == "Nothing is folded"


def test_unfold_all_counts_only_folds_that_still_have_a_section(lite_window: Any) -> None:
    win = lite_window(DOC, cursor=DOC.index("beta"), name="notes.md")
    win.cmd_toggle_fold()
    _edit(win, DOC.replace("# Two\nbeta\n\n", ""), 0)
    win.cmd_unfold_all()
    assert win.announcements[-1] == "Nothing is folded"


def test_folding_finds_the_section_under_the_caret_after_an_emoji(
    lite_window_utf16: Any,
) -> None:
    text = "# One \U0001f600\U0001f600\U0001f600\nalpha\n# Two\nbeta\n"
    # The caret on the last character of "One"'s section: three emoji above it
    # put the control's position three past the index, inside "Two".
    win = lite_window_utf16(text, cursor=text.index("alpha") + 5, name="notes.md")
    win.cmd_toggle_fold()
    assert win.announcements[-1].startswith("Folded: 2 lines under")
    assert "One" in win.announcements[-1]


def test_next_fold_lands_on_the_heading_after_an_emoji(lite_window_utf16: Any) -> None:
    text = "\U0001f600 intro\n# One\nalpha\n# Two\nbeta\n"
    win = lite_window_utf16(text, cursor=0, name="notes.md")
    win.cmd_next_fold()
    assert win.control.caret_index() == text.index("# One")
    win.cmd_next_fold()
    assert win.control.caret_index() == text.index("# Two")
