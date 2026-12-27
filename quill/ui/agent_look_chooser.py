"""Accessible native Agent Look selector; no task or preference changes."""

from __future__ import annotations

import wx

from quill.core.ai.agent_look_preferences import (
    ANSWER_LIST,
    CLASSIC,
    TERMINAL,
    WORKBENCH,
    LookPreference,
)
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog


def choose_agent_look(
    window: wx.Window, current: LookPreference, *, look_key: bool
) -> LookPreference | None:
    options = (
        LookPreference(CLASSIC, current.tab_to_review),
        LookPreference(ANSWER_LIST, True),
        LookPreference(ANSWER_LIST, False),
        LookPreference(TERMINAL, current.tab_to_review),
        LookPreference(WORKBENCH, current.tab_to_review),
    )
    dialog = wx.SingleChoiceDialog(
        window,
        "Choose how to read and work in this conversation. Your conversation and draft stay."
        + (" Ctrl Shift L opens this chooser." if look_key else ""),
        "Agent Look",
        [
            "Classic",
            "Answer List: Tab to review; Enter opens formatted view",
            "Answer List: Enter to review; Tab to composer",
            "Terminal: read-only event lines and local prompt commands",
            "Workbench: sessions, messages, changes, and recorded problems",
        ],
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
