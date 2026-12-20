"""No RichEdit module retypes the shared user32.SendMessageW (#4698 row 3).

``ctypes.windll.user32.SendMessageW`` is one object for the whole process.
Printing, the RTF surface and table insertion each set its ``argtypes`` to a
different prototype, so whichever ran last decided how every other module's
calls were marshalled -- pagination's pointer argument could be passed as an
integer, or the reverse, depending on import order.
"""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows RichEdit only")


def test_importing_and_using_the_richedit_modules_leaves_the_shared_function_alone() -> None:
    import ctypes

    shared = ctypes.windll.user32.SendMessageW
    before = shared.argtypes
    import quill.ui.richedit_printing  # noqa: F401
    import quill.ui.richedit_rtf_surface  # noqa: F401
    from quill.ui.richedit_tables import insert_rtf

    class _Surface:
        def GetHandle(self) -> int:
            return 0  # no window: SendMessageW returns 0 and does nothing

    insert_rtf(_Surface(), r"{\rtf1 x}")
    assert ctypes.windll.user32.SendMessageW.argtypes == before
