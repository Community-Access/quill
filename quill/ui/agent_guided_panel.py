"""Guided plain answer reader, not a new approval or undo implementation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai import agent_release_scope
from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_compact_views import GuidedAnswer, guided_answer
from quill.core.ai.conversation_model import (
    ConversationModel,
    ModelEvent,
    RecordState,
    SessionState,
)
from quill.core.ai.guided_turn_review import guided_turn_review
from quill.ui.agent_look_position import restore_text_range, text_chars
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, ViewPosition, agent_window_is_live
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dpi import dip
from quill.ui.read_only_text import add_reading_field, reading_field


class AgentGuidedPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._shown: GuidedAnswer | None = None
        self._shown_session = ""
        self._reviewing = False
        self._restore_review: Callable[[str, Callable[[], bool]], None] | None = None
        self._restore_available: Callable[[ConversationModel, str, str], bool] | None = None
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.caption = wx.StaticText(self, label="No answer yet.")
        sizer.Add(self.caption, 0, wx.ALL, dip(self, 8))
        self.answer = reading_field(self, "", name="Answer", min_lines=10, min_chars=60)
        self.reading_control = self.answer
        self.answer.SetHelpText(
            "Read the answer in plain words. Alt F2 reads the original answer. "
            "Tab moves to What happened; Escape returns to the instruction prompt. "
            "A new answer does not move your reading position."
        )
        add_reading_field(sizer, self.answer, border=dip(self, 8))
        self.outcome_button = wx.Button(self, label="What happened?")
        self.outcome_button.SetHelpText(
            "Opens a read-only review of the recorded turn for the shown answer. "
            "Reads what was asked, what the task recorded, and review decisions. "
            "This does not ask the AI a new question, change files or undo anything. "
            "Tab moves to Ask something else."
        )
        self.outcome_button.Bind(wx.EVT_BUTTON, lambda _event: self.what_happened())
        self.outcome_button.Bind(wx.EVT_KILL_FOCUS, self._blur)
        sizer.Add(self.outcome_button, 0, wx.ALL, dip(self, 8))
        self.restore_button = wx.Button(self, label="Review restore readiness (read-onl&y)")
        self.restore_button.SetHelpText(
            "Alt Y checks the shown project's recorded changes and earlier file copies. "
            "This is a read-only review, not Undo. It is available only for a settled "
            "answer with complete recorded evidence. Nothing is changed or sent."
        )
        self.restore_button.Bind(wx.EVT_BUTTON, lambda _event: self.review_restore())
        self.restore_button.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self.restore_button.Disable()
        sizer.Add(self.restore_button, 0, wx.ALL, dip(self, 8))
        self.restore_button.Show(
            agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE)
        )
        self.ask_button = wx.Button(self, label="Ask something else")
        self.ask_button.SetHelpText(
            "Returns to this conversation's instruction or message box when it is "
            "idle. Keeps any unsent draft and its selection, and does not send anything."
        )
        self.ask_button.Bind(wx.EVT_BUTTON, lambda _event: self.ask_something_else())
        self.ask_button.Bind(wx.EVT_KILL_FOCUS, self._blur)
        sizer.Add(self.ask_button, 0, wx.ALL, dip(self, 8))
        self.SetSizer(sizer)
        self.Bind(wx.EVT_SHOW, self._shown_event)
        self.answer.Bind(wx.EVT_KILL_FOCUS, self._blur)
        for control in (self.answer, self.outcome_button, self.ask_button):
            control.Bind(wx.EVT_SET_FOCUS, self._blur)
        self.answer.Bind(wx.EVT_CHAR_HOOK, self._key)

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._shown = None
        self._shown_session = ""
        self.answer.ChangeValue("")
        self._refresh()

    def _display(self, answer: GuidedAnswer | None) -> None:
        if self._shown != answer:
            self._shown = answer
            self._shown_session = self._model.session.id if answer is not None else ""
            self.answer.ChangeValue(answer.plain_text if answer is not None else "")
            self.answer.SetInsertionPoint(0)

    def _refresh(self) -> None:
        answer = guided_answer(self._model)
        if not (
            self.answer.HasFocus()
            or self.outcome_button.HasFocus()
            or self.restore_button.HasFocus()
            or self.ask_button.HasFocus()
            or self._reviewing
        ):
            self._display(answer)
        caption = "Answer" if self._shown is not None else "No answer yet."
        if answer is not None and answer != self._shown:
            caption = "New answer available when you leave this reader."
        if caption != self.caption.GetLabel():
            self.caption.SetLabel(caption)
        self._refresh_restore_button()

    def on_model_event(self, event: ModelEvent) -> None:
        self._refresh()

    def _shown_event(self, event: Any) -> None:
        if event.IsShown():
            wx.CallAfter(self._after_blur)
        event.Skip()

    def _blur(self, event: Any) -> None:
        wx.CallAfter(self._after_blur)
        event.Skip()

    def _after_blur(self) -> None:
        if self and self.IsShownOnScreen():
            self._refresh()

    def focus_messages(self) -> None:
        self._refresh()
        self.answer.SetFocus()

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus not in (self.answer, self.outcome_button, self.restore_button, self.ask_button):
            return ViewPosition()
        start, end = self.answer.GetSelection()
        return ViewPosition(
            self._shown.record_id if self._shown else "",
            (
                "guided_outcome"
                if focus is self.outcome_button
                else "guided_restore"
                if focus is self.restore_button
                else "guided_ask"
                if focus is self.ask_button
                else "guided"
            ),
            text_chars(self.answer, self.answer.GetInsertionPoint()),
            (text_chars(self.answer, start), text_chars(self.answer, end)),
        )

    def restore(self, position: ViewPosition) -> None:
        if not position.pane:
            return
        try:
            answer = (
                guided_answer(self._model, record_id=position.record_id)
                if position.record_id
                else None
            )
        except KeyError:
            answer = None
        self._display(answer or guided_answer(self._model))
        self.answer.SetFocus()
        self._refresh_restore_button()
        if answer is not None and position.pane in (
            "guided",
            "guided_outcome",
            "guided_restore",
            "guided_ask",
        ):
            restore_text_range(self.answer, position.caret, position.selection)
        if position.pane == "guided_outcome":
            self.outcome_button.SetFocus()
        elif position.pane == "guided_restore" and self.restore_button.IsEnabled():
            self.restore_button.SetFocus()
        elif position.pane == "guided_ask":
            self.ask_button.SetFocus()

    def accessible_view(self) -> None:
        if self._shown is None:
            self._announce("No answer yet.")
            return
        model = self._model
        selection = self.answer.GetSelection()
        self._reviewing = True
        try:
            completed = read_message_as_text(self, chat_message_for(model, self._shown.record_id))
        finally:
            self._reviewing = False
        if completed and self and self._model is model:
            self.answer.SetSelection(*selection)
            self.answer.SetFocus()

    def what_happened(self) -> None:
        """Review only the exact displayed answer's recorded turn."""
        from quill.ui.agent_presenting_output import presenting

        parent = wx.GetTopLevelParent(self)
        model = self._model
        if presenting(parent) or not isinstance(model, ConversationModel):
            self._announce("Exit Presenting before reviewing a recorded turn.")
            return
        if self._reviewing or not self.IsShownOnScreen() or self._shown is None:
            self._announce("No answer is available for this review.")
            return
        review = guided_turn_review(
            model, session_id=self._shown_session, record_id=self._shown.record_id
        )
        if review is None:
            self._announce("That answer no longer belongs to this conversation.")
            return
        selection = self.answer.GetSelection()
        self._reviewing = True
        try:
            completed = read_message_as_text(self, ChatMessage(1, 1, "What happened?", review.text))
        finally:
            self._reviewing = False
        # A background append cannot replace the answer or steal its caret.
        # Restore only if this same model and selected record still own it.
        if (
            completed
            and self
            and self._model is model
            and model.session.id == review.session_id
            and self._shown is not None
            and self._shown.record_id == review.record_id
            and self.outcome_button.IsShownOnScreen()
            and parent.IsActive()
        ):
            self.answer.SetSelection(*selection)
            self.outcome_button.SetFocus()

    def install_restore_review(
        self,
        review: Callable[[str, Callable[[], bool]], None],
        available: Callable[[ConversationModel, str, str], bool],
    ) -> None:
        """Only the actual project host installs the existing read-only route."""
        if not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE):
            return
        self._restore_review = review
        self._restore_available = available
        self._refresh_restore_button()

    def _restore_selection_current(
        self, model: ConversationModel, session_id: str, identity: str
    ) -> bool:
        from quill.ui.agent_presenting_output import presenting

        parent = wx.GetTopLevelParent(self)
        views = getattr(parent, "_views", None)
        runtime = getattr(parent, "_runtime_owner", None)
        runtime_key = getattr(parent, "_runtime_key", "")
        pending = getattr(getattr(parent, "pending", None), "waiting", None)
        if (
            not agent_window_is_live(parent, views)
            or not parent.IsActive()
            or not self.IsShownOnScreen()
            or presenting(parent)
            or self._reviewing
            or self._model is not model
            or getattr(parent, "_model", None) is not model
            or getattr(views, "window", None) is not parent
            or getattr(views, "model", None) is not model
            or getattr(views, "active_panel", None) is not self
            or LIVE_AGENT_VIEWS.get(session_id) is not views
            or runtime is None
            or not runtime.host.owns_registered_model(runtime_key, model)
            or model.session.id != session_id
            or self._shown is None
            or self._shown.record_id != identity
            or self._shown_session != session_id
            or getattr(parent, "_running", False)
            or getattr(parent, "_busy", False)
            or getattr(parent, "_held", None)
            or getattr(parent, "_plan_review_waiting", lambda: False)()
            or (callable(pending) and pending())
            or model.session.state
            not in (SessionState.IDLE, SessionState.DONE, SessionState.STOPPED)
            or any(record.state is RecordState.PENDING for record in model.records)
            or any(
                isinstance(dialog, wx.Dialog) and dialog.IsModal()
                for dialog in wx.GetTopLevelWindows()
            )
        ):
            return False
        return self._restore_available is not None and self._restore_available(
            model, session_id, identity
        )

    def _refresh_restore_button(self) -> None:
        # Stable, disabled for ordinary conversations and unavailable evidence.
        shown = self._shown
        available = (
            agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE)
            and self._restore_review is not None
            and shown is not None
            and self._restore_selection_current(self._model, self._shown_session, shown.record_id)
        )
        self.restore_button.Enable(available)

    def review_restore(self) -> None:
        """Review the exact displayed settled project answer through its existing host."""
        model, session, shown = self._model, self._shown_session, self._shown
        review = self._restore_review
        if (
            not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE)
            or review is None
            or shown is None
            or not self._restore_selection_current(model, session, shown.record_id)
        ):
            self._announce("Restore readiness is not available for this answer.")
            return
        identity = shown.record_id

        def still_selected() -> bool:
            return (
                bool(self)
                and self._restore_review is review
                and self._restore_selection_current(model, session, identity)
            )

        # The existing project worker checks the exact model/evidence/project
        # snapshot, selected record and current file hashes again before showing.
        review(identity, still_selected)

    def ask_something_else(self) -> None:
        """An explicit request to focus the same idle host's existing composer."""
        from quill.ui.agent_presenting_output import presenting

        parent = wx.GetTopLevelParent(self)
        views = getattr(parent, "_views", None)
        model = self._model
        owner_model = getattr(parent, "_model", None)
        if owner_model is None:
            owner_model = getattr(getattr(parent, "_conversation", None), "model", None)
        if (
            not parent
            or not parent.IsActive()
            or not self.IsShownOnScreen()
            or not isinstance(model, ConversationModel)
            or presenting(parent)
            or owner_model is not model
            or getattr(views, "window", None) is not parent
            or getattr(views, "model", None) is not model
            or getattr(views, "active_panel", None) is not self
            or getattr(views, "_closed", True)
            or (self._shown_session and self._shown_session != model.session.id)
        ):
            self._announce("This conversation's instruction is not available here.")
            return
        review = getattr(parent, "_plan_review_waiting", lambda: False)
        if (
            self._reviewing
            or getattr(parent, "_running", False)
            or getattr(parent, "_busy", False)
            or getattr(parent, "_held", None)
            or review()
            or model.session.state
            not in (SessionState.IDLE, SessionState.DONE, SessionState.STOPPED)
            or any(record.state is RecordState.PENDING for record in model.records)
            or any(
                isinstance(dialog, wx.Dialog) and dialog.IsModal()
                for dialog in wx.GetTopLevelWindows()
            )
        ):
            self._announce("Finish or settle the current turn before asking something else.")
            return

        composer = self._composer()
        focus = wx.Window.FindFocus()
        if (
            composer is None
            or not any(
                composer is target
                for target in (
                    getattr(parent, "instruction", None),
                    getattr(parent, "_message", None),
                )
            )
            or wx.GetTopLevelParent(composer) is not parent
            or not composer.IsShownOnScreen()
            or not composer.IsEnabled()
            or (focus is not None and wx.GetTopLevelParent(focus) is not parent)
        ):
            self._announce("This conversation's instruction is not available here.")
            return
        # No SetValue, Clear, Send, model update, provider call or cross-window
        # activation. The shared composer keeps its own unsent editing position.
        composer.SetFocus()

    def _key(self, event: Any) -> None:
        if (
            not (event.ControlDown() or event.AltDown() or event.ShiftDown())
            and event.GetKeyCode() == wx.WXK_TAB
        ):
            self.outcome_button.SetFocus()
            return
        if (
            not (event.ControlDown() or event.AltDown() or event.ShiftDown())
            and event.GetKeyCode() == wx.WXK_ESCAPE
            and (composer := self._composer()) is not None
        ):
            composer.SetFocus()
        else:
            event.Skip()
