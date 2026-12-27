"""Real native practice readers. No app task, files or provider are created."""

import os
import sys

import pytest
import wx

from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT, PRACTICE_INSTRUCTION
from quill.ui.agent_practice_dialog import AgentPracticeDialog


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
@pytest.mark.parametrize("look", LOOK_IDS)
def test_native_practice_uses_sample_model_only(wx_session_app, look):
    frame = wx.Frame(None, title="Practice test")
    announced = []
    dialog = AgentPracticeDialog(frame, look=look, supported=LOOK_IDS, announce=announced.append)
    try:
        dialog.Show()
        assert dialog.pages.GetPageCount() == 3
        assert dialog.instruction.GetValue() == PRACTICE_INSTRUCTION
        assert not dialog.instruction.IsEditable()
        dialog._act(dialog._run)
        assert dialog.pages.GetSelection() == 1
        assert dialog.session.record_id is not None
        dialog._act(dialog._review)
        assert dialog.pages.GetSelection() == 2
        assert dialog.hunks.GetCount() == 2
        dialog.hunks.SetSelection(0)
        dialog._act(lambda: dialog._decide(True))
        dialog.hunks.SetSelection(1)
        dialog._act(lambda: dialog._decide(False))
        assert "## Community news" in dialog.session.document.splitlines()
        assert "#### Coming events" in dialog.session.document.splitlines()
        dialog._act(dialog.session.undo)
        assert dialog.session.document == PRACTICE_DOCUMENT
        dialog.close_sample()
        assert dialog.session.document == PRACTICE_DOCUMENT
    finally:
        dialog.Destroy()
        frame.Destroy()


def test_direct_unavailable_guided_refused_before_wx_construction():
    with pytest.raises(ValueError):
        AgentPracticeDialog(None, look="guided", supported={"classic"}, announce=lambda _: None)
