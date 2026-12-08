"""Text indexes and control positions agree, in plain and rich boxes alike.

A plain multi-line box on Windows counts each line break as two positions; an
index into GetValue() used as a position lands early by one per line above it.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui.text_positions import control_position, text_index  # noqa: E402

TEXT = "first line\nsecond \U0001f600 line\n\nfourth line"


@pytest.fixture(params=[0, wx.TE_RICH2], ids=["plain", "rich"])
def box(request: Any, wx_session_app: Any) -> Any:
    frame = wx.Frame(None)
    control = wx.TextCtrl(frame, style=wx.TE_MULTILINE | request.param, value=TEXT)
    yield control
    frame.Destroy()


def test_every_index_round_trips(box: Any) -> None:
    for index in range(len(TEXT) + 1):
        assert text_index(box, TEXT, control_position(box, TEXT, index)) == index


def test_the_caret_lands_on_the_character_the_index_names(box: Any) -> None:
    index = TEXT.index("fourth")
    box.SetInsertionPoint(control_position(box, TEXT, index))
    start = box.GetInsertionPoint()
    assert box.GetRange(start, start + 6) == "fourth"
