"""Optional row-name override for an expressly chosen independent speech layout.

Only MSAA row names are answered here, and the role of a row that has no checkbox in
a list that has them. Focus, selection, hit testing,
child enumeration and default names remain the native report list's answers.
No additional announcement is emitted on arrowing.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def attach(
    wx: Any,
    control: Any,
    describe: Callable[[int], str | None],
    plain_row: Callable[[int], bool] | None = None,
) -> bool:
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

        def GetRole(self, child_id: int) -> tuple[int, int]:  # noqa: N802 - wx callback
            # A list with checkboxes calls every row a checkbox; a folder row is not one.
            if child_id > 0 and plain_row is not None and plain_row(child_id - 1):
                return wx.ACC_OK, wx.ROLE_SYSTEM_LISTITEM
            return wx.ACC_NOT_IMPLEMENTED, 0

    try:
        helper = RowNames(control)
        control.SetAccessible(helper)
        control._cast_spoken_rows = helper
        return True
    except (AttributeError, RuntimeError, NotImplementedError, TypeError):
        return False
