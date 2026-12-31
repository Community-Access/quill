"""The in-app update window, with the update faked (owner, 2026-12-29).

The helper's status file and the setup's progress file are written here as the
real ones write them, and the window is refreshed by hand instead of by its
timer: the line, the bar, Cancel only while it is safe (and why it went), Close
and Escape that never stop the update, and speech only for what the reader
does not already say.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps import quillville_update_window as uwin  # noqa: E402
from quill.core.updater import update_watch as uw  # noqa: E402
from quill.core.updater.setup_progress import StageSpeech  # noqa: E402


class _Fake:
    """An update in progress: the files, a clock, and what was said."""

    def __init__(self, tmp: Path, **kwargs: Any) -> None:
        self.status = tmp / "update-1.status"
        self.progress = tmp / "update-1.progress"
        self.now = 100.0
        self.said: list[str] = []
        watch = uw.UpdateWatch(
            self.status,
            self.progress,
            tmp / "setup.txt",
            "Quill Radio",
            "4.0.2",
            clock=lambda: self.now,
            **kwargs,
        )
        self.window = uwin.UpdateWindow(
            watch,
            announce=self.said.append,
            speech=StageSpeech("Quill Radio 4.0.2", clock=lambda: self.now),
        )

    def helper(self, *words: str) -> uw.UpdateView:
        with self.status.open("a", encoding="utf-8") as handle:
            handle.writelines(f"{word} \r\n" for word in words)
        return self.window.refresh()

    def setup(self, stage: str, percent: int, cancel: bool) -> uw.UpdateView:
        self.progress.write_text(
            f"stage={stage}\npercent={percent}\ncancel={'yes' if cancel else 'no'}\n",
            encoding="utf-8",
        )
        return self.window.refresh()


@pytest.fixture
def fake(wx_session_app: Any, tmp_path: Path) -> Any:
    made = _Fake(tmp_path)
    yield made
    if made.window:
        made.window.Destroy()


def test_the_window_is_named_for_the_app_and_every_control_has_help(fake: _Fake) -> None:
    window = fake.window
    assert window.GetTitle() == "Updating Quill Radio"
    label = window.status.GetPrevSibling()
    assert isinstance(label, wx.StaticText) and label.GetLabel() == "Quill Radio:"
    for control in (window.status, window.gauge, window.cancel, window.close):
        assert control.GetHelpText()
    # No access key on Cancel or Close (GATE-14).
    assert "&" not in window.cancel.GetLabel() + window.close.GetLabel()
    from quill.core.quillville import surface_help

    for title in ("Updating Quill Radio", "Finished updating Quill Radio"):
        assert surface_help.is_known_title(title)  # F1 has a purpose for both


def test_the_stages_cancel_and_why_it_went(fake: _Fake) -> None:
    window = fake.window
    fake.helper("waiting")
    assert window.status.GetValue() == "Waiting for Quill Radio to close"
    assert window.cancel.IsEnabled()
    fake.helper("exited", "installing")
    fake.setup("preparing", -1, True)
    assert window.cancel.IsEnabled()
    fake.now += 40
    fake.setup("installing", 30, False)
    assert window.status.GetValue() == "Installing Quill Radio: 30 percent"
    assert window.gauge.GetValue() == 30
    assert not window.cancel.IsEnabled()
    assert uw.NOT_SAFE_NOW in fake.said
    assert window.close.IsEnabled()


def test_cancel_asks_the_update_to_stop_and_says_what_happens(fake: _Fake) -> None:
    fake.helper("waiting")
    assert fake.window.cancel_update()
    assert uw.cancel_path(fake.progress).exists()
    assert not fake.window.cancel.IsEnabled()
    assert fake.said[-1] == (
        "Cancelling. Nothing will be changed, and Quill Radio will open again."
    )
    fake.helper("exited", "cancelled", "done")
    assert fake.window.finished
    assert fake.window.GetTitle() == "Finished updating Quill Radio"
    # The app opens again and says it; the window does not say it twice.
    assert fake.said[-1].startswith("Cancelling.")


def test_a_late_cancel_is_refused_in_words(fake: _Fake) -> None:
    fake.helper("waiting", "exited", "installing")
    fake.now += uw.START_GRACE + 1  # an old setup that cannot report
    fake.window.refresh()
    assert not fake.window.cancel_update()
    assert fake.said[-1] == (
        "It is too late to cancel: the update is replacing files. It will finish."
    )
    assert not uw.cancel_path(fake.progress).exists()


def test_stages_are_said_at_most_every_thirty_seconds(fake: _Fake) -> None:
    fake.helper("waiting")
    fake.now += 2
    fake.helper("exited")
    fake.now += 31
    fake.helper("installing")
    fake.setup("installing", 50, False)  # too soon after the last
    fake.now += 31
    fake.setup("installing", 55, False)
    fake.now += 31
    fake.setup("installing", 90, False)  # the same stage: not a change
    fake.setup("finishing", 100, False)
    spoken = [line for line in fake.said if line != uw.NOT_SAFE_NOW]
    assert spoken == [
        "Quill Radio 4.0.2: Waiting for Quill Radio to close.",
        "Quill Radio 4.0.2: Preparing to install.",
        "Quill Radio 4.0.2: Installing Quill Radio: 55 percent.",
        "Quill Radio 4.0.2: Finishing.",
    ]


def test_an_ending_nothing_else_will_say_is_said_here(fake: _Fake) -> None:
    fake.helper("waiting", "still_open", "done")
    assert fake.window.finished
    assert fake.said[-1].startswith("Quill Radio was still open five minutes later")


def test_close_and_escape_leave_the_update_running(fake: _Fake) -> None:
    fake.helper("waiting", "exited", "installing")
    window = fake.window
    closed: list[bool] = []
    window.Bind(wx.EVT_CLOSE, lambda event: (closed.append(True), event.Veto()))
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_ESCAPE)
    window._on_key(event)
    assert closed == [True]
    assert not uw.cancel_path(fake.progress).exists()  # Escape is not Cancel


def test_the_good_ending_leaves_the_words_to_the_app(fake: _Fake) -> None:
    fake.helper("waiting", "exited", "installing", "installed 0", "relaunched", "healthy", "done")
    assert fake.window.finished
    assert fake.window.status.GetValue() == "Quill Radio 4.0.2 is installed. Quill Radio is open."
    assert not any("is installed" in line for line in fake.said)


def test_the_app_says_updated_to_when_it_opens_again(tmp_path: Path) -> None:
    from quill.core.updater import apply

    updates = tmp_path / "updates"
    updates.mkdir()
    apply.record_pending(
        updates, app_key="radio", from_version="4.0.1", to_version="4.0.2", setup=None
    )
    report = apply.confirm_started(
        updates,
        app_key="radio",
        app_name="Quill Radio",
        version="4.0.2",
        history_path=tmp_path / "history.json",
        channel="stable",
    )
    assert report.notice == "Updated to 4.0.2."


def test_a_cancelled_update_is_said_by_the_app_it_left_alone(tmp_path: Path) -> None:
    from quill.core.updater import apply

    updates = tmp_path / "updates"
    updates.mkdir()
    apply.record_pending(
        updates, app_key="radio", from_version="4.0.1", to_version="4.0.2", setup=None
    )
    apply.result_path(updates).write_text(
        '{"version": "4.0.1", "cancelled": true, "failed_version": "4.0.2"}', encoding="utf-8"
    )
    report = apply.confirm_started(
        updates,
        app_key="radio",
        app_name="Quill Radio",
        version="4.0.1",
        history_path=tmp_path / "history.json",
        channel="stable",
    )
    assert report.notice == (
        "Update cancelled. Quill Radio is still 4.0.1, and nothing was changed. Choose Check "
        "for Updates when you want it."
    )
