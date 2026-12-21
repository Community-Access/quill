"""Mix Locally (#2200 PR 6) through its real windows and handlers.

No network, no account. The task manager is replaced by a synchronous ``submit``
and the mixer by a recorder, except for one test that runs real ffmpeg when the
machine has it (skipped, with the reason, when it does not).
"""

from __future__ import annotations

import math
import shutil
import struct
import wave
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.core.audio import multitrack_mix as mix
from quill.core.audio.multitrack_mix_run import MixResult
from quill.core.publish.auphonic_track_edit import TrackEditor
from quill.core.publish.auphonic_tracks import MasterSettings, MultitrackPlan, TrackPlan
from quill.ui import converter_auphonic_tracks_dialog as tracks_ui
from quill.ui import converter_local_mix_dialog as ui


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    return wx_session_app


def _wav(folder: Path, name: str, hz: float = 220.0, seconds: float = 1.0) -> Path:
    path = folder / name
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(
            b"".join(
                struct.pack("<h", int(9000 * math.sin(2 * math.pi * hz * i / 16000)))
                for i in range(int(16000 * seconds))
            )
        )
    return path


class _Host:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.refused: list[str] = []
        self.shown: list[tuple[str, Any]] = []

    def show_modal(self, dialog: wx.Dialog, title: str) -> int:
        self.shown.append((title, dialog._about.GetValue() if hasattr(dialog, "_about") else ""))
        return wx.ID_CANCEL


def _editor(tmp_path: Path, count: int = 2) -> TrackEditor:
    return TrackEditor.from_files([_wav(tmp_path, f"track{n}.wav") for n in range(1, count + 1)])


class _Submit:
    """A synchronous stand-in for the task manager's ``submit``."""

    def __init__(self, progress: list[tuple[str, float]] | None = None) -> None:
        self.names: list[str] = []
        self.progress = progress or []

    def __call__(self, name, func, *, on_success, on_failure, on_progress, **_kw):  # noqa: ANN001
        self.names.append(name)
        try:
            for item in self.progress:
                on_progress("id", item)
            on_success("id", func(progress_callback=lambda p: None))
        except Exception as error:  # noqa: BLE001 - the manager's own failure path
            on_failure("id", error)


def _dialog(wx_app, tmp_path: Path, submit: Any = None, **kw: Any):
    host = _Host()
    editor = _editor(tmp_path)
    job = mix.MixJob(editor.plan(), tuple(editor.paths))
    dialog = ui.LocalMixDialog(
        None, job, "ffmpeg.exe", announce=host.said.append, submit=submit or _Submit(), **kw
    )
    return dialog, host


def test_the_tracks_window_has_a_mix_locally_button_that_opens_the_window(
    wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "ffmpeg.exe")
    host = _Host()
    dialog = tracks_ui.AuphonicTracksDialog(
        None,
        _editor(tmp_path),
        announce=host.said.append,
        refuse=host.refused.append,
        show_modal=host.show_modal,
    )
    try:
        assert dialog._local.GetLabel() == "Mix &Locally..."
        assert dialog._local.IsEnabled()
        dialog.mix_locally()
    finally:
        dialog.Destroy()
    assert host.refused == []
    title, about = host.shown[0]
    assert title == ui.TITLE
    assert about.startswith("This is a local mix made with ffmpeg")
    assert "not Auphonic's result" in about
    assert "Track 1: track1" in about


def test_no_ffmpeg_is_said_in_words_and_nothing_opens(
    wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host()
    ui.run_local_mix(
        None,
        _editor(tmp_path),
        show_modal=host.show_modal,
        refuse=host.refused.append,
        announce=host.said.append,
        find_ffmpeg=lambda: None,
    )
    assert host.shown == []
    assert "cannot find FFmpeg" in host.refused[0]


def test_a_plan_that_cannot_be_mixed_is_refused_with_the_reason(wx_app, tmp_path: Path) -> None:
    host = _Host()
    ui.run_local_mix(
        None,
        _editor(tmp_path, count=1),
        show_modal=host.show_modal,
        refuse=host.refused.append,
        announce=host.said.append,
        find_ffmpeg=lambda: "ffmpeg.exe",
    )
    assert host.shown == []
    assert "at least 2 tracks" in host.refused[0]


def test_mix_now_runs_through_the_task_manager_and_reports_the_file(
    wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[mix.MixJob] = []

    def fake_run(job, ffmpeg, **kw):  # noqa: ANN001, ANN003
        seen.append(job)
        kw["on_progress"]("Mixing", 0.5)
        return MixResult(
            True, "The mix is saved as talk - Local mix.flac in X.", notes=("A note.",)
        )

    monkeypatch.setattr(ui, "run_mix", fake_run)
    submit = _Submit(progress=[("Mixing", 0.4)])
    dialog, host = _dialog(wx_app, tmp_path, submit)
    try:
        dialog._format.SetSelection(1)
        dialog._tracks.SetValue(True)
        dialog.start()
        assert submit.names == ["converter-local-mix"]
        assert seen[0].options == mix.MixOptions(format="flac", export_tracks=True)
        assert host.said[0] == "Mixing on this computer."
        assert host.said[-1] == "The mix is saved as talk - Local mix.flac in X."
        status = dialog._status.GetValue()
        assert "saved as talk - Local mix.flac" in status and "A note." in status
        assert dialog._go.IsEnabled() and not dialog._halt.IsEnabled()
        assert dialog.result is not None and dialog.result.ok
    finally:
        dialog.Destroy()


def test_progress_is_written_every_time_and_spoken_every_fifteen_seconds(
    wx_app, tmp_path: Path
) -> None:
    now = [100.0]
    dialog, host = _dialog(wx_app, tmp_path, clock=lambda: now[0])
    try:
        dialog._running = True
        dialog.progress("Mixing", 0.1)
        now[0] += 5
        dialog.progress("Mixing", 0.2)
        assert dialog._status.GetValue() == "Mixing (20 percent)."
        now[0] += 11
        dialog.progress("Mixing", 0.9)
        assert host.said == ["Mixing", "Mixing"]
    finally:
        dialog.Destroy()


def test_a_failed_mix_is_said_and_the_window_is_usable_again(wx_app, tmp_path: Path) -> None:
    class Failing(_Submit):
        def __call__(self, name, func, *, on_success, on_failure, on_progress, **kw):  # noqa: ANN001
            on_failure("id", OSError("disk full"))

    dialog, host = _dialog(wx_app, tmp_path, Failing())
    try:
        dialog.start()
        assert "disk full" in dialog._status.GetValue()
        assert dialog._go.IsEnabled()
        assert host.said[-1].startswith("The mix could not be made")
    finally:
        dialog.Destroy()


def test_stop_sets_the_flag_the_mixer_polls_and_close_waits_while_running(
    wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    polled: list[bool] = []

    class Hold(_Submit):
        def __call__(self, name, func, **kw):  # noqa: ANN001, ANN003
            self.func = func

    def fake_run(job, ffmpeg, *, is_cancelled, **kw):  # noqa: ANN001, ANN003
        polled.append(is_cancelled())
        return MixResult(False, "Stopped. Nothing was saved.", cancelled=True)

    monkeypatch.setattr(ui, "run_mix", fake_run)
    hold = Hold()
    dialog, host = _dialog(wx_app, tmp_path, hold)
    try:
        dialog.start()
        assert dialog._halt.IsEnabled() and not dialog._go.IsEnabled()
        vetoed: list[bool] = []

        class Event:
            def Veto(self) -> None:  # noqa: N802 - wx naming
                vetoed.append(True)

            def Skip(self) -> None:  # noqa: N802 - wx naming
                vetoed.append(False)

        dialog._on_close(Event())
        assert vetoed == [True]  # closing while it runs stops it first, then waits
        assert host.said[-1] == "Stopping the mix."
        hold.func(progress_callback=lambda p: None)
        assert polled == [True]
    finally:
        dialog.Destroy()


def test_start_with_a_problem_says_why_and_runs_nothing(wx_app, tmp_path: Path) -> None:
    dialog, host = _dialog(wx_app, tmp_path)
    try:
        next(iter(dialog._job.paths)).unlink()
        dialog.start()
        assert "cannot be found" in dialog._status.GetValue()
        assert not dialog._running
    finally:
        dialog.Destroy()


def test_every_control_has_help_and_the_access_keys_are_unique(wx_app, tmp_path: Path) -> None:
    dialog, _host = _dialog(wx_app, tmp_path)
    try:
        keys: list[str] = []
        stack = [dialog]
        while stack:
            window = stack.pop()
            stack.extend(window.GetChildren())
            if isinstance(window, (wx.Button, wx.CheckBox, wx.StaticText)):
                label = window.GetLabel()
                if "&" in label:
                    keys.append(label.split("&", 1)[1][0].lower())
            if isinstance(window, (wx.Button, wx.CheckBox, wx.Choice, wx.TextCtrl)):
                assert window.GetHelpText(), window.GetLabel() or window.GetName()
        assert len(keys) == len(set(keys)), keys
        assert sorted(keys) == ["a", "g", "m", "s", "t", "w"]
        assert dialog.FindWindow(wx.ID_CANCEL).GetLabel() == "Close"
    finally:
        dialog.Destroy()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed here")
def test_real_ffmpeg_through_the_window(wx_app, tmp_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    editor = _editor(tmp_path)
    editor.master = MasterSettings(normalize=True, loudness_target=-16)
    job = mix.MixJob(editor.plan(), tuple(editor.paths))

    class Inline:
        def __call__(self, name, func, *, on_success, on_failure, on_progress, **kw):  # noqa: ANN001
            on_success("id", func(progress_callback=lambda p: on_progress("id", p)))

    host = _Host()
    dialog = ui.LocalMixDialog(None, job, ffmpeg, announce=host.said.append, submit=Inline())
    try:
        dialog.start()
        assert dialog.result is not None and dialog.result.ok, dialog.result
        assert dialog.result.files[0].is_file()
    finally:
        dialog.Destroy()


def test_plan_object_is_the_one_the_editor_edits(tmp_path: Path) -> None:
    editor = _editor(tmp_path)
    assert isinstance(editor.plan(), MultitrackPlan)
    assert all(isinstance(t, TrackPlan) for t in editor.plan().tracks)
