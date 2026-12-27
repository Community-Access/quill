"""Accessible native Agent Look selector; no task or preference changes."""

from __future__ import annotations

import wx

from quill.core.ai.agent_look_preferences import (
    ANSWER_LIST,
    BRAILLE_FIRST,
    CHANGES,
    CLASSIC,
    DOCUMENT,
    GUIDED,
    OUTLINE,
    TERMINAL,
    WORKBENCH,
    LookPreference,
)
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog


def look_choices(
    current: LookPreference, *, guided_available: bool = False
) -> tuple[tuple[LookPreference, str], ...]:
    tab = current.tab_to_review
    choices = (
        (LookPreference(CLASSIC, tab), "Classic"),
        (
            LookPreference(ANSWER_LIST, True),
            "Answer List: Tab to review; Enter opens formatted view",
        ),
        (LookPreference(ANSWER_LIST, False), "Answer List: Enter to review; Tab to composer"),
        (
            LookPreference(TERMINAL, tab),
            "Terminal: read-only event lines and local prompt commands",
        ),
        (
            LookPreference(WORKBENCH, tab),
            "Workbench: sessions, messages, changes, and recorded problems",
        ),
        (LookPreference(OUTLINE, tab), "Outline: grouped conversation records"),
        (LookPreference(DOCUMENT, tab), "Document: heading-oriented conversation reading"),
        (LookPreference(CHANGES, tab), "Changes: read-only file and hunk review"),
        (LookPreference(BRAILLE_FIRST, tab), "Braille-first: compact text reader"),
    )
    if guided_available:
        choices += (
            (LookPreference(GUIDED, tab), "Guided: plain answers and supervised approvals"),
        )
    return choices


def choose_agent_look(
    window: wx.Window,
    current: LookPreference,
    *,
    look_key: bool,
    guided_available: bool = False,
) -> LookPreference | None:
    choices = look_choices(current, guided_available=guided_available)
    options = tuple(option for option, _ in choices)
    dialog = wx.SingleChoiceDialog(
        window,
        "Choose how to read and work in this conversation. Your conversation and draft stay."
        + (" Ctrl Shift L opens this chooser." if look_key else ""),
        "Agent Look",
        [label for _, label in choices],
    )
    dialog.SetHelpText(
        "Arrow to one look, then press Enter to use it. Escape keeps the current look."
    )
    dialog.SetSelection(next((i for i, option in enumerate(options) if option == current), 0))
    apply_modal_ids(
        dialog,
        affirmative_id=wx.ID_OK,
        affirmative_label="Choose look",
        cancel_id=wx.ID_CANCEL,
        cancel_label="Cancel",
    )
    try:
        if show_modal_dialog(dialog, "Agent Look") != wx.ID_OK:
            return None
        selected = dialog.GetSelection()
        return options[selected] if 0 <= selected < len(options) else None
    finally:
        dialog.Destroy()
