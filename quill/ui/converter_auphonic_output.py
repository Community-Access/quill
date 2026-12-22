"""Process with Auphonic's two finished-file controls: Output format and Output bitrate.

Built here, not in the window, so the window does not grow: the caller hands
over itself and its sizer and gets the pair back, label before control each
time (that order is what a screen reader reads a control's name from).

**Output bitrate** follows the format. MP3, AAC and Opus offer their own rates
with "Use the format's default" first, which sends no bitrate at all. WAV, FLAC,
the video and the preset's own outputs have no bitrate, so the list is disabled
and Tab passes it. Changing the format keeps the chosen rate when the new format
offers it and otherwise goes back to the format's default; nothing is announced,
because the reader says the list's value when focus reaches it (GATE-13).

Every rule and every word about formats and rates is
:mod:`quill.core.publish.auphonic_outputs`. Access keys: F and B, both free in
Process with Auphonic (GATE-14; the window's own test asserts no letter is
claimed twice). Each control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.publish import auphonic_outputs as outputs
from quill.core.publish.auphonic_video import format_rows
from quill.ui.accessible_names import set_accessible_name

NO_BITRATE = "Not used with this format"


class OutputControls:
    """The Output format and Output bitrate lists of Process with Auphonic."""

    def __init__(self, parent: wx.Window, root: wx.BoxSizer, initial: Any) -> None:
        root.Add(wx.StaticText(parent, label="Output &format:"), 0, wx.LEFT | wx.TOP, 8)
        self.formats = format_rows(initial.videos)
        self.format = wx.Choice(parent, choices=[label for _key, label in self.formats])
        keys = [key for key, _label in self.formats]
        self.format.SetSelection(
            keys.index(initial.output_format) if initial.output_format in keys else 0
        )
        set_accessible_name(self.format, "Output format")
        self.format.SetHelpText(
            "The format the results come back in: whatever the preset says, or one "
            "format for every production. WAV comes in 16-bit and 24-bit, and AAC in "
            "an M4A or an MP4 file (sound only). A multitrack production saves only the "
            "final mix. With a video in the queue the list also offers the video "
            "back with its processed sound; any other format returns sound only."
        )
        root.Add(self.format, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(parent, label="Output &bitrate:"), 0, wx.LEFT | wx.TOP, 8)
        self.bitrate = wx.Choice(parent)
        set_accessible_name(self.bitrate, "Output bitrate")
        self.bitrate.SetHelpText(
            "How much data each second of MP3, AAC or Opus sound uses, in kilobits per "
            "second: higher keeps more detail and makes a larger file. Use the format's "
            "default lets Auphonic choose and sends no bitrate. It applies to the output "
            "format above, not to a second format. WAV, FLAC, a video and the preset's own "
            "outputs have no bitrate, so this list is unavailable for them."
        )
        root.Add(self.bitrate, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self._rates: tuple[tuple[str, str], ...] = ()
        self._fill(initial.bitrate)
        self.format.Bind(wx.EVT_CHOICE, self._on_format)

    def _on_format(self, event: Any) -> None:
        self._fill(self.chosen_bitrate())
        event.Skip()

    def _fill(self, wanted: str) -> None:
        """Offer the chosen format's rates, keeping *wanted* when it is one of them."""
        self._rates = outputs.bitrate_rows(self.chosen_format())
        self.bitrate.Set([words for _rate, words in self._rates] or [NO_BITRATE])
        rates = [rate for rate, _words in self._rates]
        self.bitrate.SetSelection(rates.index(wanted) if wanted in rates else 0)
        self.bitrate.Enable(bool(self._rates))

    def chosen_format(self) -> str:
        return str(self.formats[max(0, self.format.GetSelection())][0])

    def chosen_bitrate(self) -> str:
        """The rate in kbps, or ``""`` for the format's default (and for no bitrate)."""
        if not self._rates:
            return outputs.FORMAT_DEFAULT
        return self._rates[max(0, self.bitrate.GetSelection())][0]
