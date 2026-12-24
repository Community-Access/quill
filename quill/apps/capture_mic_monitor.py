"""Hear my microphone: QUILL Capture plays your live microphone back to you.

The owner, 2026-12-14: "Microphone should be able to be turned on if desired
to hear the audio of the mic while testing." Off to begin with. It uses the
rehearsal monitor Capture already has (live mode, the microphone alone), so it
adds no audio dependency, and it plays to the Windows playback device.

Headphones, always: through speakers the microphone hears itself and howls.
The check box's help says so, and the first time in a session it is turned
on Capture asks once. It turns itself off when a full recording starts (a
five-second rehearsal keeps it), when a rehearsal of the mix needs the sound
devices, and when Capture closes.
"""

from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

import wx

__all__ = ["CaptureMicMonitor"]


def _monitor(callback: Any) -> Any:
    from quill.platform.windows.capture_monitor import CaptureMonitor

    return CaptureMonitor(callback)


class CaptureMicMonitor:
    """The Hear my microphone check box on Mix and Rehearse, and its menu command."""

    _hear_monitor: Any = None
    _hear_confirmed = False

    def _build_hear_microphone(self, page: wx.Window) -> None:
        self.hear_mic = wx.CheckBox(page, label="Hear my microphone")
        self._place(self.hear_mic)  # type: ignore[attr-defined]
        self.hear_mic.SetHelpText(
            "Off to begin with. Plays your microphone live to your playback device, so "
            "you can hear how it sounds while you test or rehearse. Use headphones: "
            "through speakers the microphone picks itself up and howls. Turns off when "
            "a full recording starts."
        )
        self.hear_mic.Bind(
            wx.EVT_CHECKBOX, lambda _e: self._hear_microphone(self.hear_mic.GetValue())
        )

    def _hear_label(self) -> str:
        return "H&ear my microphone"

    def _toggle_hear_microphone(self) -> None:
        """The menu command: the opposite of whatever the box says now."""
        wanted = not self.hear_mic.GetValue()
        self.hear_mic.SetValue(wanted)
        self._hear_microphone(wanted)

    def _hear_source(self) -> Any:
        from quill.core.quick_capture import build_plan

        request = replace(
            self._request(),  # type: ignore[attr-defined]
            mode="audio",
            microphone=True,
            application_audio=(),
            reader_audio=None,
            system_audio=False,
            pair=None,
            pair_requested=False,
            group=None,
            muted_source_ids=frozenset(),
        )
        if not request.microphone_endpoint:
            raise ValueError("Choose a microphone on What to Record first.")
        plan = build_plan(request, recorder_pid=os.getpid())
        source = next((s for s in plan.sources if s.kind == "microphone"), None)
        if source is None:
            raise ValueError("Choose a microphone on What to Record first.")
        return replace(source, enabled=True)

    def _hear_microphone(self, on: bool) -> None:
        if not on:
            if self._stop_hearing():
                self._announce("Stopped hearing your microphone.")  # type: ignore[attr-defined]
            return
        if (
            getattr(self, "_session", None) is not None
            and getattr(self, "_active_rehearsal", None) is None
        ):
            self.hear_mic.SetValue(False)
            self._announce("Hear my microphone is for testing; it is off while recording.")  # type: ignore[attr-defined]
            return
        try:
            source = self._hear_source()
        except ValueError as error:
            self.hear_mic.SetValue(False)
            self._announce(str(error))  # type: ignore[attr-defined]
            return
        if not self._hear_confirmed:
            answer = self._show_message_box(  # type: ignore[attr-defined]
                "You will hear your microphone live. Use headphones: through speakers "
                "the microphone picks itself up and makes a loud howl. "
                "Are your headphones on?",
                "Hear my microphone?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
            if answer != wx.YES:
                self.hear_mic.SetValue(False)
                return
            self._hear_confirmed = True
        rehearsal = getattr(self, "_mix_rehearsal", None)
        if rehearsal is not None and rehearsal.monitor is not None and not rehearsal.before_take():
            self.hear_mic.SetValue(False)
            return
        try:
            self._hear_monitor = _monitor(
                lambda event, message: wx.CallAfter(self._hearing_event, event, message)
            )
            self._hear_monitor.start("live", (source,), headphones_confirmed=True, volume=60)
        except (OSError, RuntimeError, ValueError, ImportError):
            self._hear_monitor = None
            self.hear_mic.SetValue(False)
            self._announce("Could not play your microphone. Check the microphone and headphones.")  # type: ignore[attr-defined]
            return
        self._announce(f"Hearing {source.label}.")  # type: ignore[attr-defined]

    def _hearing_event(self, event: str, _message: str) -> None:
        if event in ("stopped", "error") and self._hear_monitor is not None:
            if not self._hear_monitor.active:
                self._hear_monitor = None
                self.hear_mic.SetValue(False)
                if event == "error":
                    self._announce("Stopped hearing your microphone. Check the microphone.")  # type: ignore[attr-defined]

    def _stop_hearing(self) -> bool:
        """Stop playing the microphone; True if it was playing."""
        monitor, self._hear_monitor = self._hear_monitor, None
        if hasattr(self, "hear_mic"):
            self.hear_mic.SetValue(False)
        if monitor is None:
            return False
        try:
            monitor.discard()
        except (OSError, RuntimeError):
            pass
        return True

    def _hearing_follows_state(self) -> None:
        """Called from _enable_controls: a full recording turns it off."""
        if self._hear_monitor is not None and getattr(self, "_session", None) is not None:
            if getattr(self, "_active_rehearsal", None) is None:
                if self._stop_hearing():
                    self._announce("Stopped hearing your microphone for the recording.")  # type: ignore[attr-defined]
