"""QuillVille 1.1.0's download window: words, a gauge, Cancel, and speech held back.

Jeff, 2026-12-26: "when downloading an update or an installer, can we show a
window to show progress of the download so that users understand what is
happening?" The clock and the words are tested on their own; the window is the
real one, opened by a real Install over ``test_quillville_app``'s fake world,
whose download here reports progress as a real one does.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville.download_progress import (
    CANCELLED_SENTENCE,
    DownloadCancelled,
    DownloadClock,
    download_line,
)
from tests.unit.apps import test_quillville_app as _base
from tests.unit.apps.test_quillville_app import World

harness = _base.harness
make_frame = _base.make_frame

wx = pytest.importorskip("wx")

_MB = 1_000_000


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


# -- the words and the clock --------------------------------------------------------- #


def test_the_line_says_how_much_of_how_much_and_about_how_long() -> None:
    assert download_line(48 * _MB, 230 * _MB, 20.0) == (
        "Downloading the installer: 48 MB of 230 MB, about 1 minute left"
    )
    # Too early to guess: no time at all rather than a wild one.
    assert download_line(1 * _MB, 230 * _MB, 1.0) == "Downloading the installer: 1 MB of 230 MB"
    assert download_line(5 * _MB, 0, 3.0, what="the portable copy") == (
        "Downloading the portable copy: 5 MB so far"
    )


def test_repaints_are_held_to_four_a_second() -> None:
    clock = _Clock()
    watch = DownloadClock("QUILL Scan 1.3.0", clock=clock)
    painted = []
    for step in range(100):  # a report every 10 ms for a second
        clock.now += 0.01
        painted.append(watch.tick(step * _MB, 230 * _MB).repaint)
    assert 3 <= sum(painted) <= 5


def test_speech_comes_at_each_quarter_and_never_at_every_percent() -> None:
    clock = _Clock()
    watch = DownloadClock("QUILL Scan 1.3.0", clock=clock)
    said = []
    for percent in range(0, 101):
        clock.now += 0.05  # fast: a whole download in five seconds
        tick = watch.tick(percent * _MB, 100 * _MB)
        if tick.spoken:
            said.append(tick.spoken)
    assert said == [
        "QUILL Scan 1.3.0, 25 percent.",
        "QUILL Scan 1.3.0, 50 percent.",
        "QUILL Scan 1.3.0, 75 percent.",
    ]


def test_a_slow_download_says_where_it_is_every_thirty_seconds() -> None:
    clock = _Clock()
    watch = DownloadClock("Quill Radio 3.1.0", clock=clock)
    said = []
    for percent in range(0, 20):
        clock.now += 4.0  # one percent every four seconds
        tick = watch.tick(percent * _MB, 100 * _MB)
        if tick.spoken:
            said.append(tick.spoken)
    # Thirty seconds apart at the least: 32 and 64 seconds in.
    assert said == [f"Quill Radio 3.1.0, {n} percent." for n in (7, 15)]


def test_cancel_deletes_the_partial_file(tmp_path: Path, monkeypatch) -> None:
    """The real download: a cancel from its progress callback leaves nothing behind."""
    from quill.core import updates

    class _Response:
        headers = {"Content-Length": str(4 * 65536)}

        def __init__(self) -> None:
            self.chunks = [b"x" * 65536] * 4

        def read(self, _size: int) -> bytes:
            return self.chunks.pop() if self.chunks else b""

        def __enter__(self) -> _Response:
            return self

        def __exit__(self, *_a: Any) -> None:
            return None

    monkeypatch.setattr(updates, "_open_validating_redirects", lambda *_a, **_k: _Response())
    target = tmp_path / "QUILL-Scan-Setup-1.3.0.exe"
    seen: list[int] = []

    def progress(done: int, _total: int) -> None:
        seen.append(done)
        if done >= 2 * 65536:
            assert (tmp_path / (target.name + ".partial")).exists()
            raise DownloadCancelled(CANCELLED_SENTENCE)

    with pytest.raises(DownloadCancelled):
        updates.download_release_asset(
            "https://github.com/Community-Access/quill/releases/download/x/a.exe",
            target,
            progress=progress,
        )
    assert seen[-1] == 2 * 65536
    assert list(tmp_path.iterdir()) == []


# -- the window -------------------------------------------------------------------- #


class _DownloadingWorld(World):
    """The fake world, whose download reports its bytes and may be told to stop."""

    def __init__(self, root: Path) -> None:
        super().__init__(root)
        self.during: Callable[[int], None] = lambda _chunk: None
        self.chunks = 4

    def action_env(self) -> Any:
        base = super().action_env()
        world = self

        def download(url: str, dest: Path, progress: Any, sha: str) -> None:
            total = world.chunks * 10 * _MB
            for chunk in range(world.chunks + 1):
                world.during(chunk)
                if progress is not None:
                    progress(chunk * 10 * _MB, total)
            base.download(url, dest, None, sha)

        return replace(base, download=download)


@pytest.fixture
def world(tmp_path: Path) -> _DownloadingWorld:
    return _DownloadingWorld(tmp_path)


def _install_studio(frame: Any) -> None:
    assert frame.select_app("studio")
    frame.cmd_install_app()


def test_install_opens_the_window_named_for_the_app_and_ends_with_the_result(
    make_frame, world, harness
) -> None:
    frame = make_frame(world)
    harness.said.clear()
    _install_studio(frame)
    window = frame._download_window
    assert window is not None and window.IsShown()
    # Finished, the title says so: Alt+Tab back never hears "Downloading".
    assert window.GetTitle() == "Finished downloading QUILL Studio 2.0.0"
    row = window.rows["studio"]
    assert row.status.GetValue() == "QUILL Studio 2.0.0 is installed."
    assert row.gauge.GetValue() == 100
    assert window.button.GetLabel() == "Close"  # everything finished
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."
    # Every control says what it is for (F1).
    for control in (row.status, row.gauge, window.button):
        assert control.GetHelpText()


def test_the_phases_after_the_download_are_said_in_words(make_frame, world, monkeypatch) -> None:
    frame = make_frame(world)
    shown: list[str] = []
    from quill.apps.quillville_progress import DownloadWindow

    real = DownloadWindow.show_phase

    def record(self: Any, key: str, step: str) -> None:
        real(self, key, step)
        shown.append(self.rows[key].status.GetValue())

    monkeypatch.setattr(DownloadWindow, "show_phase", record)
    _install_studio(frame)
    assert shown == ["Checking the download", "Starting the installer"]


def test_cancel_stops_the_download_and_says_so(make_frame, world, harness) -> None:
    frame = make_frame(world)

    def cancel_halfway(chunk: int) -> None:
        if chunk == 2 and frame._download_window is not None:
            frame._download_window.Close()  # Cancel, or Escape

    world.during = cancel_halfway
    harness.said.clear()
    _install_studio(frame)
    assert world.downloads == []  # the file never finished arriving
    assert world.installed == []  # and nothing was run
    assert harness.said[-1] == "QUILL Studio 2.0.0: download cancelled. Nothing was installed."
    assert frame._download_window is None


def test_a_failed_installer_is_said_in_plain_words(make_frame, world, harness) -> None:
    world.installer_code = 1
    frame = make_frame(world)
    _install_studio(frame)
    sentence = "QUILL Studio 2.0.0 could not be installed: its setup could not start."
    assert frame._download_window.rows["studio"].status.GetValue() == sentence
    assert frame._download_window.rows["studio"].gauge.GetValue() == 0
    assert harness.said[-1] == sentence


def test_progress_is_said_only_away_from_the_window(
    make_frame, world, harness, monkeypatch
) -> None:
    frame = make_frame(world)
    _install_studio(frame)
    window = frame._download_window
    harness.said.clear()
    monkeypatch.setattr(type(window), "has_focus_here", lambda _self: True)
    monkeypatch.setattr(type(frame), "_main_window_active", lambda _self: False)
    frame._say_progress("QUILL Studio 2.0.0, 50 percent.")
    assert harness.said == []  # the reader reads the box itself (GATE-13)
    monkeypatch.setattr(type(window), "has_focus_here", lambda _self: False)
    frame._say_progress("QUILL Studio 2.0.0, 50 percent.")
    assert harness.said == []  # in another program: nothing until the result
    monkeypatch.setattr(type(frame), "_main_window_active", lambda _self: True)
    frame._say_progress("QUILL Studio 2.0.0, 50 percent.")
    assert harness.said == ["QUILL Studio 2.0.0, 50 percent."]


def test_each_box_is_named_by_a_label_and_the_caret_stays_put(make_frame, world) -> None:
    """Windows names an edit box from the label before it; a repaint keeps the caret."""
    import wx

    frame = make_frame(world)
    window = frame._window_for_downloads()
    row = window.add("studio", "QUILL Studio 2.0.0")
    label = row.status.GetPrevSibling()
    assert isinstance(label, wx.StaticText) and label.GetLabel() == "QUILL Studio 2.0.0:"
    assert window.button.GetPrevSibling() is row.gauge  # Cancel stays last in Tab order
    from quill.apps import quillville_progress

    row.status.ChangeValue("Downloading the installer: 1 MB of 230 MB")
    row.status.SetInsertionPoint(14)
    row.status.HasFocus = lambda: True  # the reader is arrowing through it
    quillville_progress._set(row.status, "Downloading the installer: 2 MB of 230 MB")
    assert row.status.GetInsertionPoint() == 14


def test_two_downloads_share_the_window_one_row_each(make_frame, world) -> None:
    frame = make_frame(world)
    window = frame._window_for_downloads()
    window.add("studio", "QUILL Studio 2.0.0")
    window.add("radio", "Quill Radio 3.1.0")
    assert window.GetTitle() == "Downloading 2 apps"
    assert window.button.GetLabel() == "Cancel"
    assert window.cancel_downloads() == 2
    assert all(row.cancel.is_set() for row in window.rows.values())


def test_a_quiet_setup_shows_its_stages_and_cancel_becomes_close(make_frame, world) -> None:
    """Once the download is in, the row follows the setup; stopping it is not offered."""
    from quill.core.updater.setup_progress import APP, RUNTIME, SetupState

    frame = make_frame(world)
    window = frame._window_for_downloads()
    window.add("studio", "QUILL Studio 2.0.0")
    assert window.button.GetLabel() == "Cancel"
    line = window.show_setup("studio", SetupState(RUNTIME, 30))
    assert line == "Installing the shared runtime: 30 percent"
    row = window.rows["studio"]
    assert row.status.GetValue() == line and row.gauge.GetValue() == 30
    assert window.GetTitle() == "Installing QUILL Studio 2.0.0"
    assert window.button.GetLabel() == "Close"  # an install is never stopped half-way
    assert window.button.GetHelpText()
    window.show_setup("studio", SetupState(APP, 80))
    assert row.status.GetValue() == "Installing QUILL Studio 2.0.0: 80 percent"
    assert window.cancel_downloads() == 0  # Close, or Escape, leaves the setup running


def test_setup_stages_are_said_at_most_every_thirty_seconds(
    make_frame, world, harness, monkeypatch
) -> None:
    from quill.core.updater.setup_progress import APP, FINISHING, PREPARING, SetupState

    frame = make_frame(world)
    from quill.core.updater.setup_progress import StageSpeech

    window = frame._window_for_downloads()
    window.add("studio", "QUILL Studio 2.0.0")
    monkeypatch.setattr(type(frame), "_main_window_active", lambda _self: True)
    monkeypatch.setattr(type(window), "has_focus_here", lambda _self: False)
    now = [1000.0]
    window.rows["studio"].speech = StageSpeech("QUILL Studio 2.0.0", clock=lambda: now[0])
    harness.said.clear()
    frame._show_setup("studio", SetupState(PREPARING))
    now[0] += 3
    frame._show_setup("studio", SetupState(APP, 10))
    now[0] += 40
    frame._show_setup("studio", SetupState(FINISHING, 100))
    assert harness.said == [
        "QUILL Studio 2.0.0: Preparing to install.",
        "QUILL Studio 2.0.0: Finishing.",
    ]


def test_the_options_preference_turns_on_the_full_setup_window(
    make_frame, world, harness, tmp_path, monkeypatch
) -> None:
    """Off by default (owner, 2026-12-29); on, every setup shows its wizard, in front."""
    from quill.core import install_preferences
    from quill.core.quillville import setup_run

    monkeypatch.setenv("QUILL_FAMILY_DIR", str(tmp_path / "family"))
    frame = make_frame(world)
    frame._services.action_env = replace(
        frame._services.action_env, show_setup_window=setup_run.wants_wizard
    )
    assert frame.show_setup_window_enabled() is False
    harness.said.clear()
    frame.set_show_setup_window(True)
    assert install_preferences.show_setup_window() is True
    assert frame.show_setup_window_enabled() is True
    assert harness.said == [
        "Each installer will show its full setup window, and come to the front."
    ]
    frame.set_show_setup_window(False)
    assert frame.show_setup_window_enabled() is False
