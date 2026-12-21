"""One real Windows paste into a throwaway window (#4700 / #3467).

The fakes in ``test_text_transaction.py`` prove the ordering; this proves it
against a real message queue, where Ctrl+V is only a request the target reads
the clipboard for later. It borrows the real clipboard for a moment: the
person's text is saved first and put back in ``finally``. Nothing but a tiny
``wx.Frame`` made by the test is ever typed into.
"""

from __future__ import annotations

import sys
import time

import pytest

wx = pytest.importorskip("wx")
from quill.platform.windows.text_injector import InjectionResult  # noqa: E402

pytestmark = [
    pytest.mark.skipif(sys.platform != "win32", reason="Windows clipboard and SendInput"),
    #: Serialized onto one worker under ``-n --dist loadgroup``: this drives the
    #: real system clipboard and injects real keystrokes into the foreground window.
    #: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
    pytest.mark.machine_global,
]


def _open_clipboard() -> None:
    """OpenClipboard, retrying: other programs hold it briefly and often."""
    import win32clipboard

    for attempt in range(100):
        try:
            win32clipboard.OpenClipboard()
            return
        except Exception:  # noqa: BLE001 - pywintypes.error: busy or access denied
            if attempt == 99:
                raise
            time.sleep(0.05)


def _read_clipboard_text() -> str | None:
    import win32clipboard

    _open_clipboard()
    try:
        if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
            return str(win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT))
        return None
    finally:
        win32clipboard.CloseClipboard()


def _write_clipboard_text(text: str) -> None:
    import win32clipboard

    _open_clipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
    finally:
        win32clipboard.CloseClipboard()


def _pump() -> None:
    """Deliver queued window messages (``wx.Yield`` does not in this harness)."""
    import pythoncom

    pythoncom.PumpWaitingMessages()


def _post_paste(box: wx.TextCtrl) -> InjectionResult:
    """Ask the real control to paste, the way Ctrl+V does: queued, read later.

    ``PostMessage`` rather than ``SendInput``: a synthetic Ctrl+V reaches
    whichever window is in front, and a unit test must never type into one it
    did not make. The ordering under test is the same -- the control reads the
    clipboard only when its message loop reaches the request.
    """
    import win32con
    import win32gui

    win32gui.PostMessage(box.GetHandle(), win32con.WM_PASTE, 0, 0)
    return InjectionResult(1, 1)


def test_clipboard_comes_back_only_after_a_real_target_took_the_paste(
    wx_session_app, tmp_path
) -> None:
    pytest.importorskip("win32clipboard")
    from quill.core.external_text import (
        OperationStatus,
        TargetSnapshot,
        TargetState,
        TextCapability,
    )
    from quill.platform.windows.text_transaction import TextTransaction

    saved = _read_clipboard_text()
    backup = tmp_path / "clipboard-before.txt"
    if saved is not None:  # a second copy, in case the restore below ever cannot run
        backup.write_text(saved, encoding="utf-8")
    sentinel = "quill-4700-user-clipboard"
    frame = wx.Frame(None, title="QUILL paste check (throwaway)")
    box = wx.TextCtrl(frame, style=wx.TE_MULTILINE)
    frame.Show()
    try:
        _pump()
        _write_clipboard_text(sentinel)
        seen_clipboard_at_consume: list[str | None] = []

        def target() -> TargetSnapshot:
            return TargetSnapshot(
                target_id="throwaway",
                window_handle=frame.GetHandle(),
                process_id=1,
                control_id="class:edit",
                state=TargetState.SUPPORTED,
                privilege_match=True,
                capabilities=frozenset({TextCapability.INSERT_TEXT}),
            )

        def consumed() -> bool:
            _pump()
            if box.GetValue():
                seen_clipboard_at_consume.append(_read_clipboard_text())
                return True
            return False

        def pump(seconds: float) -> None:
            _pump()
            time.sleep(seconds)

        transaction = TextTransaction(
            target,
            send_paste=lambda: _post_paste(box),
            paste_consumed=consumed,
            sleep=pump,
            timeout_s=10.0,
            paste_settle_s=3.0,
        )
        result = transaction.replace_typed_text(
            "pasted-by-real-ctrl-v", backspace_count=0, use_clipboard=True
        )
        _pump()

        assert result.status is OperationStatus.APPLIED
        assert box.GetValue() == "pasted-by-real-ctrl-v"
        # While the target was reading it, the clipboard still held the payload...
        assert seen_clipboard_at_consume == ["pasted-by-real-ctrl-v"]
        # ...and only afterwards did the person's own text come back.
        assert _read_clipboard_text() == sentinel
    finally:
        frame.Destroy()
        _pump()
        if saved is not None:
            _write_clipboard_text(saved)
