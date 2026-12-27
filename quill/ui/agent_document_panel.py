"""Read-only live Markdown document with native heading navigation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_document import DocumentAppendProjection
from quill.core.ai.conversation_model import ConversationModel, ModelEvent
from quill.core.navigation import next_heading_start, previous_heading_start
from quill.ui.agent_look_position import native_position, restore_text_range, text_chars
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text, view_message
from quill.ui.dpi import dip
from quill.ui.read_only_text import add_reading_field, reading_field


class AgentDocumentPanel(wx.Panel):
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
        self._projection = DocumentAppendProjection(model)
        self._reviewing = False
        self.text = reading_field(
            self, "", name="Conversation document", min_lines=12, min_chars=60
        )
        self.reading_control = self.text
        self.text.SetHelpText(
            "Read-only live Markdown conversation document. H moves to the next heading, "
            "Shift H to the previous heading. Arrow through or select text. Alt F2 opens "
            "Accessible View as plain text. Enter opens formatted read-only review. "
            "Escape or Tab goes to the instruction prompt."
        )
        self.text.Bind(wx.EVT_CHAR_HOOK, self._key)
        sizer = wx.BoxSizer(wx.VERTICAL)
        add_reading_field(sizer, self.text, border=dip(self, 8))
        self.SetSizer(sizer)

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._projection = DocumentAppendProjection(model)
        self.text.ChangeValue("")

    def on_model_event(self, event: ModelEvent) -> None:
        delta = self._projection.refresh()
        if not delta:
            return
        selection = self.text.GetSelection()
        old_end = self.text.GetLastPosition()
        self.text.AppendText(delta)
        if self._reviewing or self.text.HasFocus() or selection != (old_end, old_end):
            if selection[0] == selection[1]:
                self.text.SetInsertionPoint(selection[0])
            else:
                self.text.SetSelection(*selection)

    def focus_messages(self) -> None:
        self.text.SetFocus()

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus is not self.text:
            return ViewPosition()
        caret = text_chars(self.text, self.text.GetInsertionPoint())
        span = self._projection.at_offset(caret)
        if span is None:
            return ViewPosition(pane="document")
        start, end = (text_chars(self.text, n) for n in self.text.GetSelection())

        def relative(n: int) -> int:
            return max(0, min(span.end - span.start, n - span.start))

        return ViewPosition(span.id, "document", relative(caret), (relative(start), relative(end)))

    def restore(self, position: ViewPosition) -> None:
        if not position.pane:
            return
        span = self._projection.for_id(position.record_id)
        if span is not None:
            # Transformed Markdown has no exact cross-look body offsets.
            same_or_exact = position.pane == "document" or span.exact_body

            def absolute(n: int) -> int:
                return span.start + (max(0, min(span.end - span.start, n)) if same_or_exact else 0)

            restore_text_range(
                self.text,
                absolute(position.caret),
                (absolute(position.selection[0]), absolute(position.selection[1])),
            )
        self.focus_messages()

    def select_message(self, identity: str) -> bool:
        if self._projection.for_id(identity) is None:
            return False
        self.restore(ViewPosition(identity, "messages"))
        return True

    def heading(self, *, forward: bool) -> None:
        body = self.text.GetValue().replace("\r\n", "\n")
        caret = text_chars(self.text, self.text.GetInsertionPoint())
        target = (next_heading_start if forward else previous_heading_start)(
            body, caret, "markdown"
        )
        if target is None:
            self._announce("No next heading." if forward else "No previous heading.")
        else:
            self.text.SetInsertionPoint(native_position(self.text, target))

    def accessible_view(self) -> None:
        """The shared Accessible View always opens native plain text."""
        self._show_view(formatted=False)

    def formatted_view(self) -> None:
        """An explicit separate reading view; never edits the original."""
        self._show_view(formatted=True)

    def _show_view(self, *, formatted: bool) -> None:
        model = self._model
        selection = self.text.GetSelection()
        message = ChatMessage(1, 1, "Conversation document", self.text.GetValue())
        self._reviewing = True
        try:
            if formatted:
                try:
                    completed = view_message(self, message)
                except (ImportError, RuntimeError):
                    completed = read_message_as_text(self, message)
            else:
                completed = read_message_as_text(self, message)
        finally:
            self._reviewing = False
        if completed and self and model is self._model and self.text.IsShownOnScreen():
            # MSW focus can select the whole native text field; restore after focus.
            self.focus_messages()
            self.text.SetSelection(*selection)

    def _key(self, event: Any) -> None:
        if event.ControlDown() or event.AltDown():
            event.Skip()
        elif event.GetKeyCode() == ord("H"):
            self.heading(forward=not event.ShiftDown())
        elif not event.ShiftDown() and event.GetKeyCode() in (
            wx.WXK_RETURN,
            wx.WXK_NUMPAD_ENTER,
        ):
            self.formatted_view()
        elif (
            not event.ShiftDown()
            and event.GetKeyCode() in (wx.WXK_ESCAPE, wx.WXK_TAB)
            and (composer := self._composer()) is not None
        ):
            composer.SetFocus()
        else:
            event.Skip()
