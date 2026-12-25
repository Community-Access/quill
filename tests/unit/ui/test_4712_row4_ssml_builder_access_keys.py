"""Every SSML Builder action has an access key of its own (#4712 row 4).

The collisions (Spell out / Slow on O, Fast / Play fallback on F, Pitch up /
Use this SSML on U) were fixed in 296a8fa8d, where the source-reading gate
learned to follow the button table. This reads the live dialog instead, with
the optional Play fallback button present, so the answer does not depend on
how the labels happen to be written down.
"""

from __future__ import annotations

import re

import pytest

wx = pytest.importorskip("wx")

from quill.ui.ssml_builder_dialog import SsmlBuilderDialog  # noqa: E402

_MNEMONIC = re.compile(r"&(\w)")


def _claims(window: wx.Window) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for control in window.GetChildren():
        match = _MNEMONIC.search(control.GetLabel().replace("&&", ""))
        if match:
            found.setdefault(match.group(1).lower(), []).append(control.GetLabel())
    return found


def test_ssml_builder_keys_are_unique_with_play_fallback_shown(wx_session_app) -> None:
    frame = wx.Frame(None)
    builder = SsmlBuilderDialog(frame, term="tomato", on_audition=lambda _text: None)
    try:
        claims = _claims(builder.dialog)
        assert {key: labels for key, labels in claims.items() if len(labels) > 1} == {}
        buttons = [c for c in builder.dialog.GetChildren() if isinstance(c, wx.Button)]
        actions = [b for b in buttons if b.GetId() not in (wx.ID_OK, wx.ID_CANCEL)]
        assert len(actions) == 9  # eight inserts and Play fallback
        assert all("&" in b.GetLabel() for b in actions)
        # Enter and Escape serve these two; they take no letter from an action.
        for standard in (wx.ID_OK, wx.ID_CANCEL):
            assert "&" not in builder.dialog.FindWindowById(standard).GetLabel()
    finally:
        builder.dialog.Destroy()
        frame.Destroy()
