"""The text box inside a ``wx.TextEntryDialog``.

wxPython gives that dialog no way to ask for its own text box: there is no
``GetTextCtrl``. Three agent windows called it all the same, and each raised
instead of opening (2026-12-31): Find Messages in Open Agent Tasks, a typed
answer to an agent's question, and Edit Queued Message.
"""

from __future__ import annotations

from typing import Any

__all__ = ["text_entry_field"]


def text_entry_field(dialog: Any) -> Any | None:
    """*dialog*'s text box, for its help text or focus; None if there is none."""
    import wx

    waiting = list(dialog.GetChildren())
    while waiting:
        child = waiting.pop(0)
        if isinstance(child, wx.TextCtrl):
            return child
        waiting.extend(child.GetChildren())
    return None
