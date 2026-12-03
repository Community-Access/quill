"""Converter's local, single-image workflow; Pillow work stays off the UI thread."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import wx

from quill.core.audio.convert import CancelToken
from quill.core.image_convert import (
    ImageConversionCancelled,
    ImageInspection,
    available_formats,
    convert_image,
    inspect_image,
    optional_format_notices,
    source_version,
)
from quill.ui.dialog_contract import apply_modal_ids

_TITLE = "Convert an image"
_COLORS = (
    ("White", (255, 255, 255)),
    ("Black", (0, 0, 0)),
    ("Gray", (128, 128, 128)),
    ("Red", (255, 0, 0)),
    ("Green", (0, 128, 0)),
    ("Blue", (0, 0, 255)),
)
_PREFERRED_EXTENSIONS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "GIF": ".gif",
    "WEBP": ".webp",
    "TIFF": ".tiff",
    "BMP": ".bmp",
}


def _choose(host: Any, title: str, message: str, choices: list[str]) -> int | None:
    dialog = wx.SingleChoiceDialog(host.frame, message, title, choices)
    try:
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        if host._show_modal_dialog(dialog, title) != wx.ID_OK:
            return None
        selected = dialog.GetSelection()
        return selected if 0 <= selected < len(choices) else None
    finally:
        dialog.Destroy()


def _source(host: Any) -> Path | None:
    dialog = wx.FileDialog(
        host.frame,
        "Choose an image",
        wildcard="Image files (*.*)|*.*",
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    )
    try:
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        if host._show_modal_dialog(dialog, "Choose an image") == wx.ID_OK:
            return Path(dialog.GetPath())
        return None
    finally:
        dialog.Destroy()


def _output(host: Any, source: Path, extension: str) -> Path | None:
    typed = host._dest.GetValue().strip()
    folder = Path(typed) if typed and Path(typed).is_dir() else source.parent
    dialog = wx.FileDialog(
        host.frame,
        "Save converted image as",
        defaultDir=str(folder),
        defaultFile=f"{source.stem}-converted{extension}",
        wildcard=f"Image (*{extension})|*{extension}",
        style=wx.FD_SAVE,
    )
    try:
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        if host._show_modal_dialog(dialog, "Save converted image as") == wx.ID_OK:
            return Path(dialog.GetPath())
        return None
    finally:
        dialog.Destroy()


def _focus(window: Any) -> None:
    if window:
        try:
            window.SetFocus()
        except RuntimeError:
            pass


def _alive(host: Any) -> bool:
    try:
        return not host.frame.IsBeingDeleted()
    except RuntimeError:
        return False


def _active(host: Any) -> bool:
    return bool(host.frame.IsActive())


def open_dialog(host: Any) -> None:
    """Choose one local picture, format and new destination."""
    if host._busy:
        host._announce("A job is already running.")
        return
    focus = wx.Window.FindFocus() or host._list
    try:
        source = _source(host)
        if source is None:
            return
        formats = [
            item
            for item in available_formats()
            if item.readable and item.writable and item.extensions and item.name != "EPS"
        ]
        if not formats:
            host._announce("No image formats are available on this computer.")
            return
        notices = optional_format_notices()
        message = "Choose an output format. Not every image can be written by every format."
        if notices:
            message += "\n\n" + "\n".join(notices)
        selection = _choose(
            host,
            "Choose image format",
            message,
            [f"{item.name} ({', '.join(item.extensions)})" for item in formats],
        )
        if selection is None:
            return
        target = formats[selection]
        extension = _PREFERRED_EXTENSIONS.get(target.name, target.extensions[0])
        output = _output(host, source, extension)
        if output is None:
            return
    finally:
        _focus(focus)
    cancel = CancelToken()
    host._begin_work("Inspecting image; frames or transparency may need your approval", cancel)
    host._background_label = "Converting an image"
    _inspect(host, source, output, target.name, cancel, focus, first_frame_only=False)


def _finish(host: Any, message: str, output: Path, made: Path | None = None) -> None:
    if not _alive(host):
        return
    host._background_label = ""
    host._finish_simple(message, output.parent, action="Convert an image", made=made)


def _inspect(
    host: Any,
    source: Path,
    output: Path,
    target: str,
    cancel: CancelToken,
    focus: Any,
    *,
    first_frame_only: bool,
) -> None:
    def worker() -> None:
        try:
            before = source_version(source)
            info = inspect_image(
                source, target, first_frame_only=first_frame_only, cancelled=cancel.is_cancelled
            )
            after = source_version(source)
            if before != after:
                raise ValueError("The source changed while it was inspected. Start again.")
        except Exception as error:  # noqa: BLE001 - delivered to the main thread
            wx.CallAfter(_finish, host, f"Image inspection did not finish: {error}", output)
            return
        wx.CallAfter(
            _approve, host, source, output, target, cancel, focus, info, first_frame_only, after
        )

    host._work_thread = threading.Thread(target=worker, daemon=True, name="converter-image-inspect")
    host._work_thread.start()


def _approve(
    host: Any,
    source: Path,
    output: Path,
    target: str,
    cancel: CancelToken,
    focus: Any,
    info: ImageInspection,
    first_frame_only: bool,
    source_stat: tuple[int, int, int, int],
) -> None:
    if not _alive(host):
        return
    if cancel.is_cancelled():
        _finish(host, "Image conversion stopped; no output was published.", output)
        return
    if (info.frame_count > 1 or info.flatten_approval_required) and not _active(host):
        host._set_status("Image inspected; return to Converter to choose how to proceed.")
        host._announce("Image inspected; return to Converter to choose how to proceed.")

        def activated(event: Any) -> None:
            event.Skip()
            if event.GetActive():
                host.frame.Unbind(wx.EVT_ACTIVATE, handler=activated)
                wx.CallAfter(
                    _approve,
                    host,
                    source,
                    output,
                    target,
                    cancel,
                    focus,
                    info,
                    first_frame_only,
                    source_stat,
                )

        host.frame.Bind(wx.EVT_ACTIVATE, activated)
        if _active(host):
            host.frame.Unbind(wx.EVT_ACTIVATE, handler=activated)
            wx.CallAfter(
                _approve,
                host,
                source,
                output,
                target,
                cancel,
                focus,
                info,
                first_frame_only,
                source_stat,
            )
        return
    focus = wx.Window.FindFocus() or focus
    asked = False
    try:
        if info.frame_count > 1 and not info.first_frame_approval_required:
            asked = True
            selected = _choose(
                host,
                "Choose image frames",
                "Keep the animation if it can be verified, or choose only the first frame.",
                ["Keep all frames", "Use only the first frame"],
            )
            if selected is None:
                _finish(host, "Image conversion cancelled; no output was published.", output)
                return
            if selected == 1:
                _inspect(host, source, output, target, cancel, focus, first_frame_only=True)
                return
        if info.first_frame_approval_required:
            asked = True
            answer = host._show_message_box(
                f"This image has {info.frame_count} frames. Save only the first frame? "
                "All other frames will be lost.",
                "Use only the first frame?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
            if answer not in (wx.YES, wx.ID_YES):
                _finish(host, "Image conversion cancelled; no output was published.", output)
                return
        background = None
        if info.flatten_approval_required:
            asked = True
            answer = host._show_message_box(
                f"{target} cannot keep this image's transparency in this conversion. "
                "Flatten it onto a background color you choose?",
                "Flatten transparency?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
            if answer not in (wx.YES, wx.ID_YES):
                _finish(host, "Image conversion cancelled; no output was published.", output)
                return
            selected = _choose(
                host,
                "Choose background color",
                "Choose the color that replaces transparency:",
                [name for name, _ in _COLORS],
            )
            if selected is None:
                _finish(host, "Image conversion cancelled; no output was published.", output)
                return
            background = _COLORS[selected][1]
    finally:
        if asked:
            _focus(focus)
    if cancel.is_cancelled():
        _finish(host, "Image conversion stopped; no output was published.", output)
        return
    host._set_status("Converting image")
    host._announce("Converting image. Press Ctrl+Enter or Stop to cancel before publication.")

    def worker() -> None:
        try:
            result = convert_image(
                source,
                output,
                target,
                first_frame_only=first_frame_only,
                allow_first_frame=info.first_frame_approval_required,
                allow_flatten=info.flatten_approval_required,
                background=background,
                cancelled=cancel.is_cancelled,
                expected_source=source_stat,
            )
        except ImageConversionCancelled as error:
            wx.CallAfter(_finish, host, str(error), output)
            return
        except Exception as error:  # noqa: BLE001 - delivered to the main thread
            retry = (
                " Try another format, or retry and choose only the first frame."
                if info.frame_count > 1
                else ""
            )
            wx.CallAfter(_finish, host, f"Image conversion failed: {error}.{retry}", output)
            return
        report = f"Image saved to {result.output}.\n" + "\n".join(result.notices)
        wx.CallAfter(_finish, host, report, output, result.output)

    host._work_thread = threading.Thread(target=worker, daemon=True, name="converter-image-convert")
    host._work_thread.start()
