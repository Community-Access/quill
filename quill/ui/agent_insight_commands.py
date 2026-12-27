"""Seeing what an AI task is doing, shared by QUILL and QUILL Lite.

A base of :class:`quill.ui.hosted_ai_commands.HostedAiMixin`, like Do a
Document Task, so both editors get every handler here from one place and
QUILL's adapter keeps having no commands of its own (rule 10).

* **What Shapes the AI** (#2538) opens the read-only inventory
  (:mod:`quill.ui.ai_shaping_window`): everything set up on this computer that
  changes what the AI does, and, apart from that, what the current task's
  latest turn was actually sent.
* **Agent Activity** (#2576) opens the current task as an outline
  with its queue of waiting requests (:mod:`quill.ui.agent_activity_window`).
* **Turn Status** (#2607) says where the current task stands,
  and only when asked.
* **Answer Waiting Request** (#2576), from the editor: focus goes
  to the oldest request an AI task is waiting on, which the reader then says.
  Pressed again there, it returns to the exact control it was pressed on.
  With nothing waiting it says so once. It never answers anything itself, and
  Safe Mode refuses it as it refuses the tasks.

:class:`TaskInsight` is the other half: what a task window asks of the app it
belongs to (``hooks.insight``). Every app with AI builds one, so the task
window's own buttons work in Radio or Cast as they do in the editors.

**The chords.** QUILL's leader, and no key in QUILL Lite:
``quill/core/keymap_agent_insight.py`` says what was measured and why they
are not the Alt+Shift digits they were for a day (those reopen recent files).
"""

from __future__ import annotations

from typing import Any

__all__ = ["AgentInsightCommandsMixin", "TaskInsight"]

_SHAPES_WINDOW = "shapes"
_ACTIVITY_WINDOW = "activity"
_ANSWER_COMMAND = "tools.ai_answer_waiting"

NO_TASK_OPEN = "No AI task is open."
#: Chords of commands that are not this module's, for a task window's own keys.
_OTHER_CHORDS = {"app.repeat_last_result": "F9"}
_TASK_PREFIX = "task"


class TaskInsight:
    """What a task window asks of its app, beyond running the task."""

    def __init__(self, owner: Any) -> None:
        self._owner = owner
        host = getattr(owner, "_ai_host", None)
        self._app_scope = host() if callable(host) else None

    def belongs_to_app(self, scope: Any) -> bool:
        """Identity, never a name or an equality comparison of two profiles."""
        return scope is not None and self._app_scope is scope

    def show_loaded(self, window: Any) -> None:
        """Open What Shapes the AI on what *window*'s latest turn was sent."""
        from quill.core.ai.shaping_inventory import LOADED

        self._owner._open_what_shapes(start=LOADED, window=window)

    def show_activity(self, window: Any, focus: str = "activity") -> None:
        """Open Agent Activity on *window*'s task (#2576)."""
        self._owner._open_agent_activity(window, focus, opened_by_task=True)

    def narration(self) -> str:
        """Outcomes, Steps or Quiet (#2607), as this app has it now."""
        from quill.ui.agent_window_narration import mode_for

        return mode_for(self._owner._ai_host())

    def set_narration(self, mode: str) -> None:
        from quill.ui.agent_window_narration import set_mode

        set_mode(self._owner._ai_host(), mode)

    def repeat_last(self) -> None:
        """Repeat Last Result, as the app's own F9 says it."""
        from quill.ui.activity_window import repeat_last_result

        repeat_last_result(self._owner)

    def chord_for(self, command_id: str) -> str:
        return str(self._owner._ai_chord(command_id))

    def cue(self, clip: str) -> None:
        """Play a sound-scheme event's clip through the app's own player (#2587)."""
        play = getattr(self._owner, "_ai_cue", None)
        if callable(play):
            play(clip)


class AgentInsightCommandsMixin:
    """What Shapes the AI, and the editor half of a task window's insight."""

    # -- the commands ---------------------------------------------------------- #

    def cmd_ai_what_shapes(self) -> None:
        """Open What Shapes the AI: what is set up, and what the task loaded."""
        self._open_what_shapes()

    def cmd_ai_agent_activity(self) -> None:
        """Open Agent Activity on the current task: its outline and what is waiting."""
        window = self._ai_current_task_window()
        if not window:
            self._announce(NO_TASK_OPEN)  # type: ignore[attr-defined]
            return
        self._open_agent_activity(window, "activity")

    def cmd_ai_answer_waiting(self) -> None:
        """Go to the oldest request an AI task is waiting on. Never answers it."""
        if self._ai_safe_mode():  # type: ignore[attr-defined]
            from quill.core.ai.connection_words import SAFE_MODE_ABOUT

            self._announce(SAFE_MODE_ABOUT)  # type: ignore[attr-defined]
            return
        from quill.core.ai.activity_stream import NOTHING_WAITING, oldest_waiting_queue

        windows = self._ai_waiting_task_windows()
        queue = oldest_waiting_queue([window.pending for window in windows])
        for window in windows:
            if queue is not None and window.pending is queue and queue.waiting():
                import wx

                from quill.ui.agent_presenting_output import REVIEW_HELD, presenting

                if presenting(window):
                    self._announce(REVIEW_HELD)  # type: ignore[attr-defined]
                    return
                self._open_agent_activity(window, "waiting", came_from=wx.Window.FindFocus())
                return
        self._announce(NOTHING_WAITING)  # type: ignore[attr-defined]

    def cmd_ai_find_open_tasks(self) -> None:
        """Find recorded messages across this app's currently open agent tasks."""
        from quill.ui.agent_live_task_search import find_open_agent_tasks

        find_open_agent_tasks(self)

    def cmd_ai_turn_status(self) -> None:
        """Say where the current AI task stands. Said only because it was asked for."""
        window = self._ai_current_task_window()
        self._announce(window.turn_status() if window else NO_TASK_OPEN)  # type: ignore[attr-defined]

    def _ai_chord(self, command_id: str) -> str:
        """The chord *command_id* answers to now, else its default."""
        from quill.core.keymap_agent_insight import default_bindings

        binding = getattr(self, "_binding_for", None)
        bound = binding(command_id) if callable(binding) else None
        return str(bound or default_bindings().get(command_id) or _OTHER_CHORDS.get(command_id, ""))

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

    def _ai_waiting_task_windows(self) -> list[Any]:
        """All live task windows in this exact app, not just this document."""
        from quill.ui.agent_views_host import agent_window_is_live, live_agent_windows

        host = getattr(self, "_ai_host", None)
        scope = host() if callable(host) else None

        def insight_for(window: Any) -> Any:
            return getattr(getattr(window, "_hooks", None), "insight", None)

        scoped = []
        for window in live_agent_windows():
            insight = insight_for(window)
            if isinstance(insight, TaskInsight) and insight.belongs_to_app(scope):
                scoped.append(window)

        found = []
        for window in self._ai_task_windows():
            if not agent_window_is_live(window):
                continue
            # Existing unscoped local routes remain local. A scoped native
            # window must still be registered to this exact app, even if the
            # editor's old dictionary has not received its close event yet.
            if isinstance(insight_for(window), TaskInsight) and scope is not None:
                if not any(window is other for other in scoped):
                    continue
            found.append(window)
        for window in scoped:
            if not any(window is other for other in found):
                found.append(window)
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

    # -- Agent Activity (#2576) ---------------------------------------------------- #

    def _ai_answer_chord(self) -> str:
        """Answer Waiting Request's chord as bound now, for the second press."""
        return self._ai_chord(_ANSWER_COMMAND)

    def _ai_activity_document(self, title: str, text: str) -> None:
        """Open the outline as a document. Written only now, because it was asked for."""
        from pathlib import Path

        folder = Path(self._ai_host().data_dir) / "ai-activity"  # type: ignore[attr-defined]
        folder.mkdir(parents=True, exist_ok=True)
        name = "".join(c if c.isalnum() else "-" for c in title).strip("-").lower() or "activity"
        path = folder / f"{name}.md"
        path.write_text(text, encoding="utf-8")
        self._ai_open_file(path)  # type: ignore[attr-defined]

    def _open_agent_activity(
        self, window: Any, focus: str, came_from: Any = None, *, opened_by_task: bool = False
    ) -> None:
        """Open (or raise) Agent Activity on *window*; *came_from* is where Go Back returns."""
        if not self._ai_switched_on():  # type: ignore[attr-defined]
            return
        from quill.ui.agent_activity_window import ActivityFrame, ActivityHooks

        windows = getattr(self, "_ai_windows", None) or {}
        already = windows.get(_ACTIVITY_WINDOW)
        if already and getattr(already, "task_window", None) is not window:
            already.Close()  # one Activity window, on the task that was asked for
            already = None

        def go_back() -> None:
            _return_focus(self.__dict__.get("_ai_activity_back"))

        self.__dict__["_ai_activity_back"] = came_from  # None: nowhere to go back to
        if already:
            already.refresh()
            already.show_list(focus)
        hooks = ActivityHooks(
            announce=self._announce,  # type: ignore[attr-defined]
            stream=lambda: window.stream,
            pending=lambda: window.pending,
            answer=window.answer_pending,
            status=window.turn_status,
            stop=window.stop,
            redirect=window.focus_instruction,
            open_document=self._ai_activity_document,
            go_back=go_back,
            can_go_back=lambda: bool(self.__dict__.get("_ai_activity_back")),
            task=str(window.GetTitle()),
            back_key=self._ai_answer_chord(),
        )

        def build() -> Any:
            frame = ActivityFrame(self._ai_parent(), hooks, focus=focus)  # type: ignore[attr-defined]
            frame.task_window = window
            window.attach_activity_frame(frame)
            return frame

        self._open_ai_window(_ACTIVITY_WINDOW, build)  # type: ignore[attr-defined]
        frame = (getattr(self, "_ai_windows", None) or {}).get(_ACTIVITY_WINDOW)
        if frame:
            frame.return_to = window if opened_by_task else None


def _return_focus(target: Any) -> None:
    """Go back to *target*: its window to the front, and focus on the control itself."""
    import wx

    if not target:
        return
    top = wx.GetTopLevelParent(target)
    if top:
        top.Raise()
    target.SetFocus()
