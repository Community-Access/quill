"""Return to the same existing idle native task and control, not a detached task."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from weakref import ref

from quill.core.ai.idle_task_revisit import IdleTaskRevisit
from quill.ui.agent_presenting_output import presenting


@dataclass(frozen=True, slots=True, eq=False)
class _ViewIdentity:
    """Temporary exact native identities; equality never guesses from labels."""

    runner: object
    approval: object
    bridge: object
    control: object

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, _ViewIdentity)
            and self.runner is other.runner
            and self.approval is other.approval
            and self.bridge is other.bridge
            and self.control is other.control
        )


class NativeIdleTaskView:
    """Registry retains weak native references, never a replacement window."""

    def __init__(
        self,
        window: Any,
        owner: Any,
        *,
        modal_open: Callable[[Any], bool],
        belongs: Callable[[Any, Any], bool],
    ) -> None:
        self._window = ref(window)
        self._owner = ref(owner)
        self._model = window._model
        self._key = window._runtime_key
        self._modal_open = modal_open
        self._belongs = belongs
        self._last_focus = ref(window.instruction)

    def remember(self, control: Any) -> None:
        window = self._window()
        try:
            if window and control and self._belongs(control, window):
                self._last_focus = ref(control)
        except (RuntimeError, TypeError):
            pass  # a child disappearing does not become a replacement focus target

    def stamp(self) -> _ViewIdentity:
        window = self._window()
        return _ViewIdentity(
            getattr(window, "_runner", None),
            getattr(window, "_approval", None),
            getattr(window, "_host_bridge", None),
            self._last_focus(),
        )

    def available(self) -> bool:
        window = self._window()
        owner = self._owner()
        control = self._last_focus()
        try:
            return bool(
                window
                and owner
                and control
                and not window.IsBeingDeleted()
                and window.IsShownOnScreen()
                and not window.IsIconized()
                and window.IsEnabled()
                and not presenting(window)
                and not self._modal_open(window)
                and window._runtime_owner is owner
                and window._runtime_key == self._key
                and window._model is self._model
                and not window._running
                and not window._held
                and not window._plan_review_waiting()
                and not getattr(window, "_pending_model_ids", None)
                and not getattr(window, "_parked", None)
                and not getattr(window, "_present_next", None)
                and not getattr(window, "_answering_one", False)
                and not getattr(window, "_restore_review_pending", None)
                and not getattr(window, "_queue", None)
                and self._belongs(control, window)
                and control.IsShownOnScreen()
                and control.IsEnabled()
            )
        except (AttributeError, RuntimeError, ValueError):
            return False

    def focus_existing(self) -> bool:
        if not self.available():
            return False
        window = self._window()
        control = self._last_focus()
        try:
            # No Show, destroy/recreate, reset, SetValue, selection or task action.
            window.Raise()
            control.SetFocus()
            return True
        except (AttributeError, RuntimeError):
            return False


def install_idle_task_revisit(window: Any, owner: Any) -> None:
    """Actual task owner installs a separate explicit View command."""
    import wx

    from quill.ui.dialog_contract import show_modal_dialog
    from quill.ui.external_change_timer import modal_window_open

    registry = getattr(owner, "idle_revisit", None)
    if not isinstance(window, wx.Frame) or not isinstance(registry, IdleTaskRevisit):
        return  # injected nonnative task controllers do not acquire window authority
    bar = window.GetMenuBar()
    index = bar.FindMenu("View") if bar is not None else wx.NOT_FOUND
    if index == wx.NOT_FOUND:
        return
    view = NativeIdleTaskView(
        window,
        owner,
        modal_open=modal_window_open,
        belongs=lambda child, parent: wx.GetTopLevelParent(child) is parent,
    )
    registry.register(
        window._model,
        available=view.available,
        focus_existing=view.focus_existing,
        view_revision=view.stamp,
    )

    def child_focus(event: Any) -> None:
        view.remember(event.GetWindow())
        event.Skip()

    window.Bind(wx.EVT_CHILD_FOCUS, child_focus)
    menu = bar.GetMenu(index)
    from quill.core.ai.agent_window_menu import RETURN_TO_IDLE_TASK

    item = menu.Append(
        wx.ID_ANY,
        RETURN_TO_IDLE_TASK,
        "Choose another visible idle task of this same owner and return to its last control. "
        "No task is started, resumed or reopened from disk.",
    )
    announce = window._hooks.announce

    def choose(_event: Any) -> None:
        if not view.available() or not window.IsActive():
            announce(
                "Finish or dismiss the current task or dialog before returning to an idle task."
            )
            return
        choices = registry.choices(window._model)
        if not choices:
            announce("No other visible idle task is open in this editor owner.")
            return
        dialog = wx.SingleChoiceDialog(
            window,
            "Choose an existing idle task in this editor. No task starts or resumes.",
            "Return to Open Idle Task",
            [choice.label for choice in choices],
        )
        try:
            selected = (
                dialog.GetSelection()
                if show_modal_dialog(dialog, "Return to Open Idle Task") == wx.ID_OK
                else wx.NOT_FOUND
            )
        finally:
            dialog.Destroy()
        if not 0 <= selected < len(choices):
            return

        def return_now() -> None:
            if not window or window.IsBeingDeleted() or not window.IsActive():
                return
            if not registry.revisit(window._model, choices[selected], owner_confirmed=True):
                announce("The selected idle task changed or closed. Nothing was reopened.")

        # Only the explicit chooser's OK schedules this one owner-thread focus action.
        wx.CallAfter(return_now)

    window.Bind(wx.EVT_MENU, choose, item)
    window._idle_revisit_installed = True
    from quill.ui.native_task_minimize import install_task_minimize

    install_task_minimize(window, owner)
