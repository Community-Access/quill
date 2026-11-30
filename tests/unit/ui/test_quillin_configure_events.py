"""Configure Events keeps the real error when the modal fails (#2739)."""

from __future__ import annotations

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.ui.main_frame import MainFrame  # noqa: E402


def test_a_failing_modal_raises_its_own_error_not_unbound_local() -> None:
    assert shared_wx_app() is not None
    frame = wx.Frame(None)
    host = MainFrame.__new__(MainFrame)
    host._wx = wx

    def boom(_dialog, _title):
        raise RuntimeError("modal failed")

    host._show_modal_dialog = boom  # type: ignore[method-assign]
    try:
        with pytest.raises(RuntimeError, match="modal failed"):
            host._open_event_toggle_dialog(frame, "demo", ())
    finally:
        frame.Destroy()
