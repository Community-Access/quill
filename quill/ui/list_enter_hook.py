"""Enter on a list inside a dialog does the list's action, not the default button's.

On Windows a ``wx.Dialog`` (and a frame with a default item) takes Enter for its
default button before the focused ``wx.ListBox`` or ``wx.ListCtrl`` sees an
``EVT_KEY_DOWN``. So a list whose action is bound to double-click, or even to
``EVT_KEY_DOWN``, can still lose Enter to Save, OK or Close -- which closes the
dialog instead of acting on the row. ``EVT_CHAR_HOOK`` on the window runs first,
so that is where the decision is made: Enter with no modifier, while the list
itself has focus, runs the list's action and is consumed; every other key, and
Enter anywhere else in the window, carries on exactly as before.

The pattern was proven in Quill Weather's Add Location dialog
(``quill/ui/weather/add_location_dialog.py``) and is shared here so each dialog
does not write it again.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["bind_enter_on_list"]


def bind_enter_on_list(
    window: Any, control: Any, action: Callable[[], object]
) -> Callable[[Any], None]:
    """Bind ``EVT_CHAR_HOOK`` on *window* so Enter on *control* runs *action*.

    Returns the hook itself, so a test can press Enter without a real keyboard.
    *window* keeps any char hook it already had: this one skips every key it
    does not take, and wx then runs the earlier binding.
    """
    import wx

    def _on_char_hook(event: Any) -> None:
        if (
            event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
            and not event.HasAnyModifiers()
            and wx.Window.FindFocus() is control
        ):
            action()
            return  # consumed: the default button must not also fire
        event.Skip()

    window.Bind(wx.EVT_CHAR_HOOK, _on_char_hook)
    return _on_char_hook
