"""One honest message for an export whose file could not be written."""

from __future__ import annotations

from pathlib import Path


def report_export_failure(host: object, target: Path, exc: OSError, title: str) -> None:
    """Say why the write failed and that any existing file was not changed.

    Exports write atomically (temp file + replace), so the previous file is
    intact; this only has to tell the person, once, without claiming success.
    """
    wx = host._wx  # type: ignore[attr-defined]
    reason = exc.strerror or str(exc) or exc.__class__.__name__
    host._set_status(f"Could not export to {target.name}")  # type: ignore[attr-defined]
    host._show_message_box(  # type: ignore[attr-defined]
        f"Could not write {target.name}: {reason}\n\n"
        "Any existing file with that name was not changed. "
        "Choose another folder or name and try again.",
        title,
        wx.ICON_ERROR | wx.OK,
    )
