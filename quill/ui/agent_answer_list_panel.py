"""Native Answer List reading surface for the shared agent views host (#5211).

It owns neither the composer nor the task. Only stable record IDs and display
rows live here. The normal native composer remains where it was; list refresh
never focuses it, reselects an unchanged row or replaces a review field the
person is reading.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

import wx
from quill.core.ai.agent_row_projection import RowChanges
from quill.core.ai.agent_session_projection import SessionListProjection
from quill.core.ai.answer_list import (
    AnswerListProjection,
    chat_message_for,
    next_waiting,
    reply_quote,
    review_message,
)
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_model import ConversationModel, ModelEvent, Session
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_presenting_output import presenting, reader_for_output
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text, view_message
from quill.ui.dpi import dip, dip_size
from quill.ui.list_stay_still import capture_report, restore_report
from quill.ui.outcome_announce import CLIPBOARD_FAILED, write_clipboard_text
from quill.ui.read_only_text import reading_field
from quill.ui.spoken_name import set_spoken_name

from quill.core.ai.agent_fork import ForkContext, prepare_fork

_PAD = 8
_STATES = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED


class _StableReport:
    """Apply a projected delta without rebuilding on ordinary appends/updates."""

    def __init__(self, control: wx.ListCtrl) -> None:
        self.control = control
        self.ids: list[str] = []
        self.applying = False

    def selected(self) -> str:
        index = self.control.GetFirstSelected()
        return self.ids[index] if 0 <= index < len(self.ids) else ""

    def select(self, identity: str) -> bool:
        if identity not in self.ids:
            return False
        index = self.ids.index(identity)
        if self.control.GetFirstSelected() != index:
            self.control.SetItemState(index, _STATES, _STATES)
        self.control.EnsureVisible(index)
        return True

    def apply(self, changes: RowChanges[Any]) -> None:
        old_id = self.selected()
        anchor = capture_report(self.control)
        self.applying = True
        try:
            if changes.reorder is not None:
                # Sessions are sorted only after the user leaves that list.
                self.control.DeleteAllItems()
                self.ids.clear()
                for row in changes.rows:
                    self.control.InsertItem(len(self.ids), row.label)
                    self.ids.append(row.id)
            else:
                for identity in changes.remove_ids:
                    index = self.ids.index(identity)
                    self.control.DeleteItem(index)
                    self.ids.pop(index)
                for row in changes.append:
                    self.control.InsertItem(len(self.ids), row.label)
                    self.ids.append(row.id)
                for row in changes.replace:
                    self.control.SetItem(self.ids.index(row.id), 0, row.label)
            if old_id in self.ids and (changes.reorder is not None or self.selected() != old_id):
                restore_report(wx, self.control, anchor, self.ids.index(old_id))
        finally:
            self.applying = False

    def clear(self) -> None:
        self.applying = True
        try:
            self.control.DeleteAllItems()
            self.ids.clear()
        finally:
            self.applying = False


def _report(parent: wx.Window, name: str, help_text: str, *, height: int) -> wx.ListCtrl:
    control = wx.ListCtrl(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_NO_HEADER)
    control.InsertColumn(0, name)
    control.SetColumnWidth(0, dip(control, 400))
    set_accessible_name(control, name)
    set_spoken_name(control, name)
    control.SetHelpText(help_text)
    control.SetMinSize(dip_size(control, 360, height))
    control.Bind(
        wx.EVT_SIZE,
        lambda event: _fit_column(control, event),
    )
    return control


def _fit_column(control: wx.ListCtrl, event: Any) -> None:
    control.SetColumnWidth(
        0, max(dip(control, 80), control.GetClientSize().width - dip(control, 4))
    )
    event.Skip()


class AgentAnswerListPanel(wx.Panel):
    """Sessions, Messages and a native read-only review field in Tab order."""

    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
        sessions: Callable[[], Iterable[ConversationModel]],
        open_session: Callable[[str], None],
        tab_to_review: bool = True,
        review_only_exit: Callable[[], None] | None = None,
        saved_sessions: Callable[[], Iterable[Session]] = tuple,
        request_saved: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._sessions = sessions
        self._saved_sessions = saved_sessions
        self._request_saved = request_saved
        self._open_session = open_session
        self._tab_to_review = tab_to_review
        self._review_only_exit = review_only_exit
        self._fork_draft: Callable[[ForkContext, str, Callable[[], bool]], bool] | None = None
        self._restore_review: Callable[[str, Callable[[], bool]], None] | None = None
        self._projection = AnswerListProjection(model)
        self._session_projection = SessionListProjection()
        self._review_id = ""
        sizer = wx.BoxSizer(wx.VERTICAL)
        sessions_label = wx.StaticText(self, label="Sessions")
        sizer.Add(sessions_label, 0, wx.LEFT | wx.TOP, _PAD)
        self.sessions = _report(
            self,
            "Sessions",
            "Open tasks and conversations in this app, and saved chats where available. "
            "Needs you comes first. "
            "Arrow to browse; Enter brings the chosen session forward. "
            "The rows stay still while you read them.",
            height=70,
        )
        sizer.Add(self.sessions, 0, wx.EXPAND | wx.ALL, _PAD)
        if review_only_exit is not None:
            sessions_label.Hide()
            self.sessions.Hide()
        sizer.Add(wx.StaticText(self, label="Messages"), 0, wx.LEFT | wx.TOP, _PAD)
        self.messages = _report(self, "Messages", "Browse conversation messages.", height=120)
        self._set_message_help()
        sizer.Add(self.messages, 1, wx.EXPAND | wx.ALL, _PAD)
        sizer.Add(wx.StaticText(self, label="Message review"), 0, wx.LEFT | wx.TOP, _PAD)
        self.review = reading_field(self, "", name="Message review", min_lines=5, min_chars=40)
        self.review.SetHelpText(
            "Read-only: the selected message exactly as it arrived. Arrow through, "
            "select and copy any part. Shift Tab returns to the same message row. "
            + (
                "Tab goes to Close."
                if review_only_exit is not None
                else "Tab goes to the composer."
            )
        )
        sizer.Add(self.review, 1, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(sizer)
        self._messages = _StableReport(self.messages)
        self._session_rows = _StableReport(self.sessions)
        self.messages.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_selected)
        self.messages.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self.open_message())
        self.sessions.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self.open_selected_session())
        self.messages.Bind(wx.EVT_CHAR_HOOK, self._message_key)
        self.review.Bind(wx.EVT_CHAR_HOOK, self._review_key)
        self.messages.Bind(wx.EVT_SET_FOCUS, self._message_focus)
        self.sessions.Bind(wx.EVT_SET_FOCUS, self._session_focus)
        self.sessions.Bind(wx.EVT_KILL_FOCUS, self._session_blur)
        self.messages.Bind(wx.EVT_KILL_FOCUS, self._message_blur)
        self.review.Bind(wx.EVT_KILL_FOCUS, self._message_blur)

    def _set_message_help(self, *, tab_to_review: bool | None = None) -> None:
        if tab_to_review is not None:
            self._tab_to_review = tab_to_review
        if self._review_only_exit is not None:
            self.messages.SetHelpText(
                "Read-only Answer List. Arrow through messages; Tab reviews original text. "
                "Enter opens formatted review. C copies, B lists code, Q finds a waiting "
                "question, D reviews changes. Close returns to the unchanged conversation."
            )
            return
        route = (
            "Tab opens the full read-only review field; Enter opens formatted review."
            if self._tab_to_review
            else "Enter opens the full read-only review field; Tab goes to the composer."
        )
        self.messages.SetHelpText(
            "Messages oldest first, each with position, speaker, and text. "
            + route
            + " C copies, B lists code blocks, Q jumps to a waiting question, "
            "D reviews file changes, R quotes in the composer, F reviews fork context "
            "or prepares a separate draft where available. "
            "Alt F2 opens accessible view."
            + (" Context menu: Review Restore Readiness." if self._restore_review else "")
        )

    def set_restore_review(self, callback: Callable[[str, Callable[[], bool]], None]) -> None:
        if self._review_only_exit is not None:
            return
        if self._restore_review is None:
            self.messages.Bind(wx.EVT_CONTEXT_MENU, self._restore_review_menu)
        self._restore_review = callback
        self._set_message_help()

    def _restore_review_menu(self, event: Any) -> None:
        identity = self._messages.selected()
        callback = self._restore_review
        if not identity or callback is None:
            event.Skip()
            return
        menu = wx.Menu()
        item = menu.Append(wx.ID_ANY, "Review Restore Readiness")
        menu.Bind(
            wx.EVT_MENU,
            lambda _event: wx.CallAfter(
                callback,
                identity,
                lambda: bool(
                    self and self.IsShownOnScreen() and self._messages.selected() == identity
                ),
            ),
            id=item.GetId(),
        )
        try:
            self.messages.PopupMenu(menu)
        finally:
            menu.Destroy()

    def reset(self, model: ConversationModel) -> None:
        """A deliberate New/Open Conversation action, never a new reply."""

        self._model = model
        self._projection = AnswerListProjection(model)
        self._messages.clear()
        self._review_id = ""
        self.review.ChangeValue("")

    def _reading_message(self) -> str:
        return (
            self._messages.selected()
            if wx.Window.FindFocus() in (self.messages, self.review)
            else ""
        )

    def on_model_event(self, event: ModelEvent) -> None:
        self._messages.apply(
            self._projection.refresh_event(event, focused_id=self._reading_message())
        )

    def refresh_sessions(self) -> None:
        reading = wx.Window.FindFocus() is self.sessions
        self._session_rows.apply(
            self._session_projection.refresh(
                self._sessions(),
                reading=reading,
                focused_id=self._session_rows.selected(),
                saved=self._saved_sessions(),
            )
        )

    def _session_focus(self, event: Any) -> None:
        if self._request_saved is not None:
            self._request_saved()
        if not self._session_rows.selected():
            self._session_rows.select(self._model.session.id)
        event.Skip()

    def _session_blur(self, event: Any) -> None:
        # The event may still report the old focused control during dispatch.
        wx.CallAfter(self._refresh_after_blur)
        event.Skip()

    def _refresh_after_blur(self) -> None:
        if self and self.IsShownOnScreen():
            self.refresh_sessions()

    def open_selected_session(self) -> None:
        selected = self._session_rows.selected()
        if selected:
            self._open_session(selected)

    def _message_blur(self, event: Any) -> None:
        wx.CallAfter(self._refresh_after_message_blur)
        event.Skip()

    def _refresh_after_message_blur(self) -> None:
        if self and self.IsShownOnScreen() and not self._reading_message():
            self._messages.apply(self._projection.refresh())

    def _message_focus(self, event: Any) -> None:
        if not self._messages.selected() and self._messages.ids:
            self._messages.select(self._messages.ids[-1])
            self._show_review()
        event.Skip()

    def _on_selected(self, event: Any) -> None:
        if not self._messages.applying:
            self._show_review()
            # The prior row's now-unfocused label may catch up, in place,
            # without re-naming the row the reader has just landed on.
            self._messages.apply(self._projection.refresh(focused_id=self._messages.selected()))
        event.Skip()

    def _show_review(self) -> None:
        identity = self._messages.selected()
        if not identity or identity == self._review_id:
            return
        self._review_id = identity
        self.review.ChangeValue(review_message(self._model, identity).plain_text)
        self.review.SetInsertionPoint(0)

    def _focus_composer(self) -> None:
        if self._review_only_exit is not None:
            self._review_only_exit()
            return
        composer = self._composer()
        if composer is not None:
            composer.SetFocus()

    def select_message(self, record_id: str) -> bool:
        if not self._messages.select(record_id):
            return False
        self._show_review()
        return True

    def focus_messages(self) -> None:
        self.messages.SetFocus()
        if self._messages.ids and not self._messages.selected():
            self._messages.select(self._messages.ids[-1])
            self._show_review()

    def focus_review(self) -> None:
        self._show_review()
        self.review.SetFocus()

    def _message_key(self, event: Any) -> None:
        if event.ControlDown() or event.AltDown():
            event.Skip()
            return
        key = event.GetKeyCode()
        if key == wx.WXK_TAB:
            if event.ShiftDown():
                if self._review_only_exit is not None:
                    self._review_only_exit()
                else:
                    self.sessions.SetFocus()
            elif self._tab_to_review:
                self.focus_review()
            else:
                self._focus_composer()
            return
        if event.ShiftDown():
            event.Skip()
            return
        routes = {
            wx.WXK_RETURN: self.open_message,
            wx.WXK_NUMPAD_ENTER: self.open_message,
            ord("C"): self.copy_message,
            ord("B"): self.code_blocks,
            ord("Q"): self.waiting_message,
            ord("D"): self.changed_files,
            ord("R"): self.quote_message,
        }
        if key == ord("F") and self._review_only_exit is None:
            self.review_fork_context()
            return
        route = routes.get(key)
        if route is not None:
            route()
        else:
            event.Skip()

    def _review_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_TAB and not event.ControlDown() and not event.AltDown():
            if event.ShiftDown():
                self.focus_messages()
            else:
                self._focus_composer()
        else:
            event.Skip()

    def _message(self) -> ChatMessage | None:
        identity = self._messages.selected()
        return chat_message_for(reader_for_output(self), identity) if identity else None

    def open_message(self) -> None:
        if not self._tab_to_review:
            self.focus_review()
            return
        self.formatted_view()

    def formatted_view(self) -> None:
        message = self._message()
        if message is None:
            self._announce("No message selected.")
            return
        try:
            view_message(self, message)
        except (ImportError, RuntimeError):
            read_message_as_text(self, message)  # no WebView/renderer: native text fallback
        if self:
            self.focus_messages()

    def accessible_view(self) -> None:
        message = self._message()
        if message is None:
            self._announce("No message selected.")
            return
        previous = wx.Window.FindFocus()
        read_message_as_text(self, message)
        if (
            previous
            and self
            and wx.GetTopLevelParent(previous) is wx.GetTopLevelParent(self)
            and previous.IsShownOnScreen()
        ):
            previous.SetFocus()

    def copy_message(self) -> None:
        if presenting(self):
            self._announce("Exit Presenting before copying this message.")
            return
        message = self._message()
        if message is not None:
            self._announce(
                "Copied." if write_clipboard_text(wx, message.text) else CLIPBOARD_FAILED
            )

    def code_blocks(self) -> None:
        identity = self._messages.selected()
        blocks = [
            block for block in reader_for_output(self).code_blocks() if block.record_id == identity
        ]
        if not blocks:
            self._announce("This message has no code blocks.")
            return
        text = "\n\n".join(
            f"Code block {index + 1} of {len(blocks)}, {block.language or 'text'}, "
            f"{block.line_count} line{'s' if block.line_count != 1 else ''}.\n{block.text}"
            for index, block in enumerate(blocks)
        )
        read_message_as_text(self, ChatMessage(1, 1, "Code blocks", text))
        if self:
            self.focus_messages()

    def waiting_message(self) -> None:
        identity = next_waiting(self._model, self._messages.selected())
        if identity is None:
            self._announce("Nothing is waiting for you in this conversation.")
        elif self._messages.select(identity):
            self._show_review()

    def set_fork_draft(
        self, callback: Callable[[ForkContext, str, Callable[[], bool]], bool]
    ) -> None:
        self._fork_draft = callback

    def review_fork_context(self) -> None:
        """Read the bounded context for an actual selected completed turn, without launching."""
        if presenting(self):
            self._announce("Exit Presenting before reviewing fork context.")
            return
        identity = self._messages.selected()
        if not identity:
            self._announce("Choose a message from a completed turn first.")
            return
        try:
            turn = self._model.record(identity).turn
            preview = prepare_fork(self._model, turn)
        except (KeyError, ValueError, UnicodeError) as error:
            self._announce(str(error))
            return
        if self._fork_draft is not None and self._fork_draft(
            preview,
            identity,
            lambda: bool(self and self.IsShownOnScreen() and self._messages.selected() == identity),
        ):
            return
        description = (
            f"Fork context preview, through turn {preview.turn}. "
            "Read-only: no new task, engine, attachment, permission, or file change "
            "is carried over. "
            "Nothing is sent. A new supervised fork is not available here. "
            "Review the text yourself. "
            f"{preview.omitted_turns} earlier turns omitted. "
            + ("Recognized sensitive text was masked. " if preview.redacted else "")
            + "\n\n"
            + preview.text
        )
        read_message_as_text(self, ChatMessage(1, 1, "Fork context preview", description))
        if self and self._model.session.id == preview.session_id:
            self._messages.select(identity)
            self._show_review()
            self.focus_messages()

    def changed_files(self) -> None:
        identity = self._messages.selected()
        if not identity:
            return
        reader = reader_for_output(self)
        turn = reader.record(identity).turn
        changes = [
            change
            for record in reader.records
            if record.turn == turn and (change := reader.change_for(record.id)) is not None
        ]
        if not changes:
            self._announce("This turn has no recorded file change decisions.")
            return
        lines = []
        for change in changes:
            state = (
                "Accepted for application"
                if change.accepted is True
                else "Declined"
                if change.accepted is False
                else "Proposed"
            )
            lines.append(f"{change.path}: {state}, {len(change.hunks)} hunks.")
        read_message_as_text(self, ChatMessage(1, 1, "File change decisions", "\n".join(lines)))
        if self:
            self.focus_messages()

    def quote_message(self) -> None:
        if presenting(self):
            self._announce("Exit Presenting before quoting in the composer.")
            return
        if self._review_only_exit is not None:
            self._announce("Close this read-only review to write a reply in the conversation.")
            return
        identity = self._messages.selected()
        composer = self._composer()
        if identity and composer is not None:
            # Never replace an existing draft or submit the quote.
            prefix = "\n\n" if composer.GetValue().strip() else ""
            composer.SetInsertionPointEnd()
            composer.WriteText(prefix + reply_quote(self._model, identity))
            composer.SetFocus()

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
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
        pane = (
            "messages" if focus is self.messages else "sessions" if focus is self.sessions else ""
        )
        return ViewPosition(identity, pane)

    def restore(self, position: ViewPosition) -> None:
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
        elif position.pane == "sessions":
            self.sessions.SetFocus()
