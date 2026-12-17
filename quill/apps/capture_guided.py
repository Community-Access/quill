"""Guided Setup's link to the Capture window, and its first-run offer.

:class:`quill.ui.capture_guided_setup.GuidedSetupDialog` never touches the
window's controls itself; it asks through the ``guided_*`` methods here, each
of which sets the main window's own control and runs the same handler the
control runs. So whatever the guide sets, the main window shows, and there
is one way each choice is made.

First run: once, when no setup has been saved and the guide has never been
offered, Capture asks whether to set up step by step. Never in Safe Mode, and
never again after the first answer (Help, Guided Setup is always there).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.capture_app_list import source_name
from quill.core.capture_summary import summarize
from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic

__all__ = ["CaptureGuidedSetup"]


class CaptureGuidedSetup:
    def _guided_seen_path(self) -> Any:
        return app_data_dir() / "capture-guided-setup.json"

    def _offer_guided_setup(self) -> None:
        """First run only: offer the guide once (never in Safe Mode)."""
        if getattr(self, "_safe_mode", False):
            return
        seen = self._guided_seen_path()
        if read_json(seen, {}).get("offered") or self._preset.exists():  # type: ignore[attr-defined]
            return
        try:
            write_json_atomic(seen, {"offered": True})
        except OSError:
            return  # never ask on every launch because the answer could not be kept
        answer = self._show_message_box(  # type: ignore[attr-defined]
            "Welcome to QUILL Capture. Set up your first recording step by step? "
            "Guided Setup is also on the Help menu.",
            "Guided Setup",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
        )
        if answer == wx.YES:
            self._open_guided_setup()

    def _open_guided_setup(self) -> None:
        if getattr(self, "_session", None) is not None or self._busy:  # type: ignore[attr-defined]
            self._announce("Finish the recording before Guided Setup.")  # type: ignore[attr-defined]
            return
        from quill.ui.capture_guided_setup import GuidedSetupDialog

        # Every app, in list order, so step 2 sees what the main list holds.
        self.app_find.ChangeValue("")  # type: ignore[attr-defined]
        self.app_filter.SetSelection(0)  # type: ignore[attr-defined]
        self._fill_app_audio()  # type: ignore[attr-defined]
        dialog = GuidedSetupDialog(self.frame, self)  # type: ignore[attr-defined]
        try:
            self._show_modal_dialog(dialog, "Guided Setup")  # type: ignore[attr-defined]
            test = dialog.test_requested
        finally:
            dialog.Destroy()
        self._reveal(self.record_btn)  # type: ignore[attr-defined]
        if test:
            self._start(rehearsal=True)  # type: ignore[attr-defined]

    # -- what the guide reads and sets -----------------------------------------------

    def guided_mode(self) -> int:
        return int(self.mode.GetSelection())  # type: ignore[attr-defined]

    def guided_set_mode(self, index: int) -> None:
        self.mode.SetSelection(index)  # type: ignore[attr-defined]
        self._set_mode()  # type: ignore[attr-defined]

    def guided_screens(self) -> list[str]:
        return list(self.target.GetStrings())  # type: ignore[attr-defined]

    def guided_screen(self) -> int:
        return int(self.target.GetSelection())  # type: ignore[attr-defined]

    def guided_set_screen(self, index: int) -> None:
        self.target.SetSelection(index)  # type: ignore[attr-defined]
        self._choose_target()  # type: ignore[attr-defined]

    def guided_apps(self) -> list[tuple[str, bool]]:
        return [(source_name(row.source), row.included) for row in self._app_rows]  # type: ignore[attr-defined]

    def guided_toggle_app(self, index: int) -> None:
        if index not in self._app_view:  # type: ignore[attr-defined]
            return
        position = self._app_view.index(index)  # type: ignore[attr-defined]
        self.app_audio.Select(position)  # type: ignore[attr-defined]
        self.app_audio.Focus(position)  # type: ignore[attr-defined]
        self._toggle_app()  # type: ignore[attr-defined]

    def guided_mic(self) -> bool:
        return bool(self.mic.GetValue())  # type: ignore[attr-defined]

    def guided_set_mic(self, on: bool) -> None:
        self.mic.SetValue(on)  # type: ignore[attr-defined]
        self._enable_controls()  # type: ignore[attr-defined]
        self._show_selection()  # type: ignore[attr-defined]

    def guided_microphones(self) -> list[str]:
        return list(self.mic_device.GetStrings())  # type: ignore[attr-defined]

    def guided_microphone(self) -> int:
        return int(self.mic_device.GetSelection())  # type: ignore[attr-defined]

    def guided_set_microphone(self, index: int) -> None:
        self.mic_device.SetSelection(index)  # type: ignore[attr-defined]
        self._show_selection()  # type: ignore[attr-defined]

    def guided_hearing(self) -> bool:
        return bool(self.hear_mic.GetValue())  # type: ignore[attr-defined]

    def guided_set_hearing(self, on: bool) -> bool:
        """Turn Hear my microphone on or off; whether it is on now."""
        self.hear_mic.SetValue(on)  # type: ignore[attr-defined]
        self._hear_microphone(on)  # type: ignore[attr-defined]
        return bool(self.hear_mic.GetValue())  # type: ignore[attr-defined]

    def guided_summary(self) -> str:
        return summarize(self._request())  # type: ignore[attr-defined]
