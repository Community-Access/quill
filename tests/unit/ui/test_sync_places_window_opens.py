"""Carry My Place Between Machines opens: the real window, really laid out.

Quill Cast 2.0.0 and 2.0.1 could not open it (2026-12-31). Four controls in its
"What goes in that folder" group were children of the group's box and seven were
children of the dialog; wx refuses to lay out that mixture, so the constructor
raised. The other tests of this window build it without wx and saw nothing.
"""

from __future__ import annotations

import pytest

from quill.core.sync.places_config import PlacesConfig
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


@pytest.mark.parametrize("allow_collections", [False, True], ids=["quill", "cast"])
@pytest.mark.parametrize("sharing", [False, True])
def test_the_window_builds_and_shows(allow_collections: bool, sharing: bool) -> None:
    from quill.ui.sync_places_dialog import SyncPlacesDialog

    app = shared_wx_app()
    shown: list[str] = []

    def show(dialog, title: str) -> int:
        dialog.Layout()
        group = [
            child
            for child in dialog.GetChildren()
            if isinstance(child, wx.StaticBox) and child.GetLabel() == "What goes in that folder"
        ]
        assert len(group) == 1
        labels = [child.GetLabel() for child in group[0].GetChildren()]
        assert "&Encrypted, for my other QUILL machines" in labels
        assert "Podcasts followed on &another device:" in labels
        assert "Share fol&ders, and which folder each podcast is in" in labels
        assert ("S&hare the podcast lists I follow" in labels) is allow_collections
        assert not [text for text in labels if "(&" in text or "guarded" in text]
        # The rules answer only while podcasts are shared.
        assert window._follow_new.IsEnabled() is sharing
        assert window._unfollows.IsEnabled() is sharing
        for box in (window._folders, window._speed, window._new_share):
            assert box.IsEnabled() is sharing
        shown.append(title)
        return wx.ID_CANCEL

    window = SyncPlacesDialog(
        None,
        config=PlacesConfig(share_subscriptions=sharing),
        show_modal_dialog=show,
        allow_collections=allow_collections,
    )
    assert window.show() == wx.ID_CANCEL
    assert shown == ["Carry My Place Between Machines"]
    assert app is not None
