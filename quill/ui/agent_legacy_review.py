"""Read-only native conversation looks for legacy Ask QUILL.

The embedded composer, fallback controls, tool broker and draft are never
hidden, rebuilt or submitted. This is a review, not a second task host.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
from quill.ui.agent_braille_panel import AgentBraillePanel
from quill.ui.agent_document_panel import AgentDocumentPanel
from quill.ui.agent_outline_panel import AgentOutlinePanel
from quill.ui.agent_views_host import ReaderDispatch, ViewPosition
from quill.ui.conversation_read_privacy import HELD, ReadReviewScope
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_modal_dialog,
)
from quill.ui.dpi import dip, dip_size
from quill.ui.surface_lifetime import destroy_event_matches

_REVIEW_LOOKS = ("Answer List", "Outline", "Document", "Braille-first")


class LegacyReviewViews:
    """One active subscriber, stable record wayfinding; no composer or runner."""

    def __init__(
        self,
        dialog: wx.Dialog,
        model: ConversationModel,
        sizer: wx.BoxSizer,
        close: wx.Button,
        announce: Callable[[str], None],
    ) -> None:
        self.dialog = dialog
        self.model = model
        self.sizer = sizer
        self._close_button = close
        self.announce = announce
        self.panels: dict[str, Any] = {}
        self._positions: dict[str, ViewPosition] = {}
        self._last_focus: dict[str, wx.Window] = {}
        self._dispatch = ReaderDispatch(model)
        self._detach: Callable[[], None] | None = None
        self.active_look = ""
        self.active: Any = None

    def _remember_focus(self, event: Any, look: str, control: wx.Window) -> None:
        self._last_focus[look] = control
        event.Skip()

    def _make_panel(self, look: str) -> Any:
        common = dict(composer=lambda: None, announce=self.announce)
        if look == "Answer List":
            panel = AgentAnswerListPanel(
                self.dialog,
                self.model,
                sessions=lambda: (self.model,),
                open_session=lambda _identity: None,
                review_only_exit=self._close_button.SetFocus,
                **common,
            )
            controls = (panel.messages, panel.review)
        elif look == "Outline":
            panel = AgentOutlinePanel(self.dialog, self.model, **common)
            panel.tree.SetHelpText(
                "Turns, categories and records. Left and Right expand and collapse. "
                "Enter or Alt F2 reviews the selected record. Q finds the next waiting "
                "question. This is a read-only review; Tab moves to the other review controls."
            )
            controls = (panel.tree,)
        elif look == "Document":
            panel = AgentDocumentPanel(self.dialog, self.model, **common)
            panel.text.SetHelpText(
                "Read-only live Markdown conversation. H and Shift H move by headings. "
                "Alt F2 opens plain text; Enter opens formatted review. Arrow or select "
                "text. Tab moves to the other review controls; Escape closes the review."
            )
            controls = (panel.text,)
        elif look == "Braille-first":
            panel = AgentBraillePanel(self.dialog, self.model, **common)
            panel.rows.SetHelpText(
                "Compact whole-word rows. Enter or Alt F2 reads the full original message. "
                "Tab moves to the other review controls. Close to return to Ask QUILL."
            )
            controls = (panel.rows, panel.status)
        else:
            raise ValueError("Unknown read-only look")
        self._last_focus[look] = controls[0]
        for control in controls:
            control.Bind(
                wx.EVT_SET_FOCUS,
                lambda event, target=control: self._remember_focus(event, look, target),
            )
        self.panels[look] = panel
        # New panels are created after Close. Keep the native Tab order
        # in the same order as the visual sizer when they are shown.
        panel.MoveBeforeInTabOrder(self._close_button)
        self.sizer.Insert(1, panel, 1, wx.EXPAND | wx.ALL, dip(self.dialog, 8))
        self.sizer.Show(panel, False)
        return panel

    def use(self, look: str) -> None:
        if not self._dispatch.active or look not in _REVIEW_LOOKS:
            return
        if look == self.active_look:
            self.active.focus_messages()
            return
        incoming = ViewPosition()
        if self.active is not None:
            incoming = self.active.capture(self._last_focus[self.active_look])
            if incoming.pane:
                self._positions[self.active_look] = incoming
        # Construct before detaching; a failed construction cannot hide the
        # active reader or detach its live model events.
        panel = self.panels.get(look)
        if panel is None:
            panel = self._make_panel(look)
        if not self._dispatch.active:
            # A transition can occur while native child controls are constructed.
            if panel:
                panel.Hide()
                self.sizer.Detach(panel)
                panel.Destroy()
            self.panels.pop(look, None)
            self._last_focus.pop(look, None)
            return
        if self.active is not None:
            self.sizer.Show(self.active, False)
        self.detach()
        self.active_look, self.active = look, panel
        self.sizer.Show(panel, True)
        guarded, self._detach = self._dispatch.subscribe(panel.on_model_event)
        guarded(ModelEvent(EventKind.APPENDED, tuple(r.id for r in self.model.records)))
        guarded(ModelEvent(EventKind.STATE_CHANGED))
        if not self._dispatch.active:
            return
        self.dialog.SetTitle(f"{look} Review")
        self.dialog.Layout()
        known = incoming.record_id in {record.id for record in self.model.records}
        remembered = self._positions.get(look)
        if remembered is not None and (not known or remembered.record_id == incoming.record_id):
            target = remembered
        elif known:
            target = ViewPosition(incoming.record_id, "messages")
        else:
            target = ViewPosition()
        if target.pane:
            panel.restore(target)
            if not self._dispatch.active:
                return
            # Native text focus may select all on MSW. Reapply the captured
            # review position after focus restoration, not on other panes.
            if look == "Answer List" and target.pane == "review":
                from quill.ui.agent_look_position import restore_text_range

                restore_text_range(panel.review, target.caret, target.selection)
        else:
            panel.focus_messages()

    def detach(self) -> None:
        if self._detach is not None:
            self._detach()
            self._detach = None

    def close(self) -> None:
        self._dispatch.close()
        self._detach = None


def show_legacy_answer_review(
    parent: wx.Window,
    model: ConversationModel,
    announce: Callable[[str], None],
) -> None:
    """Review this actual model, preserving the original UI on ordinary return."""
    scope = ReadReviewScope(parent)
    if scope.protected or not scope.valid:
        scope.close()
        announce(HELD)
        return
    launcher = wx.Window.FindFocus()
    # On MSW, returning focus to a text control can select its entire text.
    selection = launcher.GetSelection() if isinstance(launcher, wx.TextCtrl) else None
    dialog = wx.Dialog(
        parent,
        title="Answer List Review",
        style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
    )
    sizer = wx.BoxSizer(wx.VERTICAL)
    row = wx.BoxSizer(wx.HORIZONTAL)
    label = wx.StaticText(dialog, label="Review &look")
    look_choice = wx.Choice(dialog, choices=list(_REVIEW_LOOKS))
    set_accessible_name(look_choice, "Review look")
    look_choice.SetSelection(0)
    look_choice.SetHelpText(
        "Choose a read-only way to explore this conversation, then Apply Look. "
        "The original Ask QUILL draft, approval controls and session are unchanged."
    )
    apply = wx.Button(dialog, label="A&pply Look")
    apply.SetHelpText("Show the chosen read-only look in this review.")
    row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, dip(dialog, 8))
    row.Add(look_choice, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, dip(dialog, 8))
    row.Add(apply, 0, wx.ALIGN_CENTER_VERTICAL)
    sizer.Add(row, 0, wx.EXPAND | wx.ALL, dip(dialog, 8))
    close = wx.Button(dialog, wx.ID_CANCEL, label="Close")
    close.SetHelpText("Return to the original conversation without changing your draft.")
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer()
    buttons.Add(close, 0)
    sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(dialog, 8))
    dialog.SetSizer(sizer)
    dialog.SetSize(dip_size(dialog, 650, 500))
    bind_close_button(dialog, close, modeless=False)
    apply_modal_ids(dialog, escape_id=wx.ID_CANCEL)
    views = LegacyReviewViews(dialog, model, sizer, close, announce)
    apply.Bind(
        wx.EVT_BUTTON,
        lambda _event: views.use(look_choice.GetStringSelection()) if scope.check() else None,
    )

    def key_hook(event: Any) -> None:
        if not scope.check():
            return
        if event.ControlDown() and event.ShiftDown() and not event.AltDown():
            if event.GetKeyCode() == ord("L"):
                look_choice.SetFocus()
                return
        if event.AltDown() and not event.ControlDown() and not event.ShiftDown():
            if event.GetKeyCode() == wx.WXK_F2:
                views.active.accessible_view()
                return
            if event.GetKeyCode() == wx.WXK_F1:
                focus = wx.Window.FindFocus()
                announce(focus.GetHelpText() if focus else "Read-only conversation review.")
                return
        event.Skip()

    def retire() -> None:
        views.close()
        # These are ordinary native child panels, not the legacy Ask WebView.
        # Retire all of them, including hidden old looks, before ending the modal.
        for panel in tuple(views.panels.values()):
            if panel:
                panel.Hide()
                sizer.Detach(panel)
                panel.Destroy()
        views.panels.clear()
        views._positions.clear()
        views._last_focus.clear()
        views.active = None
        if dialog:
            apply.Disable()
            look_choice.Disable()
            if dialog.IsModal():
                dialog.EndModal(wx.ID_CANCEL)
            else:
                dialog.Hide()

    dialog_id = dialog.GetId()

    def destroyed(event: Any) -> None:
        if destroy_event_matches(event, dialog, dialog_id):
            views.close()
        event.Skip()

    dialog.Bind(wx.EVT_CHAR_HOOK, key_hook)
    dialog.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
    completed = False
    try:
        scope.bind_native(dialog, retire)
        if scope.check():
            views.use(_REVIEW_LOOKS[0])
            if scope.check():
                show_modal_dialog(dialog, "Answer List Review")
        completed = scope.valid
    finally:
        scope.close()
        views.close()
        dialog.Destroy()
        if (
            completed
            and launcher
            and parent
            and launcher.IsShownOnScreen()
            and launcher.IsEnabled()
        ):
            launcher.SetFocus()
            if selection is not None and isinstance(launcher, wx.TextCtrl):
                launcher.SetSelection(*selection)
