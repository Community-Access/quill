"""Queue and steer in the agent windows: what a message typed mid-task becomes (#2549).

Split from :mod:`quill.ui.agent_window` so the window keeps its size. The words,
the queue and the engine contract are :mod:`quill.core.ai.task_messages`; this
is only the controls and the keys, shared by Do a Document Task, Do a Project
Task and every app task in QUILL and QUILL Lite.

**The controls.** *Queued messages* is a list that is on screen only while
something waits, straight after the instruction field (Alt+Q). Each row is one
sentence. On a row: Enter sends it now, F2 edits it, Delete removes it; the
Applications key shows the same three with their keys. *Steer* (Alt+E, or
Ctrl+Shift+Enter in the instruction field) adds what is typed to the turn that
is running without stopping it. Stop stays one key.

**Send while a task runs** queues. Nothing typed is sent, steered, queued or
discarded by anything but the person's own key.

**Spoken (GATE-13), through the editor's announcement service so it is brailled
too (GATE-BRAILLE):** only outcomes -- "Queued.", "Steering...", "Steering taken
in.", a message that came back, a message deleted. Never the typing, and never
the list's own rows: the reader says those as focus moves.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai import task_messages as messages
from quill.ui.accessible_names import set_accessible_name
from quill.ui.ai_prompt_box import send_key_name
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.text_entry_field import text_entry_field

__all__ = ["AgentQueueMixin"]

_PAD = 8
_EDIT_TITLE = "Edit Queued Message"


class AgentQueueMixin:
    """The queue list, Steer, and what happens to both when a turn ends."""

    _hooks: Any
    _runner: Any
    _running: bool
    instruction: Any

    # -- building ---------------------------------------------------------------- #

    def _build_queue(self, panel: Any, sizer: Any) -> None:
        """The Queued messages list (hidden while empty) and the Steer button."""
        self._queue = messages.QueuedMessages(
            on_taken=lambda text: wx.CallAfter(self._queued_sent, text)
        )
        self._turn_session: Any = None
        self._cannot_steer_told = False
        self._queue_idents: list[int] = []
        self.queue_label = wx.StaticText(panel, label="&Queued messages")
        self.queue_list = wx.ListBox(panel, style=wx.LB_SINGLE)
        set_accessible_name(self.queue_list, "Queued messages")
        self.queue_list.SetHelpText(
            "Messages waiting for the running turn to end, in the order they will be "
            "sent. On a message, Enter sends it now, F2 edits it and Delete removes it. "
            "The Applications key shows the same choices."
        )
        self.queue_list.Bind(wx.EVT_KEY_DOWN, self._on_queue_key)
        self.queue_list.Bind(wx.EVT_CONTEXT_MENU, self._on_queue_menu)
        sizer.Add(self.queue_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.queue_list, 0, wx.EXPAND | wx.ALL, _PAD)
        self.queue_label.Hide()
        self.queue_list.Hide()
        self.steer_button = wx.Button(panel, label="St&eer")
        self.steer_button.SetHelpText(
            "Adds what you typed to the task that is running, without stopping it. "
            "The step in hand finishes first, then the AI reads your note. Control "
            "Shift Enter in the instruction field does the same."
        )
        self.steer_button.Bind(wx.EVT_BUTTON, lambda _e: self.steer())
        # Control Shift Enter in the instruction field is the prompt box's (ai_prompt_box).

    # -- queueing ---------------------------------------------------------------- #

    def _send_while_running(self, text: str, *, receipt: Any = None) -> None:
        """Send, pressed while a turn runs: the message waits its turn.

        Queued in the window, never handed to the engine mid-turn: it asks for
        the next message when its turn ends. Once Stop was pressed the message
        stays in the field instead (#2622). Nothing typed is lost either way.
        """
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        if not AgentRuntimeMixin._task_authorized(self):
            return
        if self._turn_is_stopping():
            self._hooks.announce(words.NOT_SENT)
            return
        from quill.ui.agent_native_draft import draft_lease, refuse_draft

        lease = draft_lease(self)
        if lease is None:
            refuse_draft(self)
            return
        receipt = receipt if receipt is not None else lease.capture()
        if receipt is None or receipt.text.strip() != text or not lease.consume(receipt):
            refuse_draft(self)
            return
        self._queue_message(text)

    def _queue_message(self, text: str) -> None:
        if self._queue.add(text) is None:
            return
        self._write(messages.queued_row(text))  # type: ignore[attr-defined]
        self._refresh_queue()
        self._hooks.announce(messages.QUEUED)

    def _refresh_queue(self, select: int | None = None) -> None:
        if not self:
            return
        items = self._queue.items()
        had_focus = self.queue_list.HasFocus()
        self._queue_idents = [item.ident for item in items]
        self.queue_list.Set(self._queue.rows())
        showing = bool(items)
        if items:
            index = 0 if select is None else max(0, min(select, len(items) - 1))
            self.queue_list.SetSelection(index)
        if showing != self.queue_list.IsShown():
            self.queue_label.Show(showing)
            self.queue_list.Show(showing)
            self.queue_list.GetParent().Layout()
        if had_focus and not showing:
            self.instruction.SetFocus()  # never leave focus on a control that has gone

    def _selected_ident(self) -> int | None:
        index = self.queue_list.GetSelection()
        if index < 0 or index >= len(self._queue_idents):
            self._hooks.announce(messages.NOTHING_QUEUED)
            return None
        return self._queue_idents[index]

    def _on_queue_key(self, event: Any) -> None:
        key = event.GetKeyCode()
        plain = not (event.ControlDown() or event.AltDown() or event.ShiftDown())
        if plain and key in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
            self.delete_queued()
        elif plain and key == wx.WXK_F2:
            self.edit_queued()
        elif plain and key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.send_queued_now()
        else:
            event.Skip()

    def _on_queue_menu(self, _event: Any) -> None:
        menu = wx.Menu()
        rows = (
            ("Send &Now\tEnter", self.send_queued_now),
            ("&Edit Queued Message...\tF2", self.edit_queued),
            ("&Delete\tDel", self.delete_queued),
        )
        for label, action in rows:
            item = menu.Append(wx.ID_ANY, label)
            self.Bind(wx.EVT_MENU, lambda _e, run=action: run(), item)  # type: ignore[attr-defined]
        try:
            self.queue_list.PopupMenu(menu)
        finally:
            menu.Destroy()

    def delete_queued(self) -> None:
        """Delete: the selected message is removed, and never sent."""
        ident = self._selected_ident()
        if ident is None:
            return
        index = self.queue_list.GetSelection()
        if self._queue.delete(ident) is None:
            self._refresh_queue()
            return
        self._refresh_queue(select=index)
        self._hooks.announce(messages.deleted(len(self._queue)))

    def edit_queued(self) -> None:
        """Edit Queued Message: change the words of a message that is still waiting."""
        ident = self._selected_ident()
        if ident is None:
            return
        index = self.queue_list.GetSelection()
        current = next((i.text for i in self._queue.items() if i.ident == ident), "")
        text = self._ask_queued_text(current)
        if text is None:
            return
        if not self._queue.edit(ident, text):
            # Sent while the person was editing, or emptied: say which.
            self._refresh_queue()
            self._hooks.announce(
                messages.NOTHING_TO_SEND if not text.strip() else messages.ALREADY_SENT
            )
            return
        self._refresh_queue(select=index)
        self._hooks.announce(messages.edited())

    def _ask_queued_text(self, current: str) -> str | None:
        dialog = wx.TextEntryDialog(self, "Queued message", _EDIT_TITLE, current)
        try:
            apply_modal_ids(
                dialog,
                affirmative_id=wx.ID_OK,
                affirmative_label="Save",
                cancel_id=wx.ID_CANCEL,
                cancel_label="Cancel",
            )
            field = text_entry_field(dialog)
            if field is not None:
                field.SetHelpText(
                    "The message as it will be sent. Enter saves it; Escape leaves it as it was."
                )
            if show_modal_dialog(dialog, _EDIT_TITLE) != wx.ID_OK:
                return None
            return str(dialog.GetValue())
        finally:
            dialog.Destroy()

    def send_queued_now(self) -> None:
        """Send Now: steer it into the running turn, or start a turn with it."""
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        if not AgentRuntimeMixin._task_authorized(self):
            return
        if not AgentRuntimeMixin._document_target_ready(self):
            return
        ident = self._selected_ident()
        if ident is None:
            return
        item = next((i for i in self._queue.items() if i.ident == ident), None)
        if item is None:
            self._refresh_queue()
            return
        if not self._running:
            if getattr(self, "_plan_review_waiting", lambda: False)():
                self._hooks.announce("Review the proposed plan first. The queued message is kept.")
                return
            self._queue.delete(ident)
            self._refresh_queue()
            self._start_queued(item.text)
            return
        if messages.can_steer(self._turn_session):
            self._queue.delete(ident)
            self._refresh_queue()
            if self._steer_text(item.text):
                return
            self._queue.add(item.text, first=True)  # the turn was ending: it goes next
            self._refresh_queue()
            self._hooks.announce(messages.goes_next())
            return
        self._queue.move_first(ident)
        self._refresh_queue()
        self._hooks.announce(messages.goes_next())

    def _start_queued(self, text: str) -> None:
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        AgentRuntimeMixin._authorization_remember(self, text)
        self._write(messages.SENT_QUEUED)  # type: ignore[attr-defined]
        self._write_message("You", text)  # type: ignore[attr-defined]
        self._last_instruction = text
        self._queue.release()
        self._start(text)  # type: ignore[attr-defined]

    def _queued_sent(self, text: str) -> None:
        """On the UI thread: the engine took the next queued message as a new turn."""
        if not self:
            return
        self._flush_reply()  # type: ignore[attr-defined]
        self._write(messages.SENT_QUEUED)  # type: ignore[attr-defined]
        self._write_message("You", text)  # type: ignore[attr-defined]
        self._stream_begin(text)  # type: ignore[attr-defined]  # a new turn in Activity (#2576)
        self._refresh_queue()
        self._tell(messages.SENT_QUEUED)  # type: ignore[attr-defined]

    # -- steering ---------------------------------------------------------------- #

    def steer(self) -> None:
        """Steer: add what is typed to the running turn, without stopping it."""
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        if not AgentRuntimeMixin._task_authorized(self):
            return
        if not AgentRuntimeMixin._document_target_ready(self):
            return
        from quill.ui.agent_native_draft import draft_lease, refuse_draft

        lease = draft_lease(self)
        receipt = lease.capture() if lease is not None else None
        if receipt is None:
            refuse_draft(self)
            return
        text = receipt.text.strip()
        if not text:
            self._hooks.announce(messages.NOTHING_TO_SEND)
            return
        if not self._running:
            self._hooks.announce(messages.NOT_RUNNING_WITH.format(key=send_key_name()))  # kept
            return
        if self._turn_is_stopping():
            self._hooks.announce(words.NOT_SENT)  # kept in the field (#2622)
            return
        if not lease.consume(receipt):
            refuse_draft(self)
            return
        if self._steer_text(text):
            return
        # This engine cannot take it now: queued, never lost, and said once.
        self._queue.add(text)
        self._write(messages.queued_row(text))  # type: ignore[attr-defined]
        self._refresh_queue()
        if messages.can_steer(self._turn_session) or self._cannot_steer_told:
            self._hooks.announce(messages.QUEUED)
            return
        self._cannot_steer_told = True
        self._write(messages.CANNOT_STEER)  # type: ignore[attr-defined]
        self._hooks.announce(messages.CANNOT_STEER)

    def _turn_is_stopping(self) -> bool:
        """True once Stop was pressed, or the turn has ended, and the worker is not back.

        The registry's guard is the record of it (#2622): what arrives then is
        kept in the field, never queued behind a task that has stopped.
        """
        guard = getattr(getattr(self._runner, "registry", None), "guard", None)
        late = getattr(guard, "late", None)
        return bool(callable(late) and late("follow-up", "the task"))

    def _steer_text(self, text: str) -> bool:
        if not messages.steer(self._turn_session, text):
            return False
        self._write(messages.steering_row(text))  # type: ignore[attr-defined]
        self._hooks.announce(messages.STEERING)
        return True

    def _steer_outcome(self, outcome: str, text: str) -> None:
        """Called on the engine's thread: marshal the news to the UI thread."""
        wx.CallAfter(self._steer_settled, outcome, text)

    def _steer_settled(self, outcome: str, text: str) -> None:
        if not self:
            return
        if outcome == messages.STEER_TAKEN:
            self._write(messages.STEER_TAKEN_SAID)  # type: ignore[attr-defined]
            self._tell(messages.STEER_TAKEN_SAID)  # type: ignore[attr-defined]
            return
        from quill.ui.agent_native_draft import draft_lease

        lease = draft_lease(self)
        in_field = lease is not None and lease.restore_if_empty(text)
        if not in_field:  # the person is typing something else: never overwrite it
            self._queue.add(text, first=True)
            self._refresh_queue()
        said = messages.returned(in_field)
        self._write(said)  # type: ignore[attr-defined]
        self._tell(said)  # type: ignore[attr-defined]

    # -- the turn's two ends ------------------------------------------------------- #

    def _attach_queue(self, session: Any) -> None:
        """A turn is starting: its session takes the queue and reports its steers."""
        self._turn_session = session
        self._queue.release()
        feed = self._queue_feeds_engine() and not getattr(self, "_plan_protected", False)
        messages.attach(session, self._queue, self._steer_outcome, feed=feed)
        target = getattr(self._hooks, "document_target", None)
        authorization = getattr(self._hooks, "authorization", None)
        if (
            (target is not None or authorization is not None)
            and feed
            and hasattr(session, "follow_up_source")
        ):
            # Verify and remove the queue item together on the UI thread.
            bridge = self._host_bridge
            queue = self._queue
            session.follow_up_source = lambda: bridge.call(
                lambda: (
                    queue.take_next()
                    if (target is None or target.current())
                    and (authorization is None or authorization.current())
                    else None
                ),
                default=None,
            )

    def _queue_feeds_engine(self) -> bool:
        """Whether the engine takes the next queued message inside its own run.

        True for a document task, so a queued message is heard in the same
        conversation. A project turns it off: each queued message is a turn of
        its own there, with its own heading and its own Undo Last Turn.
        """
        return True

    def _hold_queue(self) -> None:
        """Stop: what is queued stays queued, and is not sent behind the person's back."""
        self._queue.hold()

    def _after_turn(self, outcome: Any) -> None:
        """A turn ended: send the next queued message, or say what is still waiting."""
        self._turn_session = None
        if not self:
            return
        protected = getattr(self, "_plan_protected", False)
        if protected:
            self._plan_protected = False
            self._queue.hold()
            outcome = None  # a protected plan boundary never auto-starts a queued instruction
        waiting = len(self._queue)
        if not waiting:
            return
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        if (
            outcome is not None
            and getattr(outcome, "status", "") == "completed"
            and AgentRuntimeMixin._task_authorized(self)
            and AgentRuntimeMixin._document_target_ready(self)
        ):
            # Queued as the turn was ending, after the engine last asked: it goes now.
            item = self._queue.items()[0]
            self._queue.delete(item.ident)
            self._refresh_queue()
            self._start_queued(item.text)
            return
        said = messages.left_waiting(waiting)
        self._write(said)  # type: ignore[attr-defined]
        self._tell(said)  # type: ignore[attr-defined]

    def _queue_unfinished(self) -> str:
        """What an update restart would lose from the queue, as a clause, or ""."""
        if len(self._queue):
            return f"A queued message in {self.GetTitle()} has not been sent"  # type: ignore[attr-defined]
        return ""
