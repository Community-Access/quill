"""Native compact rows, no independent speech or braille engine."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_compact_views import BrailleProjection, braille_status
from quill.core.ai.conversation_model import ConversationModel, ModelEvent
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_answer_list_panel import _report, _StableReport
from quill.ui.agent_look_position import restore_text_range, text_chars
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dpi import dip


class AgentBraillePanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
        max_chars: int = 80,
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._width = max_chars
        self._projection = BrailleProjection(model, max_chars=max_chars)
        self._reviewing = False
        self._reviewing_status = False
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(
            wx.StaticText(self, label="Braille status"),
            0,
            wx.LEFT | wx.TOP,
            dip(self, 8),
        )
        self.status = wx.TextCtrl(self, style=wx.TE_READONLY)
        set_accessible_name(self.status, "Braille status")
        self.status.SetHelpText(
            "W means working, question mark means waiting; a number counts steps or requests. "
            "OK means done, IDLE idle, STOP stopped, LIMIT at a limit. Alt F2 reads full status."
        )
        sizer.Add(self.status, 0, wx.EXPAND | wx.ALL, dip(self, 8))
        self.rows = _report(
            self,
            "Braille conversation",
            "Compact whole-word rows. Enter or Alt F2 reads the full original message. "
            "Tab goes to the instruction prompt.",
            height=200,
        )
        self.reading_control = self.rows
        self._rows = _StableReport(self.rows)
        sizer.Add(self.rows, 1, wx.EXPAND | wx.ALL, dip(self, 8))
        self.SetSizer(sizer)
        self.status.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self.rows.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self.rows.Bind(wx.EVT_CHAR_HOOK, self._key)
        self.rows.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self.accessible_view())
        self._refresh()

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._projection = BrailleProjection(model, max_chars=self._width)
        self._rows.clear()
        self.status.ChangeValue("")
        self._refresh()

    def _refresh(self) -> None:
        self._rows.apply(
            self._projection.refresh(
                focused_id=self._rows.selected() if self.rows.HasFocus() or self._reviewing else ""
            )
        )
        if not self.status.HasFocus() and not self._reviewing_status:
            status = braille_status(self._model)
            if self.status.GetValue() != status.compact:
                self.status.ChangeValue(status.compact)

    def _blur(self, event: Any) -> None:
        wx.CallAfter(self._after_blur)
        event.Skip()

    def _after_blur(self) -> None:
        if self and self.IsShownOnScreen() and not self._reviewing:
            self._refresh()

    def on_model_event(self, event: ModelEvent) -> None:
        self._refresh()

    def focus_messages(self) -> None:
        self.rows.SetFocus()
        if self._rows.ids and not self._rows.selected():
            self._rows.select(self._rows.ids[-1])

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus is self.status:
            start, end = self.status.GetSelection()
            return ViewPosition(
                pane="braille_status",
                caret=text_chars(self.status, self.status.GetInsertionPoint()),
                selection=(
                    text_chars(self.status, start),
                    text_chars(self.status, end),
                ),
            )
        if focus is self.rows:
            row = next(
                (row for row in self._projection.rows if row.id == self._rows.selected()),
                None,
            )
            if row is not None:
                return ViewPosition(row.record_id, f"braille:{row.part}")
        return ViewPosition()

    def select_message(self, identity: str) -> bool:
        return self._rows.select(f"{identity}:braille:0")

    def restore(self, position: ViewPosition) -> None:
        if position.pane == "braille_status":
            self.status.SetFocus()
            restore_text_range(self.status, position.caret, position.selection)
        elif position.pane:
            if not position.record_id:
                self.focus_messages()
                return
            try:
                self._model.record(position.record_id)
            except KeyError:
                self._announce("That conversation record is no longer available.")
                return
            part = (
                position.pane.removeprefix("braille:")
                if position.pane.startswith("braille:")
                else "0"
            )
            if not self._rows.select(f"{position.record_id}:braille:{part}"):
                if not self.select_message(position.record_id):
                    self._announce("That conversation record is no longer available.")
                    return
            self.rows.SetFocus()

    def accessible_view(self) -> None:
        focus = wx.Window.FindFocus()
        selected = self._rows.selected()
        position = self.capture(focus)
        if focus is self.status:
            message = ChatMessage(1, 1, "Task status", braille_status(self._model).accessible)
        else:
            row = next((row for row in self._projection.rows if row.id == selected), None)
            if row is None:
                self._announce("No conversation record selected.")
                return
            try:
                message = chat_message_for(self._model, row.record_id)
            except KeyError:
                self._announce("That conversation record is no longer available.")
                return
        model = self._model
        self._reviewing = True
        self._reviewing_status = focus is self.status
        try:
            completed = read_message_as_text(self, message)
        finally:
            self._reviewing = False
            self._reviewing_status = False
        if completed and self and model is self._model:
            if focus is self.status:
                self.restore(position)
            elif self._rows.select(selected):
                self.rows.SetFocus()

    def _key(self, event: Any) -> None:
        if (
            not (event.ControlDown() or event.AltDown() or event.ShiftDown())
            and event.GetKeyCode() == wx.WXK_TAB
            and (composer := self._composer()) is not None
        ):
            composer.SetFocus()
        else:
            event.Skip()
