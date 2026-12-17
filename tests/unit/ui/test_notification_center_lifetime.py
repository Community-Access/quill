"""The Notification Center dialog is destroyed once it closes.

Tracker #3816 row 43: when the host supplied ``_show_modal_dialog`` (every real
host does), ``open_notification_center`` showed the dialog and never destroyed
it, so each visit left a hidden top-level window parented to the frame -- one
more window a screen reader's window list and Alt+Tab bookkeeping could trip
over, and one more listbox holding the whole list in memory.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")


def _watch_destroy(dialog: Any, destroyed: list[Any]) -> None:
    """Record ``Destroy`` on *dialog*: a top-level window's destruction is
    deferred to idle time, so nothing on the window itself says so yet."""
    real = dialog.Destroy

    def destroy() -> bool:
        destroyed.append(dialog)
        return bool(real())

    dialog.Destroy = destroy


def _host(frame: Any, shown: list[Any], destroyed: list[Any], result: int) -> SimpleNamespace:
    def show(dialog: Any, label: str) -> int:
        shown.append((dialog, label))
        _watch_destroy(dialog, destroyed)
        return result

    return SimpleNamespace(frame=frame, _announce=lambda _m: None, _show_modal_dialog=show)


@pytest.mark.parametrize("result", [wx.ID_CANCEL, wx.ID_OK])
def test_the_dialog_is_destroyed_after_the_host_shows_it(
    wx_session_app: Any, tmp_path: Path, result: int
) -> None:
    from quill.ui.notification_center import TITLE, open_notification_center

    frame = wx.Frame(None)
    try:
        shown: list[Any] = []
        destroyed: list[Any] = []
        host = _host(frame, shown, destroyed, result)
        open_notification_center(host, path=tmp_path / "notifications.json")
        assert len(shown) == 1
        dialog, label = shown[0]
        assert label == TITLE
        assert destroyed == [dialog]
    finally:
        frame.Destroy()


def test_the_dialog_is_destroyed_even_when_showing_it_fails(
    wx_session_app: Any, tmp_path: Path
) -> None:
    from quill.ui.notification_center import open_notification_center

    frame = wx.Frame(None)
    try:
        shown: list[Any] = []
        destroyed: list[Any] = []

        def boom(dialog: Any, label: str) -> int:
            shown.append(dialog)
            _watch_destroy(dialog, destroyed)
            raise RuntimeError("modal loop failed")

        host = SimpleNamespace(frame=frame, _announce=lambda _m: None, _show_modal_dialog=boom)
        with pytest.raises(RuntimeError):
            open_notification_center(host, path=tmp_path / "notifications.json")
        assert shown and destroyed == shown
    finally:
        frame.Destroy()
