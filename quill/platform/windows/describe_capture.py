"""Capture what is to be described: the screen, a window, the focused item, the clipboard.

The pixels half of Describe the Screen (#2282; the words are
:mod:`quill.core.describe_screen`). Everything here reuses what QUILL already
had for screenshots rather than growing a second capture stack:

* the whole screen and the active window use Studio's capture targets
  (:mod:`quill.platform.windows.studio_capture`) -- the same per-monitor
  physical-pixel coordinates, the same "a minimised window is refused, never
  silently swapped for the desktop" rule;
* the focused item is found through **UI Automation**'s focused element, the
  same comtypes boundary Studio's control picker uses
  (:mod:`quill.platform.windows.screenshot_uia`). A password field is refused
  before anything is grabbed. Where UI Automation cannot answer, the focused
  window handle Windows reports for the foreground thread
  (``GetGUIThreadInfo``, which every MSAA client reads too) gives the item's
  rectangle instead;
* the clipboard picture is the OCR import's reader
  (:func:`quill.platform.windows.screen_capture.capture_clipboard_image`).

**Nothing is kept.** A capture is written to a folder of its own under the
temporary directory only because the AI clients read a file, and
:func:`discard` removes it as soon as the request has finished, whether it
worked or not. A picture copied as a *file* is the person's own file and is
never deleted. The pixels are only ever saved if the person presses Save
Picture in the result window.

Windows-only; every failure is a :class:`ScreenCaptureError` whose text is a
sentence for a person.
"""

from __future__ import annotations

import ctypes
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from quill.core.describe_screen import DescribeMode
from quill.platform.windows.screen_capture import (
    ClipboardImageEmpty,
    ScreenCaptureError,
    capture_clipboard_image,
)

__all__ = ["Captured", "FocusedItem", "capture", "discard", "focused_item", "sweep_stale"]

#: Smaller than this either way and there is nothing for a describer to see.
_MIN_SIDE = 4


@dataclass(frozen=True)
class FocusedItem:
    """What the accessibility tree says about the focused item, and where it is."""

    bounds: tuple[int, int, int, int]
    role: str = ""
    name: str = ""


@dataclass(frozen=True)
class Captured:
    """One capture: the picture file, what it shows, and whether it is ours to delete."""

    mode: DescribeMode
    path: Path
    label: str = ""
    focus_role: str = ""
    focus_name: str = ""
    #: True for a file this module wrote; False for the person's own copied file.
    temporary: bool = True


def _new_folder() -> Path:
    return Path(tempfile.mkdtemp(prefix="quill-describe-"))


def _grab(bounds: tuple[int, int, int, int], folder: Path) -> Path:
    from PIL import ImageGrab

    left, top, right, bottom = bounds
    if right - left < _MIN_SIDE or bottom - top < _MIN_SIDE:
        raise ScreenCaptureError("There is nothing on the screen there to describe.")
    try:
        image = ImageGrab.grab(bbox=bounds, all_screens=True, include_layered_windows=True)
        destination = folder / "capture.png"
        image.convert("RGB").save(destination, format="PNG")
    except OSError as error:
        raise ScreenCaptureError(f"Could not capture the screen: {error}") from error
    return destination


def _clamped(
    bounds: tuple[int, int, int, int], desktop: tuple[int, int, int, int]
) -> tuple[int, int, int, int]:
    """*bounds* cut to the desktop: a control half off screen is described by its visible half."""
    return (
        max(bounds[0], desktop[0]),
        max(bounds[1], desktop[1]),
        min(bounds[2], desktop[2]),
        min(bounds[3], desktop[3]),
    )


def _desktop_bounds() -> tuple[int, int, int, int]:
    from quill.platform.windows.studio_capture import desktop_target, display_targets

    return desktop_target(display_targets()).bounds


def _foreground_handle() -> int:
    import win32gui

    handle = int(win32gui.GetForegroundWindow() or 0)
    if not handle:
        raise ScreenCaptureError("No window is active, so there is nothing to describe.")
    return handle


def _uia_focused_item() -> FocusedItem | None:
    """The focused element through UI Automation, or None when it cannot say.

    Raises for a password field: a capture of one is refused outright rather
    than retried by another route that would not know to refuse it.
    """
    try:
        from quill.platform.windows.screenshot_uia import automation
    except ImportError:
        return None
    try:
        with automation() as (client, _module):
            element = client.GetFocusedElement()
            if not element:
                return None
            if element.CurrentIsPassword:
                raise ScreenCaptureError(
                    "The focused item is a password field, so it is not captured or sent."
                )
            if element.CurrentIsOffscreen:
                return None
            rect = element.CurrentBoundingRectangle
            bounds = (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
            role = str(element.CurrentLocalizedControlType or "")[:100]
            name = str(element.CurrentName or "")[:300]
    except ScreenCaptureError:
        raise
    except Exception:  # noqa: BLE001 - no UIA answer falls through to the window handle
        return None
    if bounds[2] - bounds[0] < _MIN_SIDE or bounds[3] - bounds[1] < _MIN_SIDE:
        return None
    return FocusedItem(bounds, role, name)


class _GuiThreadInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("hwndActive", ctypes.c_void_p),
        ("hwndFocus", ctypes.c_void_p),
        ("hwndCapture", ctypes.c_void_p),
        ("hwndMenuOwner", ctypes.c_void_p),
        ("hwndMoveSize", ctypes.c_void_p),
        ("hwndCaret", ctypes.c_void_p),
        ("rcCaret", ctypes.c_long * 4),
    ]


def _focus_window_item() -> FocusedItem | None:
    """The foreground thread's focused window handle, as MSAA clients find it."""
    import win32gui
    import win32process

    thread, _pid = win32process.GetWindowThreadProcessId(_foreground_handle())
    info = _GuiThreadInfo()
    info.cbSize = ctypes.sizeof(_GuiThreadInfo)
    if not ctypes.windll.user32.GetGUIThreadInfo(thread, ctypes.byref(info)):
        return None
    handle = int(info.hwndFocus or 0)
    if not handle:
        return None
    left, top, right, bottom = win32gui.GetWindowRect(handle)
    return FocusedItem((left, top, right, bottom), "", win32gui.GetWindowText(handle)[:300])


def focused_item() -> FocusedItem:
    """Where the focused item is: UI Automation first, then the focused window handle."""
    item = _uia_focused_item() or _focus_window_item()
    if item is None:
        raise ScreenCaptureError("Windows did not say what has focus, so nothing was captured.")
    return item


def capture(mode: DescribeMode) -> Captured:
    """Capture *mode* now, into a folder of its own. Call :func:`discard` when done."""
    import os

    if os.name != "nt":
        raise ScreenCaptureError("Describing the screen is available on Windows only.")
    if mode == "clipboard":
        return _capture_clipboard()
    from quill.platform.windows.studio_capture import physical_pixels, window_target

    folder = _new_folder()
    try:
        with physical_pixels():
            desktop = _desktop_bounds()
            if mode == "screen":
                return Captured(mode, _grab(desktop, folder), "all displays")
            if mode == "window":
                target = window_target(_foreground_handle())
                path = _grab(_clamped(target.bounds, desktop), folder)
                return Captured(mode, path, target.friendly_label)
            if mode == "focus":
                item = focused_item()
                window = window_target(_foreground_handle())
                path = _grab(_clamped(item.bounds, desktop), folder)
                return Captured(
                    mode,
                    path,
                    window.friendly_label,
                    focus_role=item.role,
                    focus_name=item.name,
                )
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    shutil.rmtree(folder, ignore_errors=True)
    raise ScreenCaptureError("That is not something QUILL can describe.")


def _capture_clipboard() -> Captured:
    folder = _new_folder()
    try:
        path = capture_clipboard_image(folder)
    except ClipboardImageEmpty as error:
        shutil.rmtree(folder, ignore_errors=True)
        raise ScreenCaptureError(
            "The clipboard holds no picture. Copy a picture, or a picture file, and try again."
        ) from error
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    if folder in path.parents:
        return Captured("clipboard", path, "copied picture")
    # The person copied a picture *file*: theirs, so it is never deleted.
    shutil.rmtree(folder, ignore_errors=True)
    return Captured("clipboard", path, path.name, temporary=False)


#: A capture older than this is one no request is still reading.
_STALE_SECONDS = 600


def sweep_stale(*, root: Path | None = None, now: float | None = None) -> int:
    """Delete capture folders left behind longer than ten minutes; how many. Never raises.

    A request deletes its own capture however it ends -- except when the AI
    service declines it before it starts without calling back, which leaves
    nothing to say "done". This sweep, run before each new capture, is the
    backstop, so no captured screen outlives the next press by long.
    """
    import time

    base = root or Path(tempfile.gettempdir())
    moment = time.time() if now is None else now
    removed = 0
    try:
        folders = list(base.glob("quill-describe-*"))
    except OSError:
        return 0
    for folder in folders:
        try:
            if folder.is_dir() and moment - folder.stat().st_mtime > _STALE_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)
                removed += 1
        except OSError:
            continue
    return removed


def discard(captured: Captured | None) -> None:
    """Delete a capture this module made. Never raises; never touches the person's file."""
    if captured is None or not captured.temporary:
        return
    folder = captured.path.parent
    if folder.name.startswith("quill-describe-"):
        shutil.rmtree(folder, ignore_errors=True)
    else:
        try:
            captured.path.unlink(missing_ok=True)
        except OSError:
            pass
