"""The Effects window's two halves are group boxes a screen reader names on Tab.

Review, 2026-12-14: "Heard while rehearsing and recording" and "Applied when
the recording is saved" were plain text above the controls, so tabbing into
Compression or Equalization never said which half it was in -- and the two
halves behave differently. A group box names its controls only when they are
its children, so that is what is checked: every control's parent is the box
with the right label, and the caption that names it shares that parent.
"""

from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


def test_each_control_is_inside_its_named_group(wx_session_app):
    import wx

    from quill.apps.capture_effects import EffectsDialog
    from quill.core.capture_source_effects import SourceEffects

    dialog = EffectsDialog(None, "Zoom", SourceEffects())
    try:
        live, on_save = dialog.groups
        assert isinstance(live, wx.StaticBox) and isinstance(on_save, wx.StaticBox)
        assert live.GetLabel() == "Heard while rehearsing and recording"
        assert on_save.GetLabel() == (
            "Applied when the recording is saved, not heard while rehearsing"
        )
        for control in (
            dialog.compression,
            dialog.threshold,
            dialog.ratio,
            dialog.gate,
            dialog.bass_cut,
            dialog.limiter,
        ):
            assert control.GetParent() is live
        for control in (dialog.eq, dialog.deesser, dialog.noise, dialog.hum, dialog.loudness):
            assert control.GetParent() is on_save
        # Each caption is still the sibling created just before its control,
        # inside the same box: that is the control's spoken name on Windows.
        for control in (dialog.compression, dialog.threshold, dialog.eq, dialog.loudness):
            siblings = list(control.GetParent().GetChildren())
            caption = siblings[siblings.index(control) - 1]
            assert isinstance(caption, wx.StaticText)
        # No stray heading text is left outside the boxes.
        loose = [child for child in dialog.GetChildren() if isinstance(child, wx.StaticText)]
        assert loose == []
        assert dialog.value() == SourceEffects()  # building it changed nothing
    finally:
        dialog.Destroy()
