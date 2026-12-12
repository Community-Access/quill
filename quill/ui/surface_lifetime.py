"""One lifetime token per window, invalidated when the window is destroyed (F-02).

``TaskManager.submit(..., ui_lifetime=token)`` suppresses a task's success,
failure and progress delivery once the token is invalidated. The shared guard
existed (84de01d); what was missing was adoption. A dialog that started a search
and was closed before the answer arrived still had the answer delivered --
into controls that were gone (a logged ``RuntimeError``, at best) or as an
announcement about a window the listener had already left.

:func:`lifetime_for` gives a window one token, created on first use and
invalidated by that window's own ``EVT_WINDOW_DESTROY``. Every task a window
starts passes it, and nothing it started can speak or touch a control after the
window is gone. The worker still runs to completion and its result is still
retained by the task manager; only the UI delivery is dropped, which is exactly
the contract ``UiLifetimeToken`` documents.

A window that is hidden rather than destroyed (a peer window reused across
openings) keeps its token alive, deliberately: its controls still exist.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.stability.task_manager import UiLifetimeToken

__all__ = [
    "SurfaceTasks",
    "destroy_event_matches",
    "lifetime_for",
    "stop_timer_on_destroy",
    "surface_tasks",
]


def destroy_event_matches(event: Any, window: Any, window_id: int | None) -> bool:
    """wx may return a fresh Python wrapper during destruction; use its stable ID."""
    get_id = getattr(event, "GetId", None)
    if window_id is not None and callable(get_id):
        return bool(get_id() == window_id)
    get_window = getattr(event, "GetWindow", None)
    return (get_window() if callable(get_window) else event.GetEventObject()) is window


class SurfaceTasks:
    """A window's view of the app's task manager: every task it starts is tied
    to the window's lifetime.

    Adoption is one line per surface -- ``self._task_manager =
    SurfaceTasks(task_manager, lambda: self.dialog)`` -- rather than a keyword
    at every call, so a call added later cannot forget it. *window* is a getter
    because a surface usually stores its task manager before it builds its
    window; the token is looked up when a task is submitted, by which time the
    window exists. Everything other than ``submit`` passes straight through.
    """

    def __init__(self, manager: Any, window: Callable[[], Any]) -> None:
        self._manager = manager
        self._window = window

    def submit(self, name: str, func: Callable[..., Any], **kwargs: Any) -> Any:
        window = self._window()
        if window is not None:
            # The window's own token is checked here, at delivery, rather than
            # handed to the manager: a result the manager drops is gone without
            # trace, and a result that outlived its window is still a result
            # (qc.md F-02) -- it goes to Activity instead of into the window.
            # An explicit token from the caller is passed through untouched.
            token = kwargs.get("ui_lifetime") or lifetime_for(window)
            title = _title_of(window) or name
            # A top-level window is destroyed at the next idle after Destroy(),
            # and EVT_WINDOW_DESTROY only fires then; a result arriving in that
            # gap would still be delivered. So each callback also checks, at
            # delivery, that the window has not started going.
            for key in ("on_success", "on_failure", "on_progress"):
                callback = kwargs.get(key)
                if callback is not None:
                    kwargs[key] = _while_alive(window, callback, token=token, kind=key, title=title)
        return self._manager.submit(name, func, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._manager, name)

    def __bool__(self) -> bool:
        return self._manager is not None


def window_is_going(window: Any) -> bool:
    """True once *window* is destroyed or queued for destruction."""
    try:
        if not window:
            return True
        being_deleted = getattr(window, "IsBeingDeleted", None)
        if callable(being_deleted) and being_deleted():
            return True
        # Destroy() on a top-level window only schedules it: the app knows.
        import wx

        app = wx.GetApp()
        scheduled = getattr(app, "IsScheduledForDestruction", None)
        try:
            return bool(callable(scheduled) and scheduled(window))
        except TypeError:
            return False  # not a wx object (a test's stand-in): nothing to ask
    except RuntimeError:
        return True


def _title_of(window: Any) -> str:
    try:
        return str(window.GetTitle() or "")
    except Exception:  # noqa: BLE001 - a window that cannot say its title has none
        return ""


def _while_alive(
    window: Any,
    callback: Callable[..., Any],
    *,
    token: Any = None,
    kind: str = "",
    title: str = "",
) -> Callable[..., Any]:
    def guarded(*args: Any) -> Any:
        gone = window_is_going(window) or (token is not None and not token.is_alive)
        if gone:
            if kind in ("on_success", "on_failure"):
                _record_outlived(
                    title, failed=kind == "on_failure", payload=args[-1] if args else None
                )
            return None
        return callback(*args)

    return guarded


def _record_outlived(title: str, *, failed: bool, payload: Any) -> None:
    """A result whose window had closed: reviewable in Activity, never spoken."""
    from quill.core import activity

    what = title or "A window"
    if failed:
        summary = f"{what}: its background work failed after the window closed."
        reason = f"It reported {type(payload).__name__}." if payload is not None else ""
        outcome = activity.FAILED
    else:
        summary = f"{what}: its background work finished after the window closed."
        reason = ""
        outcome = activity.COMPLETED
    activity.LOG.record(
        activity.ActionResult(
            action="background",
            object_name=what,
            outcome=outcome,
            summary=summary,
            reason=reason,
            importance=activity.REVIEW,
        )
    )


def surface_tasks(manager: Any, window: Callable[[], Any]) -> Any:
    """*manager* wrapped for a window, or ``None`` when there is no manager.

    ``None`` stays ``None`` so the ``host._task_manager is None`` checks the
    surfaces already make keep meaning "no background work here".
    """
    if manager is None:
        return None
    return SurfaceTasks(manager, window)


def stop_timer_on_destroy(window: Any, timer: Any) -> Callable[[], None]:
    """Stop *timer* when *window*, its owner, is destroyed.

    The returned function removes this binding when a short-lived timer finishes.

    wx never stops a timer for its owner. A close handler usually does, but any
    path that destroys the window without closing it (a test's ``Destroy()``,
    ``wx.Exit``) leaves the timer armed, and its next tick calls ``ProcessEvent``
    on freed memory: an access violation in no module at all, however long
    after. That was the 2026-10-13 suite crash, five minutes after a Beacon
    fixture let a 300-second sync timer go. Bind this beside the timer's own
    ``Bind(EVT_TIMER, ...)`` so the two cannot drift apart.
    """
    try:
        import wx

        get_id = getattr(window, "GetId", None)
        window_id = get_id() if callable(get_id) else None

        def on_destroy(event: Any) -> None:
            event.Skip()
            # Children send their own destroy events up; only the owner's counts.
            if destroy_event_matches(event, window, window_id):
                try:
                    timer.Stop()
                except RuntimeError:
                    pass  # the timer's own wrapper went first: it cannot fire

        window.Bind(wx.EVT_WINDOW_DESTROY, on_destroy)

        def detach() -> None:
            window.Unbind(wx.EVT_WINDOW_DESTROY, handler=on_destroy)

        return detach
    except Exception:  # noqa: BLE001 - a fake window in a test has no events
        return lambda: None


_ATTR = "_quill_ui_lifetime"


def lifetime_for(window: Any) -> UiLifetimeToken:
    """The token for *window*, invalidated when *window* is destroyed."""
    token = getattr(window, _ATTR, None)
    if isinstance(token, UiLifetimeToken):
        return token
    token = UiLifetimeToken()
    try:
        setattr(window, _ATTR, token)
    except Exception:  # noqa: BLE001 - a window that refuses attributes still gets a token
        return token
    try:
        import wx

        get_id = getattr(window, "GetId", None)
        window_id = get_id() if callable(get_id) else None

        def on_destroy(event: Any) -> None:
            # Children are destroyed too and send their own events up; only the
            # window's own destruction ends its lifetime.
            if destroy_event_matches(event, window, window_id):
                token.invalidate()
            event.Skip()

        window.Bind(wx.EVT_WINDOW_DESTROY, on_destroy)
    except Exception:  # noqa: BLE001 - a fake window in a test has no events
        pass
    return token
