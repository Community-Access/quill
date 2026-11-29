"""The two "share with QUILL" switches in Preferences, in a portable copy.

A portable copy keeps to its own folder and settings (decided 2026-11-28), so it
never reads or writes the QUILL on the computer it is plugged into. The two
switches that point QUILL Lite at QUILL's folder are therefore off there and
cannot be turned on; the label says why, so a listener who tabs to a disabled box
is not left to guess.
"""

from __future__ import annotations

import wx

from quill.core.lite.paths import is_portable


def set_shared(box: wx.CheckBox, value: object) -> None:
    """Show a sharing switch: its saved value, or off and unavailable when portable."""
    if not is_portable():
        box.SetValue(bool(value))
        return
    box.SetValue(False)
    box.SetLabel(box.GetLabel() + " (not available in a portable copy)")
    box.Enable(False)
