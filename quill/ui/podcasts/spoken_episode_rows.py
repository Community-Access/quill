"""Optional row-name override for an expressly chosen independent speech layout.

Only MSAA row names are answered here. Role, focus, selection, hit testing,
child enumeration and default names remain the native report list's answers.
No additional announcement is emitted on arrowing.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def attach(wx: Any, control: Any, describe: Callable[[int], str | None]) -> bool:
    if not hasattr(wx, "Accessible"):
        return False

    class RowNames(wx.Accessible):
        def GetName(self, child_id: int) -> tuple[int, str]:  # noqa: N802 - wx callback
            if child_id > 0:
                try:
                    name = describe(child_id - 1)
                except (IndexError, RuntimeError):
                    name = None
                if name:
                    return wx.ACC_OK, name
            return wx.ACC_NOT_IMPLEMENTED, ""

    try:
        helper = RowNames(control)
        control.SetAccessible(helper)
        control._cast_spoken_rows = helper
        return True
    except (AttributeError, RuntimeError, NotImplementedError, TypeError):
        return False
