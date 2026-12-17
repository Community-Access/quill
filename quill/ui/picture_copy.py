"""Copy Picture with Description: one chooser, one copy, one sentence (#2280).

The family's one place to copy a described picture so its description arrives
as alternative text in Word, Outlook or a web editor. It asks which format
(:data:`quill.io.picture_clipboard.FORMATS`), builds the bytes
(:mod:`quill.io.picture_clipboard`), puts them on the Windows clipboard
(:mod:`quill.platform.windows.picture_clipboard`) and says once which format
went on. The idea is Kelly Ford's QuickDescribe (MIT); the code is QUILL's.

Reached from the reviewed-picture Alternative text window
(:class:`quill.ui.reviewed_picture_alt.PictureAltDialog`, so QUILL Scan, Quill
Converter, QUILL Studio and the Picture Maker all have it), from the safe-copy
review (:mod:`quill.ui.picture_share_review`, Quill Converter), from QUILL
Scan's Page, Describe menu and from QUILL Studio's AI menu.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

import wx

from quill.io.picture_clipboard import (
    EVERYTHING,
    FILE,
    FORMATS,
    NothingToCopyError,
    build_payload,
    copied_sentence,
    stage_picture,
)
from quill.ui.dialog_contract import show_modal_dialog

__all__ = ["TITLE", "choose_format", "copy_picture_with_description", "staging_folder"]

TITLE = "Copy Picture with Description"
_PROMPT = "Copy the picture as:"

#: The format chosen last, this session: the chooser opens on it.
_last_choice = [0]


def staging_folder() -> Path:
    """Where a picture copied as a file waits: the system's temporary folder."""
    return Path(tempfile.gettempdir()) / "QUILL copied pictures"


def choose_format(parent, show=show_modal_dialog) -> str | None:  # noqa: ANN001
    """Ask which format; the key chosen, or None when the person cancels."""
    dialog = wx.SingleChoiceDialog(parent, _PROMPT, TITLE, [f.label for f in FORMATS])
    try:
        dialog.SetSelection(min(_last_choice[0], len(FORMATS) - 1))
        if show(dialog, TITLE) != wx.ID_OK:
            return None
        index = dialog.GetSelection()
    finally:
        dialog.Destroy()
    if not 0 <= index < len(FORMATS):
        return None
    _last_choice[0] = index
    return FORMATS[index].key


def _write(payload, parent) -> bool:  # noqa: ANN001
    if os.name != "nt":
        return False
    from quill.platform.windows.picture_clipboard import write_payload

    try:
        owner = int(parent.GetHandle()) if parent else 0
    except Exception:  # noqa: BLE001 - no window handle means no owner
        owner = 0
    return write_payload(payload, owner)


def copy_picture_with_description(
    parent,  # noqa: ANN001 - the window the chooser belongs to
    announce: Callable[[str], object],
    picture: bytes,
    description: str,
    *,
    purpose: object = "",
    name: str = "picture",
    file: Path | None = None,
    paragraphs: Sequence[str] = (),
    key: str | None = None,
    show=show_modal_dialog,  # noqa: ANN001
) -> bool:
    """Ask for a format (unless *key* is given), copy, and say which format was copied.

    *picture* is the picture's bytes (any format Pillow reads); *file*, when the
    picture already is a file, is what the File format copies -- otherwise a
    PNG copy is written to :func:`staging_folder`, never beside the original.
    *announce* goes through the host's announcement service, so it is brailled
    too. One sentence for the outcome, nothing while choosing.
    """
    chosen = key or choose_format(parent, show)
    if chosen is None:
        return False
    read_text = "\n\n".join(p.strip() for p in paragraphs if p.strip())
    try:
        if chosen in (FILE, EVERYTHING) and file is None:
            # The words go inside the file, as every other way of copying it does.
            file = stage_picture(
                picture,
                name,
                staging_folder(),
                words=description.strip() or read_text,
                purpose=purpose,
            )
        payload = build_payload(
            chosen, picture, description, purpose=purpose, file=file, paragraphs=paragraphs
        )
    except NothingToCopyError as error:
        announce(str(error.args[0]))
        return False
    except (OSError, ValueError) as error:
        announce(f"Could not prepare the picture to copy: {error}")
        return False
    if not _write(payload, parent):
        announce("The clipboard is busy or unavailable. Try again in a moment.")
        return False
    announce(copied_sentence(chosen, description, purpose, read_text=read_text))
    return True
