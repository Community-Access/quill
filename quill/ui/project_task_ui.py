"""What a project task asks of its window, from the engine's worker thread.

:class:`ProjectWindowUi` is the port :class:`~quill.core.ai.project_task.ProjectTaskRunner`
talks to: questions that wait for the person (a review, a command approval,
Keep Waiting, Continue) and news that fills the conversation in. It was the
first hundred lines of :mod:`quill.ui.project_task_window`, and moved here on
2026-12-25 when that module reached its size cap (GATE-11): the window is the
wx surface, this is the thread boundary, and each reads better alone.

Nothing here opens a window of its own. Each question is handed to
:meth:`ProjectTaskWindow.present <quill.ui.project_task_window.ProjectTaskWindow.present>`,
which decides when the person is there to be asked (code.md 5.3).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import wx

from quill.core.ai.activity_stream import PendingItem
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)

if TYPE_CHECKING:
    from quill.core.ai.project_diagnostics import ProblemRun
    from quill.ui.project_task_window import ProjectTaskWindow

__all__ = ["ProjectWindowUi"]


@dataclass(frozen=True, slots=True)
class _ReviewIdentity:
    model: ConversationModel
    session_id: str
    record_ids: tuple[str, ...]
    item: PendingItem
    item_id: int


class _Waiting:
    """One question the task is waiting on, held until the person is in the window."""

    def __init__(
        self,
        ask: Callable[[], Any],
        default: Any,
        sentence: str = "",
        *,
        changes: Any = None,
    ) -> None:
        self.ask = ask
        self.default = default
        #: The request in one sentence, and its row in Agent Activity (#2576).
        self.sentence = sentence
        self.item: Any = None
        self.changes = changes
        self.model_change_ids: list[str] = []
        self.review_identity: _ReviewIdentity | None = None
        self.future: Future[Any] = Future()

    def answer(self, value: Any) -> None:
        if not self.future.done():
            self.future.set_result(value)


class ProjectWindowUi:
    """What :class:`~quill.core.ai.project_task.ProjectTaskRunner` asks of the window.

    Every method is called on the engine's worker; each one hands its work to
    the UI thread with ``wx.CallAfter``, and the ones that need an answer wait
    for it -- or for Stop, which answers every waiting question with "no".
    """

    def __init__(self, window: ProjectTaskWindow) -> None:
        self._window = window
        self._lock = threading.Lock()
        self._waiting: list[_Waiting] = []
        self._cancelled = False

    # -- answers ---------------------------------------------------------------- #

    def _ask(
        self,
        ask: Callable[[], Any],
        default: Any,
        sentence: str = "",
        *,
        changes: Any = None,
    ) -> Any:
        waiting = _Waiting(ask, default, sentence, changes=changes)
        with self._lock:
            if self._cancelled:
                return default
            self._waiting.append(waiting)
        wx.CallAfter(self._window.present, waiting)
        try:
            return waiting.future.result()
        finally:
            with self._lock:
                if waiting in self._waiting:
                    self._waiting.remove(waiting)

    def bind_review(self, waiting: _Waiting, model: ConversationModel) -> None:
        """Capture the actual newly presented request, never infer it from a file name."""
        if waiting.changes is not None and waiting.item is not None:
            waiting.review_identity = _ReviewIdentity(
                model,
                model.session.id,
                tuple(waiting.model_change_ids),
                waiting.item,
                waiting.item.id,
            )

    def pending_review_item(self, model: ConversationModel, record_id: str) -> PendingItem | None:
        """Match the selected file to exactly one still-live review in this worker bridge."""
        window = self._window
        if model is not window._model or model.session.state is not SessionState.NEEDS_YOU:
            return None
        try:
            record = model.record(record_id)
        except KeyError:
            return None
        change = model.change_for(record_id)
        if record.kind is not RecordKind.FILE_CHANGE or record.state is not RecordState.PENDING:
            return None
        if change is None or change.accepted is not None:
            return None
        with self._lock:
            if self._cancelled:
                return None
            waiting_reviews = tuple(self._waiting)
        matches = []
        for waiting in waiting_reviews:
            identity = waiting.review_identity
            if (
                identity is None
                or identity.model is not model
                or identity.session_id != model.session.id
                or record_id not in identity.record_ids
                or identity.record_ids != tuple(waiting.model_change_ids)
                or identity.item is not waiting.item
                or identity.item.id != identity.item_id
                or not identity.item.waiting
                or waiting.future.done()
                or waiting.changes is None
                or len(identity.record_ids) != len(waiting.changes.files)
                or not any(item is identity.item for item in window.pending.waiting())
            ):
                continue
            file = waiting.changes.files[identity.record_ids.index(record_id)]
            if (
                file.path == change.path
                and str(file.kind) == change.kind
                and len(file.hunks) == len(change.hunks)
                and all(
                    (live.old_start, tuple(live.old), tuple(live.new))
                    == (stored.old_line_no, stored.old_lines, stored.new_lines)
                    for live, stored in zip(file.hunks, change.hunks, strict=True)
                )
            ):
                matches.append(identity.item)
        return matches[0] if len(matches) == 1 else None

    def review_selected(self, model: ConversationModel, record_id: str) -> bool:
        """Open the broker's existing review dialog, not an acceptance or write."""
        from quill.ui.agent_presenting_output import presenting

        window = self._window
        if (
            not window
            or not window._running
            or not window.IsActive()
            or presenting(window)
            or getattr(window._views.look, "look", None) != "changes"
            or getattr(window, "_explicit_presenting", None) is not None
            or getattr(window, "_answering_one", False)
            or any(
                isinstance(dialog, wx.Dialog) and dialog.IsModal()
                for dialog in wx.GetTopLevelWindows()
            )
        ):
            return False
        item = self.pending_review_item(model, record_id)
        if item is None:
            return False
        # The actual answer_pending path revalidates the parked entry/future and
        # presents its original dialog. Neither this method nor the reader marks
        # a hunk, chooses Apply, answers the worker, or writes a file.
        window.answer_pending(item)
        return True

    def cancel(self) -> None:
        """Stop: every question still waiting is answered with its default."""
        with self._lock:
            self._cancelled = True
            pending = list(self._waiting)
        for waiting in pending:
            waiting.answer(waiting.default)

    def reset(self) -> None:
        with self._lock:
            self._cancelled = False

    def review(self, changes: Any) -> bool:
        from quill.ui.agent_window_activity import REVIEW_REQUEST
        from quill.ui.project_review_dialog import review_project_changes

        window = self._window
        accepted = bool(
            self._ask(
                lambda: review_project_changes(window, changes, window.announce),
                False,
                REVIEW_REQUEST,
                changes=changes,
            )
        )
        if not accepted:
            changes.reject_all()  # Reject All, or Stop while it waited: nothing is written
        return accepted

    def approve_command(self, assessment: Any, question: str) -> str:
        from quill.ui.project_command_dialog import ask_command

        ask = lambda: ask_command(self._window, assessment, question)  # noqa: E731
        return str(self._ask(ask, "deny", question))

    def keep_waiting(self, seconds: float) -> bool:
        from quill.ui.project_command_dialog import ask_keep_waiting

        sentence = f"A command has run for {int(seconds)} seconds. Keep waiting?"
        return bool(self._ask(lambda: ask_keep_waiting(self._window, seconds), False, sentence))

    def keep_going(self, steps: int, question: str = "") -> bool:
        from quill.ui.dialog_contract import show_message_box

        text = question or f"The task stopped after {steps} steps. Continue?"
        return bool(
            self._ask(
                lambda: show_message_box(text, "Continue?", wx.YES_NO, self._window) == wx.YES,
                False,
                text,
            )
        )

    # -- news -------------------------------------------------------------------- #

    def plan_ready(self, steps: list[str]) -> None:
        wx.CallAfter(self._window.show_plan, list(steps))

    def note(self, text: str) -> None:
        wx.CallAfter(self._window.write, text)

    def command_done(self, sentence: str, output: Path, ok: bool) -> None:
        wx.CallAfter(self._window.command_finished, sentence, output, ok)

    def command_report(self, run: ProblemRun | None) -> None:
        wx.CallAfter(self._window.show_problem_run, run)

    def files_changed(self, paths: list[Path]) -> None:
        wx.CallAfter(self._window.files_were_changed, list(paths))

    def edit_applied(self, sentence: str) -> None:
        wx.CallAfter(self._window.edit_applied, sentence)

    def budget_notice(self, sentence: str) -> None:
        wx.CallAfter(self._window.budget_notice, sentence)
