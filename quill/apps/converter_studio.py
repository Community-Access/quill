"""Inspect Compared Frames in Studio: a frame pair handed to Studio's Inspector.

Issue #4154 (moved out of #4029). From Compare Converted Picture, and only when
the person chooses it, the source and converted frames are written as two PNGs
and QUILL Studio is started with both (``--open`` twice, through the family's
launcher and :mod:`quill.core.app_handoff`), so its existing Screenshot
Inspector opens the chosen one first and the other once that closes. A Studio
already running is handed the pair rather than a second copy started.

Deliberately small: no AI in Converter, nothing uploaded, no captions and no
editor -- everything after the handover is Studio's, under Studio's own consent
and Safe Mode rules. When Studio is not installed beside Converter, the command
says so and offers to save the selected picture as a PNG instead, which the
person can open in Studio later.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any

__all__ = [
    "FRAMES_FOLDER",
    "KEEP_SECONDS",
    "STUDIO_MISSING",
    "inspect_frames_in_studio",
    "inspect_last_comparison",
    "write_frame_pair",
]

#: Under the family data folder; Studio reads the pictures from here.
FRAMES_FOLDER = "converter-studio-frames"
#: A handed pair is kept a week, then removed the next time a pair is handed.
KEEP_SECONDS = 7 * 24 * 60 * 60

STUDIO_MISSING = (
    "QUILL Studio is not installed beside Quill Converter, so its picture "
    "inspector cannot open these frames. Save the selected picture as a PNG "
    "instead? You can open that copy in Studio later."
)
NOTHING_COMPARED = "Compare a converted picture first, with Ctrl+Alt+P."


def _frames_root(base: Path | None = None) -> Path:
    from quill.core.paths import app_data_dir

    return (base or app_data_dir()) / FRAMES_FOLDER


def write_frame_pair(
    source: Path,
    frames: list[tuple[str, bytes]],
    *,
    base: Path | None = None,
    now: float | None = None,
) -> list[Path]:
    """Write *frames* (label, PNG bytes) to a new folder and return the paths.

    The file names say which frame of which source each one is, because that
    name is what Studio's Inspector shows. Pairs older than a week go first.
    """
    root = _frames_root(base)
    moment = time.time() if now is None else now
    try:
        old = [entry for entry in root.iterdir() if entry.is_dir()]
    except OSError:
        old = []
    for entry in old:
        try:
            if moment - entry.stat().st_mtime > KEEP_SECONDS:
                shutil.rmtree(entry, ignore_errors=True)
        except OSError:
            continue
    folder = root / f"{int(moment * 1000):015d}"
    suffix = 0
    while folder.exists():
        suffix += 1
        folder = root / f"{int(moment * 1000):015d}-{suffix}"
    folder.mkdir(parents=True)
    paths = []
    for label, data in frames:
        path = folder / f"{source.stem} - {label.lower()} frame.png"
        with path.open("xb") as handle:
            handle.write(data)
        paths.append(path)
    return paths


def _studio_installed() -> bool:
    from quill.core.app_launcher import build_launch_argv

    return build_launch_argv("studio") is not None


def _offer_save_copy(host: Any, parent: Any, label: str, data: bytes) -> None:
    import wx

    from quill.apps.converter_picture import save_picture_copy
    from quill.ui.dialog_contract import show_message_box

    answer = show_message_box(
        STUDIO_MISSING,
        "QUILL Studio is not installed",
        wx.YES_NO | wx.ICON_INFORMATION,
        parent=parent,
        announce=host._announce,
    )
    if answer == wx.YES:
        save_picture_copy(host, parent, label, data)


def inspect_frames_in_studio(
    host: Any, parent: Any, source: Path, result: Any, selected: str = "Converted"
) -> bool:
    """Hand the frame pair to Studio, *selected* first; True when Studio was started."""
    import wx

    from quill.ui.dialog_contract import show_message_box

    pair = {"Source": result.source, "Converted": result.converted}
    other = "Source" if selected == "Converted" else "Converted"
    if not _studio_installed():
        _offer_save_copy(host, parent, selected, pair[selected])
        return False
    try:
        paths = write_frame_pair(source, [(selected, pair[selected]), (other, pair[other])])
    except OSError as error:
        show_message_box(
            str(error),
            "Could not prepare the frames for Studio",
            wx.OK | wx.ICON_ERROR,
            parent=parent,
            announce=host._announce,
        )
        return False
    from quill.apps.capture_after_save import _let_studio_come_forward
    from quill.core.app_handoff import OPEN_FLAG
    from quill.core.app_launcher import launch_app

    _let_studio_come_forward()
    if not launch_app("studio", extra_args=(OPEN_FLAG, str(paths[0]), OPEN_FLAG, str(paths[1]))):
        _offer_save_copy(host, parent, selected, pair[selected])
        return False
    # Studio's window and its Inspector are announced by the screen reader;
    # what only this app knows is that both frames are on their way, in order.
    host._announce(
        f"Opening the {selected.lower()} frame in QUILL Studio's inspector; "
        f"the {other.lower()} frame follows when you close it."
    )
    return True


def inspect_last_comparison(host: Any) -> None:
    """Convert > Inspect Compared Frames in Studio: the last comparison's pair."""
    compared = getattr(host, "_last_picture_comparison", None)
    if compared is None:
        host._announce(NOTHING_COMPARED)
        return
    source, result = compared
    inspect_frames_in_studio(host, host.frame, source, result)
