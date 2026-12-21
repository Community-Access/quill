"""#2200 PR 5 through the audition's real windows: consent, run, play, clean up.

No network, no ffmpeg, no sound device: the worker is injected (or the real one
runs on the shared fake with a stand-in ffmpeg), playback is a recorder, and
windows are never shown modally. ``show_modal`` scripts the consent window.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_run import FAILED, NOT_SENT, SAVED, Outcome
from quill.ui import converter_auphonic_audition_dialog as ui
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401, F811


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    return wx_session_app


class _Host:
    def __init__(self, consent: int = wx.ID_CANCEL) -> None:
        self.said: list[str] = []
        self.refused: list[str] = []
        self.titles: list[str] = []
        self.consent = consent
        self.shown: list[wx.Dialog] = []

    def show_modal(self, dialog: wx.Dialog, title: str) -> int:
        self.titles.append(title)
        self.shown.append(dialog)
        if title == ui.CONSENT_TITLE:
            self.consent_text = dialog._body.GetValue()  # type: ignore[attr-defined]
            return self.consent
        return wx.ID_CANCEL


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


class _Start:
    """A stand-in for the worker: remembers the call, delivers when told."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def __call__(self, token, choices, files, out_dir, ffmpeg, **hooks: Any) -> None:
        self.calls.append({
            "token": token,
            "choices": choices,
            "files": files,
            "out": out_dir,
            "ffmpeg": ffmpeg,
            **hooks,
        })


def _run(wx_app, tmp_path: Path, host: _Host, start: _Start, **kwargs: Any) -> None:
    files = _files(tmp_path, "talk.wav")
    args: dict[str, Any] = {
        "choices": AuphonicChoices(),
        "files": files,
        "token": "tok",
        "account": "fake-user",
        "show_modal": host.show_modal,
        "refuse": host.refused.append,
        "announce": host.said.append,
        "find_ffmpeg": lambda: "ffmpeg.exe",
        "start": start,
    }
    args.update(kwargs)
    ui.audition(None, **args)


# -- before anything is asked ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"token": ""}, "Type or paste your Auphonic API token first."),
        ({"files": []}, "There is no file to audition."),
        ({"find_ffmpeg": lambda: None}, "cannot find FFmpeg"),
        (
            {"choices": AuphonicChoices(mode=MULTITRACK, title="Panel")},
            "needs at least 2 sound files",
        ),
    ],
)
def test_nothing_is_asked_or_sent_when_the_audition_cannot_run(
    wx_app, tmp_path, kwargs, reason
) -> None:
    host, start = _Host(wx.ID_OK), _Start()
    _run(wx_app, tmp_path, host, start, **kwargs)
    assert reason in host.refused[0]
    assert host.titles == [] and start.calls == []


def test_declining_the_audition_consent_sends_nothing(wx_app, tmp_path) -> None:
    host, start = _Host(wx.ID_CANCEL), _Start()
    _run(wx_app, tmp_path, host, start)
    assert host.titles == [ui.CONSENT_TITLE]
    assert start.calls == []
    assert host.said == ["Nothing was sent to Auphonic."]


def test_the_consent_is_its_own_separate_billable_screen_defaulting_to_no(wx_app, tmp_path) -> None:
    host, start = _Host(wx.ID_CANCEL), _Start()
    _run(wx_app, tmp_path, host, start)
    assert "separate Auphonic production that is billed on its own" in host.consent_text
    assert "(fake-user)" in host.consent_text
    consent = host.shown[0]
    assert consent.FindWindow(wx.ID_OK).GetLabel() == "Upload Samples and Audition"
    assert consent.FindWindow(wx.ID_CANCEL).GetLabel() == "Cancel"


def test_the_consent_is_asked_every_time_not_once(wx_app, tmp_path) -> None:
    host, start = _Host(wx.ID_CANCEL), _Start()
    _run(wx_app, tmp_path, host, start)
    _run(wx_app, tmp_path, host, start)
    assert host.titles == [ui.CONSENT_TITLE, ui.CONSENT_TITLE]


# -- running ------------------------------------------------------------------------------------


def test_agreeing_starts_the_worker_with_the_samples_choices_and_a_cancel_hook(
    wx_app, tmp_path
) -> None:
    host, start = _Host(wx.ID_OK), _Start()
    _run(wx_app, tmp_path, host, start)
    assert host.titles == [ui.CONSENT_TITLE, ui.AUDITION_TITLE]
    (call,) = start.calls
    assert call["token"] == "tok" and call["ffmpeg"] == "ffmpeg.exe"
    assert [p.name for p in call["files"]] == ["talk.wav"]
    assert callable(call["is_cancelled"]) and call["is_cancelled"]() is False
    assert not Path(call["out"]).exists()  # the temporary folder is gone with the window


def _dialog(wx_app, tmp_path: Path, *, clock: Callable[[], float] = lambda: 0.0, **kwargs: Any):
    said: list[str] = []
    played: list[Path] = []
    stopped: list[int] = []
    start = _Start()
    args: dict[str, Any] = {
        "choices": AuphonicChoices(),
        "files": _files(tmp_path, "talk.wav"),
        "token": "tok",
        "ffmpeg": "ff",
        "announce": said.append,
        "start": start,
        "play": played.append,
        "stop_playing": lambda: stopped.append(1),
        "clock": clock,
    }
    args.update(kwargs)
    dialog = ui.AuphonicAuditionDialog(None, **args)
    dialog.said, dialog.played, dialog.stopped, dialog.start = said, played, stopped, start  # type: ignore[attr-defined]
    return dialog


def test_a_finished_audition_enables_play_and_plays_the_downloaded_wav(wx_app, tmp_path) -> None:
    dialog = _dialog(wx_app, tmp_path)
    try:
        dialog.begin()
        dialog.begin()  # a second begin never starts a second production
        assert len(dialog.start.calls) == 1
        assert not dialog._play_btn.IsEnabled()
        wav = dialog._out_dir / "talk.wav"
        wav.write_bytes(b"RIFF")
        dialog.finished(Outcome("talk (audition)", SAVED, "Saved.", files=[wav]))
        assert dialog._play_btn.IsEnabled()
        assert dialog.said[-1] == "The audition is ready. Press Play to hear it."
        dialog.play()
        assert dialog.played == [wav]
        dialog.stop()
        assert dialog.stopped == [1] and dialog.said[-1] == "Stopped."
    finally:
        out = dialog._out_dir
        dialog.Destroy()
    assert not out.exists()  # the temporary WAV is deleted with the window


def test_a_failed_audition_has_nothing_to_play_and_says_why(wx_app, tmp_path) -> None:
    dialog = _dialog(wx_app, tmp_path)
    try:
        dialog.begin()
        dialog.finished(Outcome("x", NOT_SENT, "Could not prepare a sample of a.wav."))
        assert not dialog._play_btn.IsEnabled()
        assert dialog._status.GetValue() == "Could not prepare a sample of a.wav."
        assert dialog.said[-1].startswith("The audition did not finish.")
        dialog.play()
        assert dialog.played == []
    finally:
        dialog.Destroy()


def test_a_failed_outcome_with_a_file_is_still_not_playable(wx_app, tmp_path) -> None:
    dialog = _dialog(wx_app, tmp_path)
    try:
        dialog.begin()
        dialog.finished(Outcome("x", FAILED, "Failed.", files=[tmp_path / "talk.wav"]))
        assert not dialog._play_btn.IsEnabled()
    finally:
        dialog.Destroy()


def test_progress_is_written_every_time_and_spoken_at_most_every_fifteen_seconds(
    wx_app, tmp_path
) -> None:
    now = [100.0]
    dialog = _dialog(wx_app, tmp_path, clock=lambda: now[0])
    try:
        dialog.begin()
        dialog.said.clear()
        dialog.progress("Uploading talk.wav: 10 percent", 0.04)
        now[0] += 5
        dialog.progress("Uploading talk.wav: 40 percent", 0.16)
        now[0] += 5
        dialog.progress("Auphonic is processing: Audio Processing", 0.4)
        assert dialog.said == ["Uploading talk.wav: 10 percent"]  # the first only
        assert "Audio Processing" in dialog._status.GetValue()  # written every time
        now[0] += 15
        dialog.progress("Downloading talk.wav: 50 percent", 0.9)
        assert dialog.said[-1] == "Downloading talk.wav: 50 percent"
    finally:
        dialog.Destroy()


def test_stop_while_running_cancels_the_run_and_keeps_the_window_open(wx_app, tmp_path) -> None:
    dialog = _dialog(wx_app, tmp_path)
    try:
        dialog.begin()
        hook = dialog.start.calls[0]["is_cancelled"]
        assert hook() is False
        dialog.stop()
        assert hook() is True
        assert "keeps going there" in dialog.said[-1]

        class _Event:
            vetoed = skipped = False

            def Veto(self) -> None:
                self.vetoed = True

            def Skip(self) -> None:
                self.skipped = True

        event = _Event()
        dialog._on_close(event)
        assert event.vetoed and not event.skipped  # no closing while a worker writes files
        event = _Event()
        dialog._on_return(event)
        assert not event.skipped
        dialog.finished(Outcome("x", "stopped", "Stopped."))
        event = _Event()
        dialog._on_close(event)
        assert event.skipped
    finally:
        dialog.Destroy()


def test_the_window_has_play_stop_and_return_with_help_and_distinct_access_keys(
    wx_app, tmp_path
) -> None:
    dialog = _dialog(wx_app, tmp_path)
    try:
        assert dialog._play_btn.GetLabel() == "&Play" and dialog._stop_btn.GetLabel() == "S&top"
        back = dialog.FindWindow(wx.ID_CANCEL)
        assert back.GetLabel() == "Return to Settings" and "&" not in back.GetLabel()
        for control in (dialog._status, dialog._play_btn, dialog._stop_btn, back):
            assert control.GetHelpText()
    finally:
        dialog.Destroy()


def test_a_play_failure_is_said_not_raised(wx_app, tmp_path) -> None:
    def boom(_path: Path) -> None:
        raise RuntimeError("no sound device")

    dialog = _dialog(wx_app, tmp_path, play=boom)
    try:
        dialog.begin()
        wav = dialog._out_dir / "a.wav"
        wav.write_bytes(b"RIFF")
        dialog.finished(Outcome("x", SAVED, "Saved.", files=[wav]))
        dialog.play()
        assert dialog.said[-1] == "Could not play the audition: no sound device"
    finally:
        dialog.Destroy()


# -- the real worker, on the shared fake ---------------------------------------------------------


@dataclass
class _Done:
    returncode: int = 0
    stderr: str = ""


def test_the_real_worker_audition_runs_end_to_end_on_the_fake_account(
    wx_app,
    tmp_path,
    monkeypatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    from quill.core.publish import auphonic_history, auphonic_run
    from quill.stability import safe_subprocess
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))

    class _Now:
        def __init__(self, target: Callable[[], None], **_k: Any) -> None:
            self._target = target

        def start(self) -> None:
            self._target()

    monkeypatch.setattr("quill.ui.converter_auphonic_actions.threading.Thread", _Now)
    history = tmp_path / "history.json"
    monkeypatch.setattr(auphonic_history, "history_path", lambda _d=None: history)
    monkeypatch.setattr(auphonic_run, "_default_balance", lambda _t: None)
    argvs: list[list[str]] = []

    def fake_ffmpeg(argv, **_k):
        argvs.append(list(argv))
        Path(argv[-1]).write_bytes(b"RIFF-sample")
        return _Done()

    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", fake_ffmpeg)
    played: list[Path] = []
    host = _Host(wx.ID_OK)
    files = _files(tmp_path, "talk.mp3")
    real_init = ui.AuphonicAuditionDialog.__init__

    def init(self, *a, **k):  # the window itself is the real one; only playback is a recorder
        real_init(self, *a, play=played.append, **k)
        outcomes.append(self)

    outcomes: list[Any] = []
    monkeypatch.setattr(ui.AuphonicAuditionDialog, "__init__", init)
    seen: dict[str, Any] = {}
    real_finished = ui.AuphonicAuditionDialog.finished

    def finished(self, outcome):
        seen["outcome"] = outcome
        seen["files_exist"] = [p.exists() for p in outcome.files]
        real_finished(self, outcome)

    monkeypatch.setattr(ui.AuphonicAuditionDialog, "finished", finished)
    ui.audition(
        None,
        choices=AuphonicChoices(),
        files=files,
        token="tok",
        account="fake-user",
        show_modal=host.show_modal,
        refuse=host.refused.append,
        announce=host.said.append,
        find_ffmpeg=lambda: "ffmpeg.exe",
    )
    assert host.refused == []
    assert seen["outcome"].state == SAVED and seen["files_exist"] == [True]
    assert argvs and argvs[0][0] == "ffmpeg.exe" and "-t" in argvs[0]
    (production,) = auphonic_fake.productions.values()
    assert production.body["output_files"] == [{"format": "wav"}]
    assert production.body["metadata"] == {"title": "talk (audition)"}
    assert "talk (audition)" in history.read_text(encoding="utf-8")
    assert not Path(seen["outcome"].files[0]).exists()  # the temporary WAV went with the window
