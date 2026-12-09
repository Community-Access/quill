"""One still picture from a camera, with a time limit on every step (issue #2285).

Describe from Camera (QuillBeacon and QUILL Studio) takes one picture of what
is held up to the camera -- a letter, a parcel label, a tin -- and describes
it. A camera is the least predictable device a desktop app opens: another
program may hold it, a driver may hang while opening, a camera may open and
then send nothing. A person who cannot see the screen cannot tell "still
starting" from "stuck", so every step here has a limit and ends in a sentence:

1. **Open** within :data:`OPEN_SECONDS`. ``on_open`` is called the moment the
   camera is on, so the app can say so: that is the capture cue.
2. **Hold** for :data:`HOLD_SECONDS`, reading and dropping pictures. The
   person has time to hold the thing still, and the camera's exposure settles
   (a webcam's first pictures are dark; see :mod:`quill.core.demo_camera`).
3. **Take** the picture within :data:`CAPTURE_SECONDS` of the hold ending.

A step that runs out of time is abandoned, never killed: a camera driver
blocked in a call cannot be interrupted safely, so the camera is closed by the
worker as soon as the call it was stuck in returns. The caller has its answer
on time either way.

The picture is returned as bytes and kept nowhere: no file, no cache. Whether
it is saved is the person's choice afterwards.

The camera itself is anything with the :class:`CameraHandle` shape --
:class:`quill.io.scanning.camera_devices.OpenCvCamera` on a real PC, a fake in
the tests. The idea of a camera step with its own timeout comes from Kelly
Ford's QuickDescribe (``Services/Camera.cs``, MIT); this is QUILL's own code.

wx-free and strict-typed.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Protocol

from quill.core.error_codes import CodedError

__all__ = [
    "CAPTURE_SECONDS",
    "HOLD_SECONDS",
    "OPEN_SECONDS",
    "CameraCaptureTimeout",
    "CameraHandle",
    "CameraNoPicture",
    "CameraNotStarted",
    "CameraOpenTimeout",
    "CameraSnapshotError",
    "take_still",
]

#: Seconds a camera has to open. Opening tries Media Foundation and then
#: DirectShow, each asked for a full-size picture, so a slow driver can take a
#: few seconds legitimately; one that takes longer is stuck.
OPEN_SECONDS = 15.0
#: Seconds between the camera coming on and the picture: time to hold the
#: page still, and for the camera's exposure to settle.
HOLD_SECONDS = 3.0
#: Seconds the camera has to hand over the picture once the hold is over.
CAPTURE_SECONDS = 8.0
#: Seconds between pictures read and dropped during the hold.
_HOLD_STEP = 0.1


class CameraHandle(Protocol):
    """An opened camera."""

    def still(self) -> bytes | None:
        """The camera's next picture, encoded; None when it gave none."""
        ...

    def close(self) -> None:
        """Turn the camera off. Called exactly once."""
        ...


class CameraSnapshotError(CodedError):
    """No picture was taken. ``args[0]`` is the sentence to say."""

    code = "QUILL-CORE-CAMERA-SNAPSHOT"


class CameraNotStarted(CameraSnapshotError):
    """The camera would not open at all."""

    code = "QUILL-CORE-CAMERA-NOT-STARTED"


class CameraOpenTimeout(CameraSnapshotError):
    """The camera did not open within its time."""

    code = "QUILL-CORE-CAMERA-OPEN-TIMEOUT"


class CameraCaptureTimeout(CameraSnapshotError):
    """The camera opened but did not hand over a picture within its time."""

    code = "QUILL-CORE-CAMERA-CAPTURE-TIMEOUT"


class CameraNoPicture(CameraSnapshotError):
    """The camera opened and answered, but with no picture."""

    code = "QUILL-CORE-CAMERA-NO-PICTURE"


def _seconds(value: float) -> str:
    whole = round(value)
    return "1 second" if whole == 1 else f"{whole} seconds"


def _within[T](seconds: float, work: Callable[[], T], late: Callable[[T], None]) -> tuple[bool, T]:
    """Run *work* on a daemon thread; ``(True, result)`` if it ends in *seconds*.

    ``(False, ...)`` when it does not; its result, when it finally comes, goes to
    *late* on that thread, so whatever it opened is closed. An exception from
    *work* in time is raised here.
    """
    lock = threading.Lock()
    finished = threading.Event()
    box: dict[str, object] = {}
    abandoned: list[bool] = [False]

    def run() -> None:
        try:
            box["value"] = work()
        except BaseException as error:  # noqa: BLE001 - carried to the caller
            box["error"] = error
        with lock:
            gone = abandoned[0]
            finished.set()
        if gone and "value" in box:
            late(box["value"])  # type: ignore[arg-type]

    threading.Thread(target=run, name="quill-camera-step", daemon=True).start()
    if not finished.wait(seconds):
        with lock:
            if not finished.is_set():
                abandoned[0] = True
                return False, None  # type: ignore[return-value]
    error = box.get("error")
    if isinstance(error, BaseException):
        raise error
    return True, box.get("value")  # type: ignore[return-value]


def _close_quietly(handle: CameraHandle | None) -> None:
    if handle is None:
        return
    try:
        handle.close()
    except Exception:  # noqa: BLE001 - a camera that will not close is already off to us
        return


def take_still(
    open_camera: Callable[[], CameraHandle | None],
    *,
    name: str = "The camera",
    not_started: Callable[[], str] | None = None,
    on_open: Callable[[], None] | None = None,
    open_seconds: float = OPEN_SECONDS,
    hold_seconds: float = HOLD_SECONDS,
    capture_seconds: float = CAPTURE_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> bytes:
    """Open the camera, hold, take one picture, close the camera; the picture's bytes.

    Call it on a worker thread: it blocks for the hold. *open_camera* returns
    an opened :class:`CameraHandle`, or None when the camera would not start
    (then *not_started* gives the sentence). Raises a
    :class:`CameraSnapshotError` whose first argument is the sentence to say;
    the camera is off again by the time this returns or raises, or as soon as
    the call it is stuck in returns.
    """
    try:
        opened, handle = _within(open_seconds, open_camera, _close_quietly)
    except CameraSnapshotError:
        raise
    except Exception as error:  # noqa: BLE001 - a driver's own error, said plainly
        raise CameraNotStarted(
            not_started() if not_started else f"{name} could not be started."
        ) from error
    if not opened:
        raise CameraOpenTimeout(
            f"{name} did not start within {_seconds(open_seconds)}. "
            "It may be in use by another program. Nothing was taken."
        )
    if handle is None:
        raise CameraNotStarted(not_started() if not_started else f"{name} could not be started.")
    camera = handle

    def capture() -> bytes | None:
        until = clock() + hold_seconds
        picture: bytes | None = None
        while clock() < until:
            picture = camera.still() or picture
            time.sleep(_HOLD_STEP)
        return camera.still() or picture

    try:
        if on_open is not None:
            on_open()
        done, picture = _within(
            hold_seconds + capture_seconds, capture, lambda _p: _close_quietly(camera)
        )
    except Exception as error:  # noqa: BLE001 - a driver's own error, said plainly
        _close_quietly(camera)
        raise CameraNoPicture(f"{name} stopped sending pictures. Nothing was taken.") from error
    if not done:
        raise CameraCaptureTimeout(
            f"{name} came on but gave no picture within {_seconds(capture_seconds)}. "
            "Nothing was taken."
        )
    _close_quietly(camera)
    if not picture:
        raise CameraNoPicture(f"{name} came on but sent no picture. Nothing was taken.")
    return picture
