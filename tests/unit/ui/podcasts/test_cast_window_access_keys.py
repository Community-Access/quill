"""GATE-14 at run time for Cast windows the source-level gate cannot see whole.

``check_access_keys.py`` reads ``wx.<Control>(label=...)`` calls inside a
``wx.Dialog`` or ``wx.Frame`` subclass. Download Queue Order builds its move
buttons from a tuple table, in a class that only *holds* a ``wx.Dialog``, so
"Move to &Front" and "Re&fresh" both claimed Alt+F there unseen (2026-12-15).
These build the real windows and walk the controls they really have.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from tests.unit.ui.test_menu_bar_versus_controls import _control_labels, duplicates  # noqa: E402


def _waiting(item_id: str) -> SimpleNamespace:
    return SimpleNamespace(
        item_id=item_id, show_id="s", episode_guid=item_id, destination=Path(f"{item_id}.mp3")
    )


def test_download_queue_order_claims_each_access_key_once(wx_session_app) -> None:
    from quill.ui.podcasts.download_order import DownloadOrderDialog

    parent = wx.Frame(None)
    entries = [_waiting("one"), _waiting("two")]
    host = SimpleNamespace(
        frame=parent,
        _podcast_download_queue=SimpleNamespace(waiting_items=lambda: entries),
        _podcast_library=SimpleNamespace(find_show=lambda _id: None),
        _announce=lambda _text: None,
    )
    order = DownloadOrderDialog(host)
    try:
        labels = _control_labels(order.dialog)
        assert "Move to &Front" in labels, "the list's help promises Alt+F moves to the front"
        assert "&Refresh" in labels
        assert "Close" in labels, "Close carries no access key (GATE-14)"
        assert duplicates(order.dialog) == []
    finally:
        order.dialog.Destroy()
        parent.Destroy()


def test_open_episode_link_close_has_no_access_key(wx_session_app) -> None:
    from quill.ui.podcasts.episode_link_window import EpisodeLinkWindow

    parent = wx.Frame(None)
    host = SimpleNamespace(
        frame=parent, _safe_mode=False, _announce=lambda _text: None, _task_manager=None
    )
    window = EpisodeLinkWindow(host)
    try:
        labels = _control_labels(window.frame)
        assert "Close" in labels and "&Close" not in labels
        assert duplicates(window.frame) == []
    finally:
        window.frame.Destroy()
        parent.Destroy()
