"""The agent window's questions from the engine: a choice, or a typed answer.

Mixed into :class:`~quill.ui.agent_window.AgentWindow`. An engine may ask the
person something in the middle of a turn (GitHub Copilot's ``ask_user``).
Each is a native wx prompt through ``show_modal_dialog``, titled with the
connection actually asking, and a dismissed prompt is "chose not to answer",
never a guess. Codex's two question shapes (an elicitation form, a list of
questions) have no window here yet: the Codex engine declines them and says
so in one plain sentence (#2546, ``agent_task_words.form_declined``).

Moved out of ``agent_window.py`` unchanged on 2026-12-25 (GATE-11), so the
window keeps room for the calls that record its activity (#2576).
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Future, InvalidStateError
from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai.approvals import UserInputAnswer
from quill.core.ai.conversation_model import RecordKind
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.hosted_ai_dialogs import focus_on
from quill.ui.text_entry_field import text_entry_field

__all__ = ["AgentQuestionsMixin"]


class AgentQuestionsMixin:
    """``_present_user_input`` and the typed answer behind it."""

    _hooks: Any
    instruction: Any

    def _present_user_input(
        self,
        question: str,
        choices: tuple[str, ...],
        allow_freeform: bool,
        *,
        pending_item: Any = None,
        result_future: Future[UserInputAnswer | None] | None = None,
    ) -> UserInputAnswer | None:
        """Use native wx prompts for agent questions; never guess on dismissal.

        The title names the connection actually asking -- GitHub Copilot, Codex
        or the person's own AI -- not always Copilot (#3511).
        """
        asker = words.engine_name(self._hooks.connection)
        title = f"{asker} needs your answer"
        launcher = wx.Window.FindFocus()
        if launcher is None or not self.IsDescendant(launcher):
            launcher = self.instruction
        model = self._model  # type: ignore[attr-defined]
        record = model.open_request(RecordKind.QUESTION, question) if pending_item is None else None
        answer: UserInputAnswer | None = None
        self._notify_needs_you()
        try:
            if choices:
                options = list(choices)
                other_index = len(options) if allow_freeform else None
                if allow_freeform:
                    options.append("Enter a different answer")
                dialog = wx.SingleChoiceDialog(self, question, title, options)
                choose_freeform = False
                try:
                    apply_modal_ids(
                        dialog,
                        affirmative_id=wx.ID_OK,
                        affirmative_label="Choose answer",
                        cancel_id=wx.ID_CANCEL,
                        cancel_label="Cancel",
                    )
                    ok_button = dialog.FindWindow(wx.ID_OK)
                    if ok_button is not None:
                        ok_button.SetDefault()
                    result = show_modal_dialog(dialog, title, announce=self._say_in_front)
                    if result != wx.ID_OK:
                        return None
                    selection = dialog.GetSelection()
                    if selection < 0:
                        raise RuntimeError(f"The {asker} answer choice was not selected.")
                    if selection == other_index:
                        choose_freeform = True
                    else:
                        answer = UserInputAnswer(options[selection], was_freeform=False)
                finally:
                    dialog.Destroy()
                if choose_freeform:
                    answer = self._present_text_answer(question, title, asker)
                return answer
            if not allow_freeform:
                raise ValueError(f"{asker} requested input without choices or freeform answers.")
            answer = self._present_text_answer(question, title, asker)
            return answer
        finally:
            if record is not None:
                model.resolve_request(record.id, accepted=answer is not None)
            else:
                accepted = (
                    answer is not None and result_future is not None and not result_future.done()
                )
                try:
                    self._pending_done(  # type: ignore[attr-defined]
                        pending_item,
                        "Answered." if accepted else "Cancelled.",
                        accepted=accepted,
                        withdrawn=result_future is not None and result_future.done(),
                    )
                finally:
                    if result_future is not None:
                        try:
                            if not result_future.done():
                                result_future.set_result(answer if accepted else None)
                        except InvalidStateError:
                            pass  # Stop resolved the real future first.
            self._notice_answered()
            if self and not self.IsBeingDeleted():
                focus_on(self, launcher)
                if self.IsShown() and launcher and launcher.IsEnabled():
                    launcher.SetFocus()

    def _present_user_input_deferred(
        self,
        question: str,
        choices: tuple[str, ...],
        allow_freeform: bool,
        future: Future[UserInputAnswer | None],
    ) -> None:
        """Park the same real question while another window owns focus."""
        if future.done():
            return
        if not self:
            future.set_result(None)
            return
        item = self._pending_add(question, kind=RecordKind.QUESTION)  # type: ignore[attr-defined]
        self._notify_needs_you()  # type: ignore[attr-defined]

        def ask() -> None:
            if future.done():
                return
            try:
                self._present_user_input(
                    question, choices, allow_freeform, pending_item=item, result_future=future
                )
            except Exception:  # noqa: BLE001 - a broken presenter must release the actual waiter
                if not future.done():
                    future.set_result(None)
                self._pending_done(item, withdrawn=True)  # type: ignore[attr-defined]

        if self._can_present_now():  # type: ignore[attr-defined]
            ask()
        else:
            self._park(ask, item=item, done=future.done)  # type: ignore[attr-defined]

    def _present_document_review(self, review: Callable[[], bool], future: Future[bool]) -> None:
        """Park actual document review in the existing request ledger."""
        from quill.ui.agent_window_activity import REVIEW_REQUEST

        if future.done():
            return
        if not self:
            future.set_result(False)
            return
        item = self._pending_add(REVIEW_REQUEST)  # type: ignore[attr-defined]
        self._notify_needs_you()  # type: ignore[attr-defined]

        def ask() -> None:
            if future.done():
                return
            accepted = False
            try:
                accepted = bool(review()) and not future.done()
            except Exception:  # noqa: BLE001 - do not strand the actual worker
                accepted = False
            finally:
                try:
                    self._pending_done(  # type: ignore[attr-defined]
                        item,
                        "Reviewed." if accepted else "Not applied.",
                        accepted=accepted,
                        withdrawn=future.done(),
                    )
                finally:
                    try:
                        if not future.done():
                            future.set_result(accepted)
                    except InvalidStateError:
                        pass
                self._notice_answered()  # type: ignore[attr-defined]

        if self._can_present_now():  # type: ignore[attr-defined]
            ask()
        else:
            self._park(ask, item=item, done=future.done)  # type: ignore[attr-defined]

    def _present_text_answer(self, question: str, title: str, asker: str) -> UserInputAnswer | None:
        dialog = wx.TextEntryDialog(self, question, title)
        try:
            apply_modal_ids(
                dialog,
                affirmative_id=wx.ID_OK,
                affirmative_label="Submit answer",
                cancel_id=wx.ID_CANCEL,
                cancel_label="Cancel",
            )
            text = text_entry_field(dialog)
            if text is not None:
                text.SetHelpText(f"Type your answer. Cancel tells {asker} you chose not to answer.")
                text.SetFocus()
            ok_button = dialog.FindWindow(wx.ID_OK)
            if ok_button is not None:
                ok_button.SetDefault()
            result = show_modal_dialog(dialog, title, announce=self._say_in_front)
            if result != wx.ID_OK:
                return None
            return UserInputAnswer(dialog.GetValue(), was_freeform=True)
        finally:
            dialog.Destroy()
