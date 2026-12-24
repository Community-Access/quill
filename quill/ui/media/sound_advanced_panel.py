"""The Advanced page: the numbers behind every sound effect's words.

The Effects page offers words -- Off, Light, Medium, Strong -- and this page
shows what each word is, in the playback engine's own terms, and the whole
chain playing now in the order it is applied (winamp.md part 4: "the raw
numbers live on an Advanced page"). It is read-only text, so the arrow keys
read it line by line and the lines can be copied; nothing here changes the
sound, which keeps the words the one place a setting is made.
"""

from __future__ import annotations

import wx

from quill.core.media.sound_effects import advanced_lines
from quill.ui.spoken_name import set_spoken_name

__all__ = ["SoundAdvancedPanel"]


class SoundAdvancedPanel(wx.Panel):
    """Read-only: what each effect's steps mean, and the chain playing now."""

    def __init__(self, parent: wx.Window) -> None:
        super().__init__(parent)
        self.SetName("Advanced")
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="The numbers behind the sound:"), 0, wx.ALL, 6)
        self._text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        set_spoken_name(self._text, "The numbers behind the sound")
        self._text.SetHelpText(
            "The numbers behind the sound: first the chain playing now, filter "
            "by filter in the order it is applied, then what every step on the "
            "Effects page means in the playback engine's own terms. It is "
            "read-only: change the sound on the Audio and Effects pages, and "
            "this follows. The arrows read it line by line and Ctrl+C copies. "
            "Escape (or Ctrl+Alt+P) goes back to the Deck."
        )
        root.Add(self._text, 1, wx.EXPAND | wx.ALL, 6)
        self.SetSizer(root)
        self.show([], engine_ok=True)

    def show(self, chain: list[str], *, engine_ok: bool) -> None:
        """Rewrite the page for *chain*, silently, keeping the reader's place."""
        if not engine_ok:
            playing = ["No effects are playing: they need the libmpv playback engine."]
        elif chain:
            playing = [f"{number}. {step}" for number, step in enumerate(chain, start=1)]
        else:
            playing = ["Nothing: every effect is off."]
        lines = ["Playing now, in order:", *playing, "", "What each step means:", *advanced_lines()]
        text = "\n".join(lines)
        if self._text.GetValue() != text:
            where = self._text.GetInsertionPoint()
            self._text.ChangeValue(text)
            self._text.SetInsertionPoint(min(where, self._text.GetLastPosition()))
