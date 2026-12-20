"""Drive the scale-sensitive Inline Notes and Insert Image constructors."""

import sys
from unittest.mock import MagicMock

import pytest

from quill.ui.inline_notes_list_dialog import show_inline_notes_list


class _Built(Exception):
    """End the synthetic constructor once the relevant controls exist."""


def test_inline_note_columns_use_the_list_scale(monkeypatch):
    wx = MagicMock()
    wx.ListCtrl.return_value.GetDPIScaleFactor.return_value = 2
    wx.BoxSizer.side_effect = [MagicMock(), _Built]
    monkeypatch.setitem(sys.modules, "wx", wx)
    with pytest.raises(_Built):
        show_inline_notes_list(wx, None, None, None)
    assert [c.kwargs["width"] for c in wx.ListCtrl.return_value.InsertColumn.call_args_list] == [
        600,
        120,
        520,
        200,
    ]


@pytest.mark.parametrize("html,height", [(False, 520), (True, 640)])
def test_insert_image_minimum_scales_both_dimensions(monkeypatch, html, height):
    from quill.ui import insert_image_dialog as image

    wx = MagicMock()
    wx.Dialog.return_value.GetDPIScaleFactor.return_value = 2
    wx.BoxSizer.side_effect = _Built
    monkeypatch.setattr(image, "wx", wx)
    monkeypatch.setitem(sys.modules, "wx", wx)
    with pytest.raises(_Built):
        image.InsertImageDialog(None, html_mode=html)
    wx.Size.assert_called_once_with(960, height)
