"""Preferences: the two notification switches (complete.md section 7, R-NOTIFY).

QUILL's settings ``notify_transcription_finished`` and ``toasts_enabled``
(Settings, Transcription), under QUILL's names and defaults: a Windows
notification when a transcription or a speech model download finishes while
QUILL Lite is not in front, and the switch for every such notification. The
decision itself is the family's (:mod:`quill.core.transcription_notify`).

Built right after the two feedback choosers ("When a command does something,
give me" and "When a search misses"), so Tab goes from how results sound to
how they reach you when you are elsewhere.

Its own module because ``lite_preferences.py`` sits near the line cap (GATE-11).
Neither box has an access key. The only letters Preferences leaves free are J
and Z, and neither is in either label: O, the obvious one, is "Open QUILL Lite
instead of Notepad" (``TextEditorPrefs``, ``notepad_key="o"``), and a duplicate
would make Windows cycle between two controls instead of pressing either
(GATE-14). Tab reaches both.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["NotifyPrefs"]

NOTIFY_LABEL = "Notify when a transcription finishes"
NOTIFY_HELP = (
    "On: a Windows notification, Transcript ready, when a transcription or a "
    "speech model download finishes while QUILL Lite is not in front; your "
    "screen reader reads it, and choosing it opens the result. Off: QUILL Lite "
    "says the result instead, and the notice is still kept in Notifications. "
    "The result is told to you once either way, and a failure always is, even "
    "in Quiet Hours. QUILL has the same setting."
)
TOASTS_LABEL = "Show Windows notifications for transcriptions and downloads"
TOASTS_HELP = (
    "Off: QUILL Lite shows no Windows notification for a transcription or a "
    "download, failures included, and says the result aloud instead. "
    "Notifications still keeps every record. QUILL has the same setting."
)


class NotifyPrefs:
    """The two check boxes, built into QUILL Lite's Preferences; :meth:`apply` on OK."""

    def __init__(self, dialog: Any, sizer: Any, settings: Any, *, pad: int = 8) -> None:
        self._settings = settings
        self.notify = wx.CheckBox(dialog, label=NOTIFY_LABEL)
        self.notify.SetHelpText(NOTIFY_HELP)
        self.notify.SetValue(bool(getattr(settings, "notify_transcription_finished", True)))
        sizer.Add(self.notify, 0, wx.LEFT | wx.RIGHT, pad)
        self.toasts = wx.CheckBox(dialog, label=TOASTS_LABEL)
        self.toasts.SetHelpText(TOASTS_HELP)
        self.toasts.SetValue(bool(getattr(settings, "toasts_enabled", True)))
        sizer.Add(self.toasts, 0, wx.LEFT | wx.RIGHT, pad)

    def apply(self) -> bool:
        """Write both boxes back; ``True`` when either changed."""
        before = (
            bool(getattr(self._settings, "notify_transcription_finished", True)),
            bool(getattr(self._settings, "toasts_enabled", True)),
        )
        self._settings.notify_transcription_finished = bool(self.notify.GetValue())
        self._settings.toasts_enabled = bool(self.toasts.GetValue())
        return before != (
            self._settings.notify_transcription_finished,
            self._settings.toasts_enabled,
        )
