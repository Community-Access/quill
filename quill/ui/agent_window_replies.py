"""What a task window does with what was said: long answers, Messages, Read in QUILL, Ask Aside.

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into Do a
Document Task, Do a Project Task and every app's own task window, in QUILL and
QUILL Lite alike. Each half reuses what the AI Conversation window already has,
rather than a copy of it:

* **A long answer is not read out when it arrives** (#2530). When a turn ends,
  the AI's own reply is said after the closing summary through
  :func:`~quill.core.ai.spoken_answer.spoken_delivery`: all of a short reply,
  the first sentence and its length for a long one ("And 412 more words.").
  The whole reply is in the conversation. Spoken progress Quiet leaves the
  reply unsaid, as it leaves every routine sentence; a failed or paused turn
  says only why.
* **Messages...** lists every instruction and reply with the whole message on
  the row, through the same list the conversation window uses
  (:func:`~quill.ui.ai_conversation_tools.show_message_list`), Hear First
  Sentence included.
* **Read in QUILL** (or QUILL Lite) opens the task's messages as a read-only
  document with a heading per message, through the editor's own door
  (:class:`~quill.ui.hosted_ai_chat_more.ChatTools`, the same object the
  conversation window is lent); Escape there comes back to this window. Not
  built where no editor lent one (an app's task window).
* **Ask Aside...** (#2534) asks a side question about the task in its own
  window (:class:`TaskAsideDialog`, the conversation window's
  :class:`~quill.ui.hosted_ai_aside.AsideDialog` with a task's engine). It runs
  as a separate session on the same engine, with only the read-only tools of
  :data:`~quill.core.ai.aside.READ_ONLY_TOOLS` and an approver that refuses
  everything, so it can change nothing; neither the question nor the answer
  is added to the task's conversation, its messages or its history. Escape
  stops it.

**Access keys** (GATE-14). This window had run out of letters: Read in QUILL
takes R, which only the document window builds (the project window has
Transcript on Alt+R for the same purpose), and Messages and Ask Aside have
none, because every letter of each is taken here. Tab reaches both.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai.conversation_model import Record
from quill.ui.agent_presenting_output import presenting, reader_for_output
from quill.ui.agent_publication_scope import PUBLICATION_HELD, ConversationPublicationLease
from quill.ui.conversation_read_privacy import owner_protected
from quill.ui.hosted_ai_aside import AsideDialog

__all__ = ["NO_TASK_YET", "AgentRepliesMixin", "TaskAsideDialog"]

_PAD = 8

NO_TASK_YET = (
    "A side question is about a task, and none has run in this window yet. Nothing was sent."
)
NO_ANSWER = "No answer came back. Nothing was kept."


class AgentRepliesMixin:
    """The task window's messages, how a reply is said, and the row that uses them."""

    _hooks: Any
    _runner: Any
    _model: Any
    _turn_reply: str

    # -- the messages ------------------------------------------------------------ #

    def _write_message(
        self,
        speaker: str,
        text: str,
        shown: str | None = None,
        *,
        attachments: tuple[str, ...] = (),
    ) -> Record | None:
        """Write one message to the conversation and keep it for Messages and Read."""
        if not text.strip():
            return None
        from quill.core.ai.conversation_model import RecordKind

        line = words.transcript_line(speaker, shown if shown is not None else text).strip()
        if speaker == "You":
            self._turn_reply = ""  # the next reply is the answer to this
            if attachments:
                line += "\nReviewed attachment labels: " + "; ".join(attachments)
            return self._model.start_turn(text.strip(), attachments=attachments, classic_text=line)
        else:
            self._turn_reply = text.strip()
            return self._model.append(
                RecordKind.ANSWER, text.strip(), speaker=speaker, classic_text=line
            )

    @property
    def _messages(self) -> list[tuple[str, str]]:
        return reader_for_output(self).messages()

    def _pairs(self) -> list[tuple[str, str]]:
        return reader_for_output(self).messages()

    def _with_reply(self, said: str, outcome: Any) -> str:
        """The closing words, then the AI's reply as :func:`spoken_delivery` says it."""
        from quill.core.ai import agent_narration as narration
        from quill.core.ai.spoken_answer import spoken_delivery

        reply = self._turn_reply
        failed = bool(getattr(outcome, "error", "")) or getattr(outcome, "status", "") == "paused"
        quiet = self._narration_mode() == narration.QUIET  # type: ignore[attr-defined]
        if not said or not reply or failed or quiet:
            return said
        return f"{said} {spoken_delivery(reply)}".strip()

    # -- the row ----------------------------------------------------------------- #

    def _add_reply_row(self, panel: wx.Window, sizer: wx.Sizer, before: wx.Window) -> None:
        """Messages, Read in QUILL and Ask Aside, on a row above Send and before it."""
        row = wx.BoxSizer(wx.HORIZONTAL)
        buttons: list[wx.Button] = []
        listed = wx.Button(panel, label="Messages...")
        listed.SetHelpText(
            "Lists every instruction you gave and every reply in this task, each row the "
            "whole message. Enter opens one with its headings and tables; the list also "
            "has Hear First Sentence. Nothing is sent."
        )
        listed.Bind(wx.EVT_BUTTON, lambda _e: self.list_messages())
        buttons.append(listed)
        tools = getattr(self._hooks, "chat_tools", None)
        if tools is not None and getattr(tools, "read_document", None) is not None:
            read = wx.Button(panel, label=f"&Read in {tools.product}")
            read.SetHelpText(
                f"Opens this task's messages in {tools.product} as a read-only document, "
                "with a heading for each message and the cursor on the newest one, so you "
                "can move by heading, use Find and read it in braille. Escape in that "
                "document comes back to this window. Nothing is sent."
            )
            read.Bind(wx.EVT_BUTTON, lambda _e: self.read_in_editor())
            buttons.append(read)
        aside = wx.Button(panel, label="Ask Aside...")
        aside.SetHelpText(
            "Asks a side question about this task, such as what did you change in the "
            "last file, and shows the answer in its own window. It may only read, never "
            "change anything, and neither the question nor the answer is added to the task."
        )
        aside.Bind(wx.EVT_BUTTON, lambda _e: self.ask_aside())
        buttons.append(aside)
        for button in buttons:
            row.Add(button, 0, wx.RIGHT, _PAD)
            button.MoveBeforeInTabOrder(before)
        self.reply_buttons = buttons
        sizer.Insert(sizer.GetItemCount() - 1, row, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)

    # -- what the row does ----------------------------------------------------------- #

    def list_messages(self) -> None:
        from quill.ui.ai_conversation_tools import show_message_list

        self._list_position = show_message_list(
            self,  # type: ignore[arg-type]
            self._pairs(),
            self._hooks.announce,
            start=getattr(self, "_list_position", None),
        )

    def read_in_editor(self) -> None:
        if owner_protected(self):
            self._hooks.announce("Exit Presenting before opening a conversation in the editor.")
            return
        from quill.core.ai.reading_copy import conversation_markdown, newest_reply_offset

        tools = getattr(self._hooks, "chat_tools", None)
        read = getattr(tools, "read_document", None)
        if not callable(read):
            return
        lease = ConversationPublicationLease.capture(self, lambda: self._model)
        if lease is None:
            self._hooks.announce(PUBLICATION_HELD)
            return
        try:
            pairs = self._pairs()
            if not pairs:
                self._hooks.announce("There is nothing in this task to read yet.")
                return
            title = f"{self.GetTitle()}: {' '.join(pairs[0][1].split())[:50].rstrip()}"  # type: ignore[attr-defined]
            markdown = conversation_markdown(pairs, title)
            caret = newest_reply_offset(markdown)
            if (
                not lease.valid
                or self._hooks.chat_tools is not tools
                or tools.read_document is not read
            ):
                self._hooks.announce(PUBLICATION_HELD)
                return
            if not read(self, title, markdown, caret):
                self._hooks.announce("The task could not be opened for reading.")
        finally:
            lease.close()

    def stage_terminal_aside(self, question: str, review_current: Callable[[], bool]) -> None:
        """The terminal spelling opens the same dialog without sending."""
        self.ask_aside(starter=question, review_current=review_current)

    def ask_aside(
        self, *, starter: str = "", review_current: Callable[[], bool] | None = None
    ) -> None:
        if presenting(self):
            self._hooks.announce("Exit Presenting before opening a side question.")
            return
        from quill.core.ai.aside import AsideHistory
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.hosted_ai_aside import TITLE

        history = getattr(self, "_asides", None)
        if history is None:
            history = self._asides = AsideHistory()
        dialog = TaskAsideDialog(
            self,  # type: ignore[arg-type]
            runner=lambda: self._runner,
            transcript=lambda: self.transcript.GetValue(),  # type: ignore[attr-defined]
            history=history,
            announce=self._hooks.announce,
            submit=self._hooks.submit,
            starter=starter,
            review_current=review_current,
        )
        try:
            show_modal_dialog(dialog, TITLE)
        finally:
            dialog._cancel_pending()  # noqa: SLF001 - Close while busy stops it too
            dialog.Destroy()


class TaskAsideDialog(AsideDialog):
    """Ask Aside over a task: a separate read-only session on the task's engine."""

    def __init__(
        self,
        parent: wx.Window | None,
        *,
        runner: Callable[[], Any],
        transcript: Callable[[], str],
        history: Any,
        announce: Callable[[str], None],
        submit: Callable[..., None] | None = None,
        starter: str = "",
        review_current: Callable[[], bool] | None = None,
    ) -> None:
        from quill.core.ai.hosted_chat import Conversation

        self._task_runner = runner
        self._task_transcript = transcript
        self._submit = submit
        super().__init__(
            parent,
            None,
            Conversation(),
            history,
            announce,
            ceiling=0,
            starter=starter,
            review_current=review_current,
            about=(
                "A side question is sent to the AI doing this task, with the task so far, "
                "so it can answer about it. It may only read the project or files, never "
                "change, write or run anything, and every request to do more is refused. "
                "Neither the question nor the answer is added to the task, and asides are "
                "kept in this list only until the task window is closed."
            ),
        )

    def ask(self) -> None:
        from quill.core.ai.aside import start_task_aside

        if self.busy:
            self._announce("Still working. Escape stops.")
            return
        if not self._review_is_current():
            self._review_changed()
            return
        question = self.question.GetValue().strip()
        if not question:
            self._announce("Type a side question first.")
            return
        runner = self._task_runner()
        if runner is None:
            self._say_in_answer(NO_TASK_YET)
            return
        try:
            session = start_task_aside(runner, question, self._task_transcript())
        except Exception as error:  # noqa: BLE001 - an engine that will not start says why
            self._say_in_answer(str(error) or "The side question could not be asked.")
            return
        holder: dict[str, Any] = {"session": session}
        self._pending = holder
        self._announce("Working. Escape stops.")
        submit = self._submit or _thread_submit
        submit(
            "quill-ai-task-aside",
            lambda **_k: session.run(),
            on_success=lambda _n, result: wx.CallAfter(self._task_done, holder, question, result),
            on_failure=lambda _n, error: wx.CallAfter(
                self._failed, holder, str(error) or "The side question could not be answered."
            ),
        )

    def _task_done(self, holder: dict[str, Any], question: str, result: Any) -> None:
        if not self:
            return
        text = str(getattr(result, "final_text", "") or "").strip()
        if text:
            self._answered(holder, question, text)
        else:
            self._failed(holder, str(getattr(result, "error", "") or "") or NO_ANSWER)

    def _cancel_pending(self) -> bool:
        holder = self._pending
        if holder is None:
            return False
        self._pending = None
        try:
            holder["session"].cancel()
        except Exception:  # noqa: BLE001 - the answer is ignored either way
            pass
        return True


def _thread_submit(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
    from quill.ui.update_download import thread_submit

    thread_submit(name, work, on_success=on_success, on_failure=on_failure)
