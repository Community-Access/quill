"""Answer Scan's modal dialogs in the native smokes without keeping the dialog.

Patching ``show_modal_dialog`` with ``patch(..., return_value=wx.ID_OK)`` or
``side_effect=`` installs a ``MagicMock``, and a mock keeps every argument it
was called with -- the dialog itself -- in ``call_args``. A mock's internals
are a reference cycle, so once the patch ends the dialog is not freed when its
``with`` block closes, as it is in the app, but whenever the garbage collector
next runs, on whichever thread happens to allocate at that moment. In the
page-order smoke that was the Scan worker thread importing a module, and the
dialog's native wx teardown then ran there while the UI thread was inside
``wx.Yield``: heap corruption (0xc0000374) or ``Fatal Python error: Aborted``
on every run on the GitHub Windows runner (Scan 1.1, December 2026).

``answer_modal`` patches with a plain function instead: it records nothing,
so every dialog is freed on the UI thread the moment its ``with`` block closes,
exactly as in the real app.
"""

from collections.abc import Callable
from typing import Any
from unittest.mock import patch

import wx


def _answerer(answer: int | Callable[..., int]) -> Callable[..., int]:
    if callable(answer):
        return answer

    def answer_with(*_args: Any, **_kwargs: Any) -> int:
        return answer

    return answer_with


def answer_modal(target: str, answer: int | Callable[..., int] = wx.ID_OK):
    """Patch the ``show_modal_dialog`` at dotted *target*; *answer* is a code or a function."""
    return patch(target, new=_answerer(answer))


def answer_modal_on(owner: object, answer: int | Callable[..., int] = wx.ID_OK):
    """As :func:`answer_modal`, for ``owner.show_modal_dialog``."""
    return patch.object(owner, "show_modal_dialog", new=_answerer(answer))
