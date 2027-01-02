"""Play Checked Chapters, the window QUILL Player and QUILL Cast share."""

from __future__ import annotations

import pytest

wx = pytest.importorskip("wx")

from quill.core.media.checked_chapters import Interval  # noqa: E402
from quill.ui.media import checked_chapters_dialog as picker  # noqa: E402

ROWS = (Interval("One", 0, 1000), Interval("Two", 1000, 2000), Interval("Three", 2000, 3000))


@pytest.mark.parametrize("playing", [False, True])
def test_nothing_is_checked_and_starting_says_so(playing):
    if not picker.supported():
        pytest.skip("needs wxPython 4.4")
    app = wx.GetApp() or wx.App()
    frame = wx.Frame(None)
    said: list[str] = []
    ended: list[int] = []
    dialog = picker.CheckedChaptersDialog(
        frame, ROWS, playing=playing, active=False, announce=said.append
    )
    try:
        dialog.EndModal = ended.append
        assert dialog.checked() == set()
        assert dialog.summary.GetValue() == "0 of 3 chapters checked"
        assert dialog.start.IsEnabled() and dialog.finish.IsEnabled()
        for finish in (False, True):
            dialog._accept(finish)
        assert said == [picker.NOTHING_CHECKED] * 2
        assert ended == []
        dialog.list.CheckItem(1, True)
        dialog._accept(False)
        assert ended == [wx.ID_OK]
        assert dialog.checked() == {1}
        assert dialog.finish_current is False
    finally:
        dialog.Destroy()
        frame.Destroy()
        assert app is not None
