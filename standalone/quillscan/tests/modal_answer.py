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

``refuse_unanswered_modals`` is the other half. A native smoke runs with nobody
at the keyboard, so a dialog it forgot to answer does not fail: it waits for a
key that never comes until the job's 90-minute timeout cancels it, with no hint
of which dialog. That is how Image > Crop gaining a chooser (December 2026)
looked in the package job. Inside the guard every real modal -- a dialog's
``ShowModal`` and ``wx.MessageBox`` -- returns Cancel at once and is recorded,
and leaving the guard fails the test, naming each dialog.
"""

from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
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


def choose_scan_pages(dialog, indices, *, initial, highlight=None) -> int:
    """Drive the real chooser, never replace the selection getter.

    On wx4.4 Windows the check state is independent of the highlighted row.
    On the retained fallback explicitly transfer the native selected values as OK does.
    """
    import sys

    from quill.apps.scan_checked_rows import CheckedPagesDialog, native_checks_available

    expected = tuple(sorted(indices))
    if sys.platform == "win32" and wx.VERSION[:2] >= (4, 4):
        if not native_checks_available() or not isinstance(dialog, CheckedPagesDialog):
            raise AssertionError("Windows wxPython 4.4 must exercise the checked page list")

    if isinstance(dialog, CheckedPagesDialog):
        rows = dialog.rows
        if dialog.GetSelections() != tuple(initial):
            raise AssertionError("Unexpected initial checked pages")
        rows.SetCheckedItems(())
        # Deliberately check rows in the supplied non-document order.
        for index in indices:
            rows.CheckItem(index, True)
        if highlight is not None:
            rows.Focus(highlight)
            rows.Select(highlight)
            if rows.GetFirstSelected() != highlight or rows.IsItemChecked(highlight):
                raise AssertionError("Highlighted but unchecked page is not an intended check")
        dialog.update_summary()
        summary = f"{len(expected)} of {len(dialog.labels)} checked."
        if expected:
            summary += "\n" + "\n".join(dialog.labels[i] for i in expected)
        if dialog.summary.GetValue().splitlines() != summary.splitlines():
            raise AssertionError("Checked page review did not mirror the actual checked rows")
    elif isinstance(dialog, wx.MultiChoiceDialog):
        dialog.SetSelections(list(indices))
        if not dialog.TransferDataFromWindow():
            raise AssertionError("Native selection could not transfer")
    else:
        raise AssertionError(f"Unexpected page chooser: {type(dialog).__name__}")

    if tuple(sorted(dialog.GetSelections())) != expected:
        raise AssertionError("Actual chooser selection did not match the reviewed pages")
    return wx.ID_OK


def _modal_classes() -> list[type]:
    """Every wx dialog class that defines its own ``ShowModal``."""
    import wx.adv

    found: list[type] = []
    for namespace in (wx, wx.adv):
        for value in vars(namespace).values():
            if (
                isinstance(value, type)
                and issubclass(value, wx.Dialog)
                and "ShowModal" in vars(value)
                and value not in found
            ):
                found.append(value)
    return found


@contextmanager
def refuse_unanswered_modals() -> Iterator[list[str]]:
    """Fail, instead of hanging, when a smoke reaches a modal it did not answer.

    Yields the list of refused dialogs; on leaving the block an
    ``AssertionError`` names them. The refusal itself returns Cancel, so the
    command under test unwinds rather than waiting, even when the exception
    would otherwise be swallowed by wx's event dispatch.
    """
    refused: list[str] = []

    def show_modal(dialog: Any) -> int:
        title = dialog.GetTitle() if hasattr(dialog, "GetTitle") else ""
        refused.append(f"{type(dialog).__name__} {title!r}")
        return wx.ID_CANCEL

    def message_box(message: str, caption: str = "", *_args: Any, **_kwargs: Any) -> int:
        refused.append(f"MessageBox {caption!r}: {message[:80]!r}")
        return wx.CANCEL

    with ExitStack() as stack:
        for cls in _modal_classes():
            stack.enter_context(patch.object(cls, "ShowModal", new=show_modal))
        stack.enter_context(patch.object(wx, "MessageBox", new=message_box))
        try:
            yield refused
        except Exception as error:
            # The Cancel usually trips a later assertion first; name the cause.
            if refused:
                raise AssertionError(_refused_message(refused)) from error
            raise
    if refused:
        raise AssertionError(_refused_message(refused))


def _refused_message(refused: list[str]) -> str:
    return (
        "A smoke reached a modal it did not answer (on the runner it would wait "
        "forever): " + "; ".join(refused)
    )
