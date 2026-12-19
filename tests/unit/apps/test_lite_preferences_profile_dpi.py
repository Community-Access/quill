"""The Preferences feature-profile impact box is sized in DIPs (#3181).

At 200 percent a raw 560-pixel width made it half as wide as the rest of the
dialog, cramping the one paragraph that says what a profile does.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")


def test_the_impact_box_width_follows_the_display_scale(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.ui.dpi as dpi
    from quill.apps import lite_preferences_profile as profile
    from quill.core.app_features import AppArea, AppFeatureSettings, AppProfile

    monkeypatch.setattr(dpi, "scale_factor", lambda _window: 2.0)
    dialog = wx.Dialog(None)
    try:
        row = profile.ProfileRow(
            dialog,
            wx.BoxSizer(wx.VERTICAL),
            AppFeatureSettings(app_id="lite"),
            [AppArea("format", "Format")],
            [AppProfile("everything", "Everything", "All of it.")],
            SimpleNamespace(),
            None,
        )
        assert row.impact.GetSize().GetWidth() == 2 * profile._IMPACT_WIDTH
    finally:
        dialog.Destroy()
