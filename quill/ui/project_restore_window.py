"""Explicit direct-send evidence support; no executable restoration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai import agent_release_scope
from quill.core.ai.conversation_model import ConversationModel, Record, RecordKind, RecordState
from quill.core.ai.restore_identity import DirectRestoreLaunch, TurnAnchor, turn_anchor


class ProjectRestoreWindowMixin:
    _model: Any
    _runner: Any
    _views: Any
    _hooks: Any
    _direct_restore_anchor: TurnAnchor | None = None

    _start: Callable[..., None]

    def _start_direct_restore(self, instruction: str, record: Record) -> None:
        # The explicit direct idle Send route passes the record it just created.
        launch = DirectRestoreLaunch(self._model, record, self._model.session.id)
        self._start(instruction, direct_restore=launch)

    def _remember_direct_restore(self, anchor: TurnAnchor | None) -> None:
        self._direct_restore_anchor = anchor
        if anchor is not None and agent_release_scope.released(
            agent_release_scope.PreviewFeature.RESTORE
        ):
            self._views.answer.set_restore_review(self._review_restore_readiness)
            guided = getattr(self._views, "_panels", {}).get("guided")
            if guided is not None:
                guided.install_restore_review(
                    self._review_restore_readiness, self._guided_restore_available
                )

    def _guided_restore_available(
        self, model: ConversationModel, session_id: str, identity: str
    ) -> bool:
        """The displayed answer must belong to an actual settled direct-turn receipt."""
        from quill.core.ai.project_task import ProjectTaskRunner

        if not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE):
            return False
        if self._model is not model or model.session.id != session_id:
            return False
        runner = self._runner
        current = self._project_hooks.current_project
        if not isinstance(runner, ProjectTaskRunner) or not callable(current):
            return False
        try:
            if current() is not runner.project:
                return False
            record = model.record(identity)
            if record.kind is not RecordKind.ANSWER or record.state is not RecordState.DONE:
                return False
            turn = next(row for row in model.turns if row.number == record.turn)
            anchor = turn_anchor(model, turn)
            if anchor is None or not any(row is record for row in turn.records):
                return False
            matches = tuple(item for item in runner.restore_evidence if item.anchor == anchor)
            return (
                len(matches) == 1
                and matches[0].closed
                and matches[0].complete
                and matches[0].provenance is not None
            )
        except (KeyError, StopIteration, RuntimeError, ValueError):
            return False

    def _review_restore_readiness(self, identity: str, selected: Callable[[], bool]) -> None:
        import wx

        from quill.core.ai.chat_navigation import ChatMessage
        from quill.ui.ai_conversation_tools import read_message_as_text
        from quill.ui.project_restore_review import begin_restore_review
        from quill.ui.update_download import thread_submit

        begin_restore_review(
            self,
            identity,
            selected,
            submit=self._hooks.submit or thread_submit,
            post=wx.CallAfter,
            show=lambda text: read_message_as_text(
                self, ChatMessage(1, 1, "Restore readiness", text)
            ),
        )

    def _invalidate_direct_restore(self) -> None:
        anchor = getattr(self, "_direct_restore_anchor", None)
        if anchor is not None and self._runner is not None:
            self._runner.invalidate_restore_evidence(anchor)
        self._direct_restore_anchor = None

    def _steer_text(self, text: str) -> bool:
        accepted = super()._steer_text(text)  # type: ignore[misc]
        if accepted:
            self._invalidate_direct_restore()
        return accepted
