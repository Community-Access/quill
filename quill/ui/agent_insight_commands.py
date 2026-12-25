"""Seeing what an AI task is doing, shared by QUILL and QUILL Lite.

A base of :class:`quill.ui.hosted_ai_commands.HostedAiMixin`, like Do a
Document Task, so both editors get every handler here from one place and
QUILL's adapter keeps having no commands of its own (rule 10).

* **What Shapes the AI** (Alt+Shift+4, #2538) opens the read-only inventory
  (:mod:`quill.ui.ai_shaping_window`): everything set up on this computer that
  changes what the AI does, and, apart from that, what the current task's
  latest turn was actually sent.

:class:`TaskInsight` is the other half: what a task window asks of the app it
belongs to (``hooks.insight``). Every app with AI builds one, so the task
window's own buttons work in Radio or Cast as they do in the editors.

**The chords.** Measured on 2026-12-25 against ``DEFAULT_KEYMAP``,
``DEFAULT_ALIASES`` and QUILL Lite's command table: Alt+Shift+1 to Alt+Shift+8
are free in both editors, are not AltGr, and are nothing in Word. Each takes
the digit of the Ctrl chord it sits beside: Alt+Shift+4 next to Choose Your AI
(Ctrl+4).
"""

from __future__ import annotations

from typing import Any

__all__ = ["AgentInsightCommandsMixin", "TaskInsight"]

_SHAPES_WINDOW = "shapes"
_TASK_PREFIX = "task"


class TaskInsight:
    """What a task window asks of its app, beyond running the task."""

    def __init__(self, owner: Any) -> None:
        self._owner = owner

    def show_loaded(self, window: Any) -> None:
        """Open What Shapes the AI on what *window*'s latest turn was sent."""
        from quill.core.ai.shaping_inventory import LOADED

        self._owner._open_what_shapes(start=LOADED, window=window)


class AgentInsightCommandsMixin:
    """What Shapes the AI, and the editor half of a task window's insight."""

    # -- the commands ---------------------------------------------------------- #

    def cmd_ai_what_shapes(self) -> None:
        """Open What Shapes the AI: what is set up, and what the task loaded."""
        self._open_what_shapes()

    # -- the task windows ------------------------------------------------------- #

    def _ai_task_windows(self) -> list[Any]:
        """Every open task window of this app: the project's first, then the rest."""
        found: list[Any] = []
        project = getattr(self, "_ai_project_window", None)
        window = project() if callable(project) else None
        if window:
            found.append(window)
        for name, other in (getattr(self, "_ai_windows", None) or {}).items():
            if str(name).split(":", 1)[0] == _TASK_PREFIX and other and other not in found:
                found.append(other)
        return found

    def _ai_current_task_window(self) -> Any:
        """The task this app means by "the current task": a running one first."""
        windows = self._ai_task_windows()
        for window in windows:
            if getattr(window, "_running", False):
                return window
        return windows[0] if windows else None

    def _ai_insight(self) -> TaskInsight:
        """This window's :class:`TaskInsight`, made once."""
        insight = self.__dict__.get("_ai_task_insight")
        if insight is None:
            insight = TaskInsight(self)
            self.__dict__["_ai_task_insight"] = insight
        return insight

    # -- What Shapes the AI (#2538) ---------------------------------------------- #

    def _ai_shaping_request(self) -> Any:
        from pathlib import Path

        from quill.core.ai.shaping_inventory import InventoryRequest

        host = self._ai_host()  # type: ignore[attr-defined]
        service = getattr(host, "ai_service", None)
        document = getattr(self, "_ai_document_path", None)
        project = getattr(self, "_ai_project", None)
        return InventoryRequest(
            data_dir=Path(host.data_dir),
            settings=getattr(host, "settings", None),
            document_path=document() if callable(document) else None,
            project=project() if callable(project) else None,
            connection=str(getattr(service, "connection_in_use", "") or ""),
        )

    def _open_what_shapes(self, start: str = "", window: Any = None) -> None:
        """Open (or raise) the inventory; *window* pins the loaded list to one task."""
        if not self._ai_switched_on():  # type: ignore[attr-defined]
            return
        from quill.core.ai import shaping_inventory as inventory
        from quill.ui.ai_shaping_window import ShapingFrame, ShapingHooks

        self._ai_shapes_target = window

        def available() -> list[Any]:
            return inventory.available_rows(self._ai_shaping_request())

        def loaded() -> list[Any]:
            target = getattr(self, "_ai_shapes_target", None) or self._ai_current_task_window()
            load = target.task_load() if target and hasattr(target, "task_load") else None
            return [*inventory.loaded_rows(load), *inventory.compaction_rows()]

        hooks = ShapingHooks(
            announce=self._announce,  # type: ignore[attr-defined]
            available=available,
            loaded=loaded,
            open_file=self._ai_open_file,  # type: ignore[attr-defined]
        )
        already = (getattr(self, "_ai_windows", None) or {}).get(_SHAPES_WINDOW)
        if already:
            already.refresh()
            already.show_scope(start)
        self._open_ai_window(  # type: ignore[attr-defined]
            _SHAPES_WINDOW,
            lambda: ShapingFrame(self._ai_parent(), hooks, start=start),  # type: ignore[attr-defined]
        )
        frame = (getattr(self, "_ai_windows", None) or {}).get(_SHAPES_WINDOW)
        if frame:
            frame.return_to = window  # closing goes back to the task that asked
