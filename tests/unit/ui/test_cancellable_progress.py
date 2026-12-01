"""#2678: Describe Image / AI alt text can be cancelled instead of holding the window."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

from quill.ui.cancellable_progress import run_cancellable


class _Progress:
    """A progress dialog whose Cancel is pressed after ``cancel_after`` pulses."""

    def __init__(self, cancel_after: int | None) -> None:
        self.cancel_after = cancel_after
        self.pulses = 0
        self.destroyed = False

    def Pulse(self, _message: str = "") -> tuple[bool, bool]:  # noqa: N802
        self.pulses += 1
        pressed = self.cancel_after is not None and self.pulses >= self.cancel_after
        return (not pressed), False

    def Destroy(self) -> None:  # noqa: N802
        self.destroyed = True


def _wx(progress: _Progress, on_wait: Any = None) -> SimpleNamespace:
    created: dict[str, Any] = {}

    def make(*_a: Any, **kw: Any) -> _Progress:
        created["style"] = kw["style"]
        return progress

    return SimpleNamespace(
        PD_APP_MODAL=1,
        PD_ELAPSED_TIME=2,
        PD_CAN_ABORT=4,
        ProgressDialog=make,
        MilliSleep=lambda _ms: on_wait() if on_wait else None,
        SafeYield=lambda *_a, **_k: None,
        created=created,
    )


def _thread_submit(name: str, func: Any, **_kw: Any) -> None:
    threading.Thread(target=func, name=name).start()


def test_dialog_offers_cancel_and_the_answer_comes_back() -> None:
    progress = _Progress(cancel_after=None)
    wx = _wx(progress)
    result, error, cancelled = run_cancellable(
        wx, object(), "Describe", "Working...", lambda: ("a cat", None), submit=_thread_submit
    )
    assert (result, error, cancelled) == (("a cat", None), None, False)
    assert wx.created["style"] & wx.PD_CAN_ABORT  # the dialog has a Cancel button
    assert progress.destroyed


def test_cancel_stops_waiting_for_a_slow_model_and_drops_its_answer() -> None:
    release = threading.Event()
    returned = threading.Event()

    def slow() -> str:
        release.wait(5)
        returned.set()
        return "far too late"

    progress = _Progress(cancel_after=3)
    wx = _wx(progress)
    result, error, cancelled = run_cancellable(
        wx, object(), "Describe", "Working...", slow, submit=_thread_submit
    )
    assert cancelled and result is None and error is None
    assert progress.destroyed and not returned.is_set()  # we did not wait the model out
    release.set()
    assert returned.wait(5)  # the abandoned worker finishes harmlessly


def test_a_failing_call_is_returned_not_raised() -> None:
    def boom() -> None:
        raise OSError("network dropped")

    result, error, cancelled = run_cancellable(
        _wx(_Progress(None)), object(), "Describe", "Working...", boom, submit=_thread_submit
    )
    assert result is None and not cancelled and str(error) == "network dropped"
