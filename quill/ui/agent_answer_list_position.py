"""Stable native Answer List session and text position behavior."""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.agent_views_host import ViewPosition


class AnswerListPositionMixin:
    sessions: Any
    messages: Any
    review: Any
    _session_rows: Any
    _session_projection: Any
    _messages: Any
    _sessions: Any
    _saved_sessions: Any
    _show_review: Any
    focus_messages: Any

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus is self.sessions:
            return ViewPosition(self._session_rows.selected(), "sessions")
        identity = self._messages.selected()
        if focus is self.review:
            start, end = self.review.GetSelection()
            return ViewPosition(
                identity,
                "review",
                len(self.review.GetRange(0, self.review.GetInsertionPoint()).replace("\r\n", "\n")),
                (
                    len(self.review.GetRange(0, start).replace("\r\n", "\n")),
                    len(self.review.GetRange(0, end).replace("\r\n", "\n")),
                ),
            )
        pane = "messages" if focus is self.messages else ""
        return ViewPosition(identity, pane)

    def restore(self, position: ViewPosition) -> None:
        if position.pane == "sessions":
            if self._session_projection.review_selected(
                position.record_id, self._sessions(), self._saved_sessions()
            ):
                self._session_rows.select(position.record_id)
            self.sessions.SetFocus()
            return
        matched = bool(position.record_id and self._messages.select(position.record_id))
        if not matched and position.pane in ("review", "classic"):
            self.focus_messages()
            return
        self._show_review()
        if position.pane in ("review", "classic"):
            from quill.ui.agent_look_position import restore_text_range

            restore_text_range(self.review, position.caret, position.selection)
            self.review.SetFocus()
        elif position.pane == "messages":
            self.focus_messages()
