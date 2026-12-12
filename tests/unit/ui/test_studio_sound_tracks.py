"""Sound tracks in QUILL Studio, as in Capture (missing.md: one track, separate or both)."""

from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)

wx = pytest.importorskip("wx")

from tests.unit.ui.test_studio_demo_ui import parent  # noqa: E402, F401


def _window(parent, tmp_path, saved):  # noqa: F811
    from quill.ui.studio_demo_dialog import RecordDemoDialog
    from tests.unit.ui.test_studio_demo_ui import ACTIVE, DESKTOP, DISPLAY, EDGE, _callbacks

    callbacks, _ = _callbacks()
    return RecordDemoDialog(
        parent, [DESKTOP, DISPLAY, EDGE, ACTIVE], callbacks, saved, str(tmp_path)
    )


@pytest.mark.parametrize(
    ("saved", "shown"),
    [
        ({}, "One mixed track"),
        ({"keep_stems": True}, "Both: one mixed track and separate tracks"),  # old Keep stems
        ({"tracks": "separate"}, "Separate tracks"),
    ],
)
def test_the_choice_reads_old_and_new_preferences(parent, tmp_path, saved, shown):  # noqa: F811
    dialog = _window(parent, tmp_path, saved)
    try:
        assert dialog.stems.GetStringSelection() == shown
    finally:
        dialog.Destroy()


def test_the_choice_reaches_the_plan_and_is_remembered(parent, tmp_path):  # noqa: F811
    from quill.core.demo_recording_session import preferences_from_plan

    dialog = _window(parent, tmp_path, {})
    try:
        dialog.stems.SetSelection(2)
        plan = dialog.build_plan()
        assert plan.tracks == "both"
        assert preferences_from_plan(plan)["tracks"] == "both"
    finally:
        dialog.Destroy()
