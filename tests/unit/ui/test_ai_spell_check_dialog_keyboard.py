"""Keyboard behaviour of the AI spell check dialogs (#3547, #2675)."""

from __future__ import annotations

import pytest

from quill.core.ai.spell_check import SpellCorrection
from quill.ui.ai_spell_check_dialog import (
    AISpellCheckInteractiveDialog,
    select_error_in_editor,
)
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.selection: tuple[int, int] | None = None

    def GetValue(self) -> str:  # noqa: N802 - wx shape
        return self.text

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802 - wx shape
        self.selection = (start, end)


def _press(button) -> None:
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


@pytest.fixture
def interactive():
    shared_wx_app()
    editor = _Editor("Intro.\n\nTeh first paragraph has a mispeled word.")
    spoken: list[str] = []
    dialog = AISpellCheckInteractiveDialog(
        None,
        ["Intro.", "Teh first paragraph has a mispeled word."],
        connection=object(),
        api_key="k",
        show_modal_dialog=lambda *_a, **_k: 0,
        apply_to_document=lambda _c: None,
        jump_to_error=lambda para, corr: select_error_in_editor(editor, para, corr),
        announce=spoken.append,
    )
    dialog._current_para = 1
    dialog._on_paragraph_done(
        1,
        [
            SpellCorrection("Teh", "The", "Teh first"),
            SpellCorrection("mispeled", "misspelled", "a mispeled word"),
        ],
    )
    yield dialog, editor, spoken
    dialog.dialog.Destroy()


def test_jump_to_error_button_selects_the_chosen_error_in_the_document(interactive) -> None:
    dialog, editor, spoken = interactive
    dialog._list.Select(1)
    _press(dialog._jump_btn)
    start = editor.text.index("mispeled")
    assert editor.selection == (start, start + len("mispeled"))
    assert spoken == ["mispeled selected in the document."]
    assert dialog._list.GetFirstSelected() == 1


def test_jump_to_error_with_nothing_selected_leaves_the_document_alone(interactive) -> None:
    dialog, editor, spoken = interactive
    dialog._list.Select(0, on=False)
    _press(dialog._jump_btn)
    assert editor.selection is None
    assert spoken == ["Select an error in the list first."]


def _state(lst, row: int) -> tuple[bool, bool]:
    return (
        bool(lst.GetItemState(row, wx.LIST_STATE_SELECTED)),
        bool(lst.GetItemState(row, wx.LIST_STATE_FOCUSED)),
    )


@pytest.fixture
def review():
    from quill.ui.ai_spell_check_dialog import AISpellCheckDialog

    shared_wx_app()
    corrections = [
        SpellCorrection("Teh", "The", "Teh cat"),
        SpellCorrection("adn", "and", "cat adn dog"),
        SpellCorrection("Teh", "The", "Teh dog"),
    ]
    dialog = AISpellCheckDialog(None, "Teh cat adn dog. Teh dog.", corrections, lambda *a: 0)
    yield dialog
    dialog.dialog.Destroy()


def test_first_render_selects_and_focuses_the_first_row(review) -> None:
    assert _state(review._list, 0) == (True, True)


def test_accept_moves_selection_and_focus_to_the_next_row(review) -> None:
    review._list.Select(0)
    _press(review._accept_btn)
    assert review._list.GetItemCount() == 3
    assert _state(review._list, 1) == (True, True)
    assert review._list.GetItemText(0, 1) == "Teh [Accepted]"
    assert review._override.GetValue() == "and"


def test_skip_on_the_last_row_keeps_it_selected_and_focused(review) -> None:
    review._list.Select(2)
    _press(review._skip_btn)
    assert _state(review._list, 2) == (True, True)
    assert review._list.GetItemText(2, 1) == "Teh [Skipped]"


@pytest.mark.parametrize("button", ["_accept_all_like", "_skip_all_like", "_accept_all_btn"])
def test_bulk_actions_keep_the_current_row(review, button) -> None:
    review._list.Select(1)
    _press(getattr(review, button))
    assert _state(review._list, 1) == (True, True)


def test_interactive_skip_keeps_a_row_focused_and_says_when_none_remain(interactive) -> None:
    dialog, _editor, spoken = interactive
    dialog._list.Select(1)
    _press(dialog._skip_btn)
    assert dialog._list.GetItemCount() == 1
    assert _state(dialog._list, 0) == (True, True)
    _press(dialog._accept_btn)
    assert dialog._list.GetItemCount() == 0
    assert spoken[-1].startswith("All issues in this paragraph handled.")
