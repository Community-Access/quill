"""The native Scan smokes fail in seconds, not 90 minutes, on a dialog nobody answered.

PR #5131 (December 2026) gave Image > Crop a chooser asking how to crop. The
package job's pair smoke still answered only the percentages box behind it, so
on the runner the chooser sat open waiting for a key until the job's 90-minute
timeout cancelled it -- twice, with no hint of which dialog. Stack of the hang:

    quill/ui/dialog_contract.py show_modal_dialog  (dialog.ShowModal())
    quill/apps/scan_image_cleanup.py choose_crop
    quill/apps/scan.py run_or_explain
    standalone/quillscan/tests/pair_smoke.py invoke("crop_page")

``refuse_unanswered_modals`` turns that into an immediate failure naming the
dialog; these tests hold it to that, and run the pair smoke itself under a
short timeout so a smoke that has fallen behind the menus fails PR CI too.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import wx

from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from standalone.quillscan.tests.modal_answer import refuse_unanswered_modals

REPO = Path(__file__).resolve().parents[3]


def test_an_unanswered_chooser_is_refused_at_once_and_named(wx_session_app):
    frame = wx.Frame(None)
    try:
        with pytest.raises(AssertionError, match="SingleChoiceDialog 'Crop'"):
            with refuse_unanswered_modals():
                with wx.SingleChoiceDialog(frame, "How?", "Crop", ["a", "b"]) as dialog:
                    assert show_modal_dialog(dialog, "Crop") == wx.ID_CANCEL
    finally:
        frame.Destroy()


def test_an_unanswered_message_box_is_refused_as_cancel(wx_session_app):
    with pytest.raises(AssertionError, match="MessageBox 'Revert'"):
        with refuse_unanswered_modals():
            assert show_message_box("Revert?", "Revert", wx.YES_NO | wx.CANCEL) == wx.CANCEL


def test_the_refusal_is_named_even_when_a_later_assertion_trips_first(wx_session_app):
    with pytest.raises(AssertionError, match="did not answer") as caught:
        with refuse_unanswered_modals():
            show_message_box("Revert?", "Revert", wx.YES_NO)
            raise AssertionError("unexpectedly None")
    assert "unexpectedly None" in str(caught.value.__cause__)


def test_an_answered_run_passes_and_the_real_dialogs_come_back(wx_session_app):
    original_show = vars(wx.SingleChoiceDialog)["ShowModal"]
    original_box = wx.MessageBox
    with refuse_unanswered_modals() as refused:
        assert vars(wx.SingleChoiceDialog)["ShowModal"] is not original_show
    assert refused == []
    assert vars(wx.SingleChoiceDialog)["ShowModal"] is original_show
    assert wx.MessageBox is original_box


@pytest.mark.machine_global  # a real Scan window, in its own process
@pytest.mark.skipif(sys.platform != "win32", reason="the native smoke is Windows-only")
def test_the_pair_smoke_answers_every_dialog_it_reaches(tmp_path):
    env = dict(os.environ)
    # Its own profile: a checkpoint a failed run leaves must not greet the next
    # QUILL Scan with a recovery prompt.
    for name in ("APPDATA", "LOCALAPPDATA"):
        env[name] = str(tmp_path / name)
        (tmp_path / name).mkdir()
    env.pop("QUILL_TEST_SHARD", None)
    try:
        run = subprocess.run(
            [sys.executable, "-X", "faulthandler", "-m", "standalone.quillscan.tests.pair_smoke"],
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired as hung:
        pytest.fail(f"The pair smoke hung, as it did on the package runner:\n{hung.stderr}")
    assert run.returncode == 0, run.stdout + run.stderr
