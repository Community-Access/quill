"""Guided plain answer reader, not a new approval or undo implementation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.conversation_compact_views import GuidedAnswer, guided_answer
from quill.core.ai.conversation_model import ConversationModel, ModelEvent
from quill.ui.agent_look_position import restore_text_range, text_chars
from quill.ui.agent_views_host import ViewPosition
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
        self._reviewing = False
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.caption = wx.StaticText(self, label="No answer yet.")
        sizer.Add(self.caption, 0, wx.ALL, dip(self, 8))
        self.answer = reading_field(self, "", name="Answer", min_lines=10, min_chars=60)
        self.reading_control = self.answer
        self.answer.SetHelpText(
            "Read the answer in plain words. Alt F2 reads the original answer. "
            "Escape or Tab returns to the instruction prompt. "
            "A new answer does not move your reading position."
        )
        add_reading_field(sizer, self.answer, border=dip(self, 8))
        self.SetSizer(sizer)
        self.answer.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self.answer.Bind(wx.EVT_CHAR_HOOK, self._key)

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._shown = None
        self.answer.ChangeValue("")
        self._refresh()

    def _display(self, answer: GuidedAnswer | None) -> None:
        if self._shown != answer:
            self._shown = answer
            self.answer.ChangeValue(answer.plain_text if answer is not None else "")
            self.answer.SetInsertionPoint(0)

    def _refresh(self) -> None:
        answer = guided_answer(self._model)
        if not self.answer.HasFocus() and not self._reviewing:
            self._display(answer)
        caption = "Answer" if self._shown is not None else "No answer yet."
        if answer is not None and answer != self._shown:
            caption = "New answer available when you leave this reading field."
        if caption != self.caption.GetLabel():
            self.caption.SetLabel(caption)

    def on_model_event(self, event: ModelEvent) -> None:
        self._refresh()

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
        if focus is not self.answer:
            return ViewPosition()
        start, end = self.answer.GetSelection()
        return ViewPosition(
            self._shown.record_id if self._shown else "",
            "guided",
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
        if answer is not None and position.pane == "guided":
            restore_text_range(self.answer, position.caret, position.selection)

    def accessible_view(self) -> None:
        if self._shown is None:
            self._announce("No answer yet.")
            return
        model = self._model
        selection = self.answer.GetSelection()
        self._reviewing = True
        try:
            read_message_as_text(self, chat_message_for(model, self._shown.record_id))
        finally:
            self._reviewing = False
        if self and self._model is model:
            self.answer.SetSelection(*selection)
            self.answer.SetFocus()

    def _key(self, event: Any) -> None:
        if (
            not (event.ControlDown() or event.AltDown() or event.ShiftDown())
            and event.GetKeyCode() in (wx.WXK_TAB, wx.WXK_ESCAPE)
            and (composer := self._composer()) is not None
        ):
            composer.SetFocus()
        else:
            event.Skip()
