"""Run one slow call behind a progress dialog the user can cancel (#2678).

Describe Image and AI alt text sent a picture to a model that can take 90 s to
answer, behind a progress dialog with no Cancel: the window was held for the
whole wait with no Escape, no way out. The OCR flow already offered Cancel; this
gives the vision flows the same shape. The call runs on the shared task manager,
the dialog pumps the event loop while it waits, and Cancel (or Escape) simply
stops waiting: the answer, if it ever arrives, is dropped.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.off_thread import shared_task_manager

__all__ = ["run_cancellable"]


def run_cancellable(
    wx: Any,
    parent: Any,
    title: str,
    message: str,
    call: Callable[[], Any],
    *,
    submit: Callable[..., Any] | None = None,
) -> tuple[Any, BaseException | None, bool]:
    """Run ``call()`` on a worker; return ``(result, error, cancelled)``.

    The dialog has a Cancel button. After a cancel ``result`` is ``None`` and the
    worker's eventual answer is ignored.
    """
    state: dict[str, Any] = {"done": False, "result": None, "error": None}

    def work(**_kw: Any) -> None:
        try:
            result = call()
        except BaseException as exc:  # noqa: BLE001 - handed back to the caller
            state["error"] = exc
        else:
            state["result"] = result
        finally:
            state["done"] = True

    (submit or shared_task_manager().submit)(f"cancellable-{title}", work)
    progress = wx.ProgressDialog(
        title,
        message,
        maximum=100,
        parent=parent,
        style=wx.PD_APP_MODAL | wx.PD_ELAPSED_TIME | wx.PD_CAN_ABORT,
    )
    cancelled = False
    try:
        while not state["done"]:
            keep_going = progress.Pulse(message)[0]
            if not keep_going:
                cancelled = True
                break
            wx.MilliSleep(80)
            wx.SafeYield(parent, onlyIfNeeded=True)
    finally:
        progress.Destroy()
    if cancelled:
        return None, None, True
    return state["result"], state["error"], False
