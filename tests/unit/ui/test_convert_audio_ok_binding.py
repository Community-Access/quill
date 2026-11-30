"""The Convert button must actually reach the empty-queue guard.

``_on_convert`` was added to keep the dialog open when nothing is queued, but
nothing bound it, and the test that called the handler directly passed anyway.
This reads the constructor, because that is where the binding has to be.
"""

from __future__ import annotations

from pathlib import Path

_SOURCE = (
    Path(__file__).resolve().parents[3]
    / "quill"
    / "ui"
    / "audio_studio"
    / "convert_audio_dialog.py"
)


def test_ok_button_is_bound_to_the_empty_queue_guard() -> None:
    text = _SOURCE.read_text(encoding="utf-8")
    assert "self.Bind(wx.EVT_BUTTON, self._on_convert, id=wx.ID_OK)" in text
