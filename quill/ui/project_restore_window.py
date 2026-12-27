"""Explicit direct-send evidence support; no executable restoration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai.conversation_model import Record
from quill.core.ai.restore_identity import DirectRestoreLaunch, TurnAnchor


class ProjectRestoreWindowMixin:
    _model: Any
    _runner: Any
    _direct_restore_anchor: TurnAnchor | None = None

    _start: Callable[..., None]

    def _start_direct_restore(self, instruction: str, record: Record) -> None:
        # The explicit direct idle Send route passes the record it just created.
        launch = DirectRestoreLaunch(self._model, record, self._model.session.id)
        self._start(instruction, direct_restore=launch)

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
