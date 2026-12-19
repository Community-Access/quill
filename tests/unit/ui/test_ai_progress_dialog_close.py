"""AIProgressDialog: closing the completed dialog must still run on_ok.

Regression coverage for the Kokoro-download-drops-you-in-the-editor report:
switch_to_ok() only wired its on_ok follow-up (which reopens the Download
Optional Components hub) to the relabeled OK button's click event. Dismissing
the same dialog via the window's close box, Alt+F4, or Escape -- all of which
a screen-reader user reaches for reflexively once they hear the completion
announcement -- fired no button click, so on_ok was silently skipped and the
hub never reopened, leaving focus on the main frame (the editor).
"""

from __future__ import annotations

import pytest
import wx

from quill.ui.ai_transcribe_dialog import AIProgressDialog
from tests.wx_session import shared_wx_app


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def test_close_box_after_switch_to_ok_runs_on_ok(wx_app) -> None:
    frame = wx.Frame(None)
    progress = AIProgressDialog(frame, "Downloading Thing", "Preparing download...")

    on_ok_calls = []
    progress.switch_to_ok("Thing is ready.", on_ok=lambda: on_ok_calls.append(True))
    wx_app.ProcessPendingEvents()  # flush the CallAfter that relabels the button

    # Simulate dismissing via the window's own close affordance (X box / Alt+F4 /
    # Escape on some platforms) rather than clicking the relabeled OK button.
    progress.dialog.Close()

    assert on_ok_calls == [True]
    frame.Destroy()


def test_clicking_ok_still_runs_on_ok_exactly_once(wx_app) -> None:
    frame = wx.Frame(None)
    progress = AIProgressDialog(
        frame, "Downloading Thing", "Preparing download...", on_cancel=lambda: None
    )

    on_ok_calls = []
    progress.switch_to_ok("Thing is ready.", on_ok=lambda: on_ok_calls.append(True))
    wx_app.ProcessPendingEvents()  # flush the CallAfter that relabels the button

    btn = progress._cancel_btn
    assert btn is not None
    btn.Command(wx.CommandEvent(wx.wxEVT_COMMAND_BUTTON_CLICKED, btn.GetId()))

    assert on_ok_calls == [True]
    frame.Destroy()


def test_close_box_before_completion_does_not_call_on_ok(wx_app) -> None:
    frame = wx.Frame(None)
    cancelled = []
    progress = AIProgressDialog(
        frame,
        "Downloading Thing",
        "Preparing download...",
        on_cancel=lambda: cancelled.append(True),
    )

    progress.dialog.Close()

    # No switch_to_ok yet -- there is no on_ok to run; closing must not raise.
    frame.Destroy()


# --- #4694 row 59: closing cancels the work, and late updates are dropped ----------


def test_close_box_while_working_cancels_the_work_once(wx_app) -> None:
    frame = wx.Frame(None)
    cancelled = []
    progress = AIProgressDialog(
        frame, "Downloading Thing", "Preparing...", on_cancel=lambda: cancelled.append(True)
    )
    btn = progress._cancel_btn
    btn.Command(wx.CommandEvent(wx.wxEVT_COMMAND_BUTTON_CLICKED, btn.GetId()))
    progress.dialog.Close()
    assert cancelled == [True]  # Cancel then the close box: asked to stop once
    frame.Destroy()


def test_close_box_after_completion_does_not_cancel(wx_app) -> None:
    frame = wx.Frame(None)
    cancelled = []
    progress = AIProgressDialog(
        frame, "Downloading Thing", "Preparing...", on_cancel=lambda: cancelled.append(True)
    )
    progress.switch_to_ok("Thing is ready.")
    wx_app.ProcessPendingEvents()
    progress.dialog.Close()
    assert cancelled == []
    frame.Destroy()


def test_updates_posted_after_close_do_not_touch_the_dead_dialog(wx_app, monkeypatch) -> None:
    from tests.wx_session import patch_call_after

    frame = wx.Frame(None)
    progress = AIProgressDialog(frame, "Downloading Thing", "Preparing...", on_cancel=lambda: None)
    queued = []
    patch_call_after(monkeypatch, lambda fn, *a, **k: queued.append((fn, a, k)))
    # A worker posts these while the person closes the window.
    progress.update_message("Still going")
    progress.set_progress(50, "Halfway")
    progress.switch_to_ok("Done")
    progress.close()
    progress.dialog.Destroy()
    monkeypatch.undo()
    wx_app.ProcessPendingEvents()
    wx.Yield()
    assert not progress.dialog  # really gone: touching it now would raise
    for fn, args, kwargs in queued:
        fn(*args, **kwargs)  # each one checks the dialog first; none raises
    frame.Destroy()
