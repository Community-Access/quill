"""Real native minimize and return, not detached/background-window recreation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from weakref import ref

from quill.core.ai.agent_window_menu import MINIMIZE_TASK as MENU_LABEL
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, agent_window_is_live
from quill.ui.surface_lifetime import window_is_going

LABEL = "Minimize Task (Keep Running)"
HELP = (
    "Minimize this existing task window without stopping it. Return with its task command, "
    "Sessions, or the Windows taskbar. Close still stops the task."
)


class NativeTaskMinimize:
    """Weak window/control lease, exact registered model and a real owner thread."""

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
        self._parent = ref(window.GetParent())
        self._model = window._model
        self._key = window._runtime_key
        self._view = ref(window._views)
        self._focus = ref(window.instruction)
        self._modal_open = modal_open
        self._belongs = belongs

    def remember(self, control: Any) -> None:
        window = self._window()
        try:
            if window and control and self._belongs(control, window):
                self._focus = ref(control)
        except (AttributeError, RuntimeError, TypeError):
            pass  # an unavailable control is never substituted

    def _current(self, parent: Any) -> Any:
        window, owner, view = self._window(), self._owner(), self._view()
        try:
            if not (
                window
                and owner
                and view
                and parent
                and parent is self._parent()
                and window.GetParent() is parent
                and getattr(parent, "_quill_agent_runtime_owner", None) is owner
                and window._runtime_owner is owner
                and window._runtime_key == self._key
                and window._model is self._model
                and window._views is view
                and LIVE_AGENT_VIEWS.get(self._key) is view
                and agent_window_is_live(window, view)
                and not window_is_going(window)
                and not window_is_going(parent)
                and owner.host.owns_registered_model(self._key, self._model)
                and window.IsShown()
                and window.IsEnabled()
                and not presenting(window)
                and not presenting(parent)
                and not self._modal_open(window)
            ):
                return None
            origin = getattr(getattr(window, "_hooks", None), "editor_origin", None)
            if origin is not None and not origin.valid():
                return None
            # Structured Full editors have a pinned document target but no
            # native EditorOrigin menu receipt. Returning may show the same
            # existing task after a tab switch, but never an invalid lifetime.
            target = getattr(window._hooks, "document_target", None)
            if target is not None:
                lifetime = target.lifetime()
                if (
                    target.origin.parent() is not parent
                    or not target.origin.valid()
                    or not lifetime
                    or lifetime.IsBeingDeleted()
                ):
                    return None
            project = getattr(window, "_project_hooks", None)
            if project is not None and (
                not callable(project.current_project)
                or project.current_project() is not project.context_project
            ):
                return None
            # Full's existing explicit owner service can be protected independently
            # of a window. Never reveal a task under that real owner's policy.
            callback_owner = getattr(getattr(window._hooks, "announce", None), "__self__", None)
            if getattr(callback_owner, "frame", None) is parent and getattr(
                getattr(callback_owner, "_announcement_service", None), "presentation_active", False
            ):
                return None
        except (AttributeError, RuntimeError, KeyError, ValueError, TypeError):
            return None
        return window

    def minimize(self) -> bool:
        """Explicit active-window command: no Stop, Close, Hide or worker action."""
        window = self._current(self._parent())
        if window is None:
            return False
        try:
            if not window.IsActive() or window.IsIconized():
                return False
            voice = getattr(window._views, "_voice", None)
            if voice is not None and (
                voice.panel.capture.active or getattr(voice.continuous, "active", False)
            ):
                return False
            window.Iconize(True)
            return True
        except (AttributeError, RuntimeError, ValueError):
            return False

    def restore(self, parent: Any) -> bool:
        """Only a user-selected existing window, never a delayed focus callback."""
        return self._return_existing(parent, minimized_only=True)

    def _return_existing(
        self,
        parent: Any,
        *,
        minimized_only: bool,
        origin_current: Callable[[], bool] = lambda: True,
    ) -> bool:
        window = self._current(parent)
        if window is None or not origin_current():
            return False
        control = self._focus()

        def current() -> bool:
            return self._current(parent) is window and origin_current()

        try:
            if minimized_only and not window.IsIconized():
                return False
            # Capture the last native child before activation events can change it.
            if window.IsIconized():
                window.Iconize(False)
            if not current() or window.IsIconized():
                return False
            window.Raise()
            if (
                current()
                and control
                and self._belongs(control, window)
                and control.IsShownOnScreen()
                and control.IsEnabled()
            ):
                control.SetFocus()
            # If the saved child vanished, no replacement focus is guessed.
            return current() and not window.IsIconized()
        except (AttributeError, RuntimeError, ValueError):
            return False


def return_document_task(window: Any, editor: Any, announce: Callable[[str], None]) -> bool:
    """Return the existing native task only for the editor's exact current document."""
    from quill.ui.agent_native_draft import draft_lease
    from quill.ui.document_task_target import DocumentTaskTarget

    lease = getattr(window, "_native_task_minimize", None)
    target = getattr(getattr(window, "_hooks", None), "document_target", None)
    draft = draft_lease(window)

    def current() -> bool:
        try:
            host_getter = getattr(editor, "_ai_host", None)
            host = host_getter() if callable(host_getter) else None
            return bool(
                isinstance(target, DocumentTaskTarget)
                and getattr(window._hooks, "document_target", None) is target
                and target.origin.owner() is editor
                and target.current()
                and not window_is_going(target.lifetime())
                and draft is not None
                and draft.current()
                and not presenting(editor)
                and not presenting(host)
            )
        except (AttributeError, RuntimeError, TypeError):
            return False

    if isinstance(lease, NativeTaskMinimize) and current():
        if lease._return_existing(
            editor._ai_parent(), minimized_only=False, origin_current=current
        ):
            return True
        announce(
            "The current document task is unavailable while a dialog is active or it is closing."
        )
    else:
        announce(
            "This open task is not available for the current document. "
            "Return to its originating document or choose it explicitly in Sessions. "
            "Close the old task before opening a new document task."
        )
    return False


def return_minimized_task(window: Any, parent: Any, announce: Callable[[str], None]) -> bool:
    """True means the actual minimized task return was handled, even if refused."""
    lease = getattr(window, "_native_task_minimize", None)
    if not isinstance(lease, NativeTaskMinimize):
        return False
    try:
        if not window.IsIconized():
            return False
    except RuntimeError:
        announce("That task window is no longer available.")
        return True
    if not lease.restore(parent):
        announce("That minimized task is unavailable in this editor or while a dialog is active.")
    return True


def return_minimized_session(target: Any, source: Any) -> bool:
    """Explicit Sessions selection; stale/foreign/Presenting source cannot raise a task."""
    parent = None
    try:
        window = source.window
        if (
            agent_window_is_live(window, source)
            and LIVE_AGENT_VIEWS.get(source.model.session.id) is source
            and getattr(window, "_views", None) is source
            and not presenting(window)
        ):
            parent = window.GetParent()
    except (AttributeError, RuntimeError, KeyError):
        pass
    return return_minimized_task(target.window, parent, source._announce)


def minimize_help(window: Any) -> str:
    return (
        " F10, Down Arrow, M minimizes this task and keeps it running. Close still stops it."
        if isinstance(getattr(window, "_native_task_minimize", None), NativeTaskMinimize)
        else ""
    )


def install_task_minimize(window: Any, owner: Any) -> None:
    """The real owner-registered task window gets a keyboard-reachable View item."""
    import wx

    from quill.ui.external_change_timer import modal_window_open

    if not isinstance(window, wx.Frame) or not window.GetParent():
        return
    if not getattr(window, "_views", None) or not window._runtime_key:
        return
    bar = window.GetMenuBar()
    index = bar.FindMenu("View") if bar is not None else wx.NOT_FOUND
    if index == wx.NOT_FOUND:
        return
    lease = NativeTaskMinimize(
        window,
        owner,
        modal_open=modal_window_open,
        belongs=lambda control, frame: wx.GetTopLevelParent(control) is frame,
    )
    # Registration happens before Show. Only the exact existing owner and view
    # receive this native command; visibility is checked at action time.
    if (
        getattr(window.GetParent(), "_quill_agent_runtime_owner", None) is not owner
        or LIVE_AGENT_VIEWS.get(window._runtime_key) is not window._views
        or not owner.host.owns_registered_model(window._runtime_key, window._model)
    ):
        return
    window._native_task_minimize = lease

    def child_focus(event: Any) -> None:
        lease.remember(event.GetWindow())
        event.Skip()

    window.Bind(wx.EVT_CHILD_FOCUS, child_focus)
    item = bar.GetMenu(index).Append(wx.ID_ANY, MENU_LABEL, HELP)

    def minimize(_event: Any) -> None:
        lease.remember(wx.Window.FindFocus())
        if not lease.minimize():
            window._hooks.announce("Dismiss dialogs or stop listening before minimizing this task.")

    window.Bind(wx.EVT_MENU, minimize, item)
