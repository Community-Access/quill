"""What QUILL Capture offers once a take is saved (Capture PRD, step 6).

Play last file was there from the start; **Edit in Studio** and **Record
again** complete the PRD's list. Edit in Studio opens the saved file in QUILL
Studio's Chapter Workbench (``--open``; a Studio already running is handed the
file, see :mod:`quill.core.app_handoff`). Record again starts another take with
the same choices, checked again first as every start is. A rehearsal is for
listening, not editing, so it is never sent to Studio.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["CaptureAfterSave"]

STUDIO_MISSING = (
    "QUILL Studio is not installed beside Capture. Install it from the QuillVille "
    "launcher, or open the file from Open save folder."
)


class CaptureAfterSave:
    """Play, Edit in Studio and Record again, after a save."""

    def _add_after_save_buttons(self, button: Any) -> None:
        self.play_btn = button(
            "&Play last file", self._play, "Open the most recent saved result in the system player."
        )
        self._add_save_button(button)  # type: ignore[attr-defined]
        self.studio_btn = button(
            "Edit in &Studio",
            self._edit_in_studio,
            "Open the last saved recording in QUILL Studio's Chapter Workbench.",
        )
        self.again_btn = button(
            "Record a&gain",
            self._record_again,
            "Record another take with the same choices. Capture checks them again first.",
        )

    def _after_save_rows(self) -> tuple[tuple[str, str, Any, Any], ...]:
        return (
            ("edit_in_studio", "&Edit last file in Studio", self._edit_in_studio, self.studio_btn),
            (
                "send_stream",
                "Send to Victor Reader S&tream...\tAlt+Shift+V",
                self._send_stream,
                self.studio_btn,
            ),
            # G, as on the button: Save recording as has A in the same menu.
            ("record_again", "Record a&gain", self._record_again, self.again_btn),
        )

    def _saved_recording(self) -> Path | None:
        """The last saved file, unless it was a rehearsal."""
        path = getattr(self, "_path", None)
        rehearsal = getattr(self, "_last_rehearsal", None)
        if path is None or (rehearsal is not None and Path(rehearsal) in Path(path).parents):
            return None
        return Path(path)

    def _enable_after_save(self, idle: bool) -> None:
        self.play_btn.Enable(idle and getattr(self, "_path", None) is not None)
        saved = idle and self._saved_recording() is not None
        self.studio_btn.Enable(saved)
        self.save_as_btn.Enable(saved)
        self.again_btn.Enable(saved and self.record_btn.IsEnabled())  # type: ignore[attr-defined]

    def _send_stream(self) -> None:
        from quill.apps.capture_stream import send

        send(self)

    def _edit_in_studio(self) -> None:
        from quill.core.app_handoff import OPEN_FLAG
        from quill.core.app_launcher import launch_app

        path = self._saved_recording()
        if path is None:
            self._announce("There is no saved recording to edit yet.")  # type: ignore[attr-defined]
            return
        if not path.is_file():
            self._set_message(f"The recording is no longer at {path}.")  # type: ignore[attr-defined]
            return
        _let_studio_come_forward()
        if launch_app("studio", extra_args=(OPEN_FLAG, str(path))):
            self._announce(f"Opening {path.name} in QUILL Studio.")  # type: ignore[attr-defined]
        else:
            self._set_message(STUDIO_MISSING)  # type: ignore[attr-defined]

    def _record_again(self) -> None:
        self._record_from_window()  # type: ignore[attr-defined]


def _let_studio_come_forward() -> None:
    """Windows lets only the foreground app hand the foreground on; Capture is it."""
    import sys

    if sys.platform == "win32":
        import ctypes

        try:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        except (AttributeError, OSError):
            pass
