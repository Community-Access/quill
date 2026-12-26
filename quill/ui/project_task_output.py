"""Existing project output/history and status presentation, separated for module size."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.ai import agent_task_words as task_words
from quill.core.ai import project_task_words as words
from quill.ui.agent_presenting_output import presenting, protected_text


class ProjectTaskOutputMixin:
    _hooks: Any
    _project_hooks: Any
    _runner: Any
    _granted: bool
    coach: Any
    status: Any

    def open_output(self) -> None:
        if presenting(self):
            self._hooks.announce("Exit Presenting before opening raw command output.")
            return
        output = getattr(self._runner, "last_output", None)
        if output is None or not Path(output).is_file():
            self._hooks.announce(words.NO_OUTPUT)
            return
        self._project_hooks.open_file(Path(output))

    def open_transcript(self) -> None:
        if presenting(self):
            self._hooks.announce("Exit Presenting before opening the task history file.")
            return
        runner = self._runner
        if runner is None or not runner.turns:
            self._hooks.announce(words.NO_TRANSCRIPT_YET)
            return
        runner.save_history()
        self._project_hooks.open_file(runner.history_path)

    def _set_status(self, state: str) -> None:
        hooks = self._project_hooks if hasattr(self, "_project_hooks") else None
        if hooks is None:
            super()._set_status(state)  # type: ignore[misc]
            return
        parts = [state] if state else []
        if self._granted:
            parts.append(task_words.GRANTS_STATUS)
        if self._bypass_on():  # type: ignore[attr-defined]
            parts.append(words.BYPASS_ON_STATUS)
        if self.coach.GetValue():
            parts.append(words.COACH_STATUS)
        self.status.SetValue(
            words.status_line(
                protected_text(self, hooks.connection),
                "Project hidden while presenting" if presenting(self) else hooks.project,
                protected_text(self, ". ".join(p.rstrip(".") for p in parts)),
            )
        )
