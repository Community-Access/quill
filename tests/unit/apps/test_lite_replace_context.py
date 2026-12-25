r"""Replace acts on the match the search found, where it stands (#3218).

Single Replace used to ask ``pattern.fullmatch(selected_text)``: is the
selection, taken out of the document, a match? Two things go wrong at once.
The text around the match is gone, so a lookbehind, a word boundary or a line
anchor is judged against the edges of the selection -- a match the search had
just found could fail its own Replace, and a selection that is *not* a match in
its place could pass. And the groups are gone, so ``\1`` went into the document
as a backslash and a one, while Replace All (which does expand them) turned the
same dialog into a different answer.

The emoji tests are the same seam from the other side (#3195): the control
counts an emoji as two positions, so a match after one was selected a character
to the left of itself and replaced there.
"""

from __future__ import annotations

from typing import Any


def _options(needle: str, **kwargs: object) -> dict[str, object]:
    base: dict[str, object] = {
        "needle": needle,
        "match_case": False,
        "whole_word": False,
        "mode": "normal",
        "replacement": "",
    }
    base.update(kwargs)
    return base


def test_single_replace_expands_the_groups_of_the_match_it_is_on(lite_window: Any) -> None:
    win = lite_window("Smith, John\nJones, Mary\n")
    options = _options(r"(\w+), (\w+)", mode="regex", replacement=r"\2 \1")
    assert win._do_find(options, False)  # noqa: SLF001
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == "John Smith\nJones, Mary\n"
    # ... and it has moved on to the next match, with its own groups waiting.
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == "John Smith\nMary Jones\n"


def test_a_match_that_depends_on_the_text_before_it_is_still_replaced(lite_window: Any) -> None:
    win = lite_window("Mr Smith met Smith")
    options = _options(r"(?<=Mr )Smith", mode="regex", replacement="Jones")
    assert win._do_find(options, False)  # noqa: SLF001
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == "Mr Jones met Smith"


def test_a_selection_that_is_not_a_match_in_its_place_is_left_alone(lite_window: Any) -> None:
    """``cat`` inside ``concatenate`` is not the whole word, whatever is selected."""
    win = lite_window("concatenate the cat")
    win.control.SetSelection(3, 6)
    assert win.control.GetStringSelection() == "cat"
    win._do_replace(_options("cat", whole_word=True, replacement="dog"))  # noqa: SLF001
    # The selection was not replaced; the search moved to the real match.
    assert win.control.GetValue() == "concatenate the cat"
    assert win.control.GetSelection() == (16, 19)


def test_a_line_anchor_is_judged_against_the_line_not_the_selection(lite_window: Any) -> None:
    win = lite_window("total: 5 total")
    win.control.SetSelection(9, 14)  # the second "total", which does not start the text
    win._do_replace(_options(r"^total", mode="regex", replacement="sum"))  # noqa: SLF001
    assert win.control.GetValue() == "total: 5 total"


def test_a_replacement_naming_a_missing_group_changes_nothing_and_says_so(
    lite_window: Any,
) -> None:
    win = lite_window("ab ab")
    options = _options(r"(a)b", mode="regex", replacement=r"\3")
    assert win._do_find(options, False)  # noqa: SLF001
    selection = win.control.GetSelection()
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == "ab ab"
    assert win.control.GetSelection() == selection  # it did not move on as if it had worked
    assert win.announcements[-1].startswith("Nothing replaced:")
    assert win.modified is False


def test_outside_regex_mode_a_backslash_in_the_replacement_is_a_backslash(
    lite_window: Any,
) -> None:
    win = lite_window("old path")
    options = _options("old", replacement=r"C:\new\1")
    assert win._do_find(options, False)  # noqa: SLF001
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == r"C:\new\1 path"


def test_replace_all_in_rich_text_gives_each_match_its_own_groups(lite_window: Any) -> None:
    win = lite_window("a1 b2", mode="rich")
    import wx

    from quill.apps import lite_window_find

    original = lite_window_find.show_message_box
    lite_window_find.show_message_box = lambda *_a, **_k: wx.YES
    try:
        win._do_replace_all(  # noqa: SLF001
            _options(r"([a-z])(\d)", mode="regex", replacement=r"\2\1")
        )
    finally:
        lite_window_find.show_message_box = original
    assert win.control.GetValue() == "1a 2b"


# -- after an emoji: the control's positions are not the text's indices ---------


def test_find_selects_the_match_itself_after_an_emoji(lite_window_utf16: Any) -> None:
    win = lite_window_utf16("\U0001f600 and \U0001f389 then target here")
    assert win._do_find(_options("target"), False)  # noqa: SLF001
    assert win.control.selected_text() == "target"


def test_find_next_carries_on_from_the_match_not_from_before_it(lite_window_utf16: Any) -> None:
    win = lite_window_utf16("\U0001f600\U0001f600 aa aa aa")
    options = _options("aa")
    seen = []
    for _ in range(3):
        assert win._do_find(options, False)  # noqa: SLF001
        seen.append(win.control.GetSelection())
    assert len(set(seen)) == 3  # three different matches, none visited twice


def test_replace_after_an_emoji_writes_over_the_match_and_nothing_else(
    lite_window_utf16: Any,
) -> None:
    win = lite_window_utf16("\U0001f600 colour, \U0001f600 colour")
    options = _options("colour", replacement="color")
    assert win._do_find(options, False)  # noqa: SLF001
    win._do_replace(options)  # noqa: SLF001
    win._do_replace(options)  # noqa: SLF001
    assert win.control.GetValue() == "\U0001f600 color, \U0001f600 color"


def test_replace_all_in_rich_text_after_an_emoji(lite_window_utf16: Any, monkeypatch: Any) -> None:
    import wx

    from quill.apps import lite_window_find

    monkeypatch.setattr(lite_window_find, "show_message_box", lambda *_a, **_k: wx.YES)
    win = lite_window_utf16("\U0001f600 colour \U0001f600 colour", mode="rich")
    win._do_replace_all(_options("colour", replacement="color"))  # noqa: SLF001
    assert win.control.GetValue() == "\U0001f600 color \U0001f600 color"
