"""Native read-only Answer List for legacy Ask QUILL's embedded composer.

The original WebView (including its textarea), fallback controls, tool broker
and draft are never hidden, rebuilt or submitted. This is a deliberate review
window, not a second live composer or an unsupported full look switch.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size


def show_legacy_answer_review(
    parent: wx.Window,
    model: ConversationModel,
    announce: Callable[[str], None],
) -> None:
    """Review this actual model, preserving the original UI on return."""
    launcher = wx.Window.FindFocus()
    # On MSW, returning focus to a text control can select its entire text.
    selection = launcher.GetSelection() if isinstance(launcher, wx.TextCtrl) else None
    dialog = wx.Dialog(
        parent, title="Answer List Review", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
    )
    sizer = wx.BoxSizer(wx.VERTICAL)
    close = wx.Button(dialog, wx.ID_CANCEL, label="Close")
    close.SetHelpText("Return to the original conversation without changing your draft.")
    panel = AgentAnswerListPanel(
        dialog,
        model,
        composer=lambda: None,
        announce=announce,
        sessions=lambda: (model,),
        open_session=lambda _identity: None,
        review_only_exit=close.SetFocus,
    )
    sizer.Add(panel, 1, wx.EXPAND | wx.ALL, 8)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer()
    buttons.Add(close, 0)
    sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
    dialog.SetSizer(sizer)
    dialog.SetSize(dip_size(dialog, 650, 500))
    bind_close_button(dialog, close, modeless=False)
    apply_modal_ids(dialog, escape_id=wx.ID_CANCEL)

    def key_hook(event: Any) -> None:
        if event.AltDown() and not event.ControlDown() and not event.ShiftDown():
            if event.GetKeyCode() == wx.WXK_F2:
                panel.accessible_view()
                return
            if event.GetKeyCode() == wx.WXK_F1:
                focus = wx.Window.FindFocus()
                announce(focus.GetHelpText() if focus else "Read-only Answer List Review.")
                return
        event.Skip()

    dialog.Bind(wx.EVT_CHAR_HOOK, key_hook)
    detach = model.subscribe(panel.on_model_event)
    try:
        panel.on_model_event(ModelEvent(EventKind.STATE_CHANGED))
        panel.focus_messages()
        show_modal_dialog(dialog, "Answer List Review")
    finally:
        detach()
        dialog.Destroy()
        if launcher and parent and launcher.IsShownOnScreen():
            launcher.SetFocus()
            if selection is not None and isinstance(launcher, wx.TextCtrl):
                launcher.SetSelection(*selection)
