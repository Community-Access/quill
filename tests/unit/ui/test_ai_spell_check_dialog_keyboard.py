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
