"""Video through Quill Converter's Process with Auphonic, by its real handlers.

Convert > Process with Auphonic and Convert > Auphonic Work Waiting run on a
stand-in host (the mixin over a fake shell, as in ``test_converter_auphonic``),
with the real queue inspection, the real lifecycle and the real client; only
``urlopen`` is replaced, by :mod:`tests.unit.core.auphonic_fake`, and ffprobe by
a function. No network, no account, no token, no real video and no real upload.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.apps import converter_auphonic
from quill.core.audio import media_probe
from quill.core.audio.media_probe import MediaInfo, StreamInfo
from quill.core.publish import auphonic_history, auphonic_plan, auphonic_video
from quill.core.publish.auphonic_history import load_history
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices, load_pending
from quill.core.publish.auphonic_video import VIDEO, VIDEO_FORMAT
from quill.ui import converter_auphonic_dialog as dialogs
from tests.unit.apps.test_converter_auphonic import _Host, _NowThread
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401, F811
from tests.wx_session import patch_call_after

MIB = 1024 * 1024


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText stores nothing without one
    return wx_session_app


def _file(folder: Path, name: str, size: int = 8) -> Path:
    path = folder / name
    with path.open("wb") as handle:
        handle.seek(size - 1)
        handle.write(b"\0")
    return path


class _Windows:
    """The two windows, scripted: what was offered, what was shown, what is answered."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.change: Any = lambda choices: choices
        self.confirmed = True
        self.offered: list[dict[str, Any]] = []
        self.shown: list[str] = []
        monkeypatch.setattr(dialogs, "ask_choices", self._ask)
        monkeypatch.setattr(dialogs, "confirm", self._confirm)

    def _ask(self, _host: Any, files: list[Path], **kwargs: Any) -> Any:
        self.offered.append({"files": files, **kwargs})
        choices = self.change(kwargs["initial"])
        return None if choices is None else (choices, "tok", False, "account fake-user")

    def _confirm(self, _host: Any, text: str) -> bool:
        self.shown.append(text)
        return self.confirmed


@pytest.fixture()
def env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> Any:
    """A host with a queued video and a sound file, and the fake Auphonic behind it."""
    film = _file(tmp_path, "film.mp4", 5 * MIB)
    talk = _file(tmp_path, "talk.wav")

    def probe(path: Path, **_k: Any) -> MediaInfo:
        kinds = ("video", "audio") if path.suffix != ".wav" else ("audio",)
        return MediaInfo(
            path=path,
            duration_s=2520.0,
            streams=tuple(StreamInfo(kind=kind, codec="x") for kind in kinds),
        )

    monkeypatch.setattr(media_probe, "probe", probe)
    data = tmp_path / "data" / "converter"
    monkeypatch.setattr(auphonic_plan, "pending_path", lambda _d=None: data / "pending.json")
    monkeypatch.setattr(auphonic_history, "history_path", lambda _d=None: data / "history.json")
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "tok")
    monkeypatch.setattr(converter_auphonic.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    host = _Host(tmp_path, [film, talk])
    return {
        "host": host,
        "fake": auphonic_fake,
        "windows": _Windows(monkeypatch),
        "film": film,
        "talk": talk,
        "pending": data / "pending.json",
        "history": data / "history.json",
    }


def _sent(fake: FakeAuphonic) -> list[str]:
    """Every request that could change or send anything."""
    return [request.path for request in fake.requests if request.method != "GET"]


# -- accepted ------------------------------------------------------------------------


def test_a_queued_video_is_offered_uploaded_whole_and_its_video_saved(env) -> None:
    host, fake, windows = env["host"], env["fake"], env["windows"]
    windows.change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    host._entries = [(env["film"], None)]
    host.process_with_auphonic()
    # The window was offered the video as a video.
    offered = windows.offered[0]
    assert offered["files"] == [env["film"]] and offered["skipped"] == 0
    (video,) = offered["initial"].videos
    assert (video.path, video.size, video.seconds) == (env["film"], 5 * MIB, 2520.0)
    # The file itself went up: its own name, its own bytes, in the single-file field.
    production = fake.productions["Fake1"]
    assert production.filenames == ["film.mp4"] and production.uploads == ["input_file"]
    assert fake.posts("/upload.json")[0].size > 5 * MIB
    assert production.body["output_files"] == [{"format": "video"}]
    assert production.started
    saved = host.dest / "film" / "Fake1.mp4"
    assert saved.read_bytes() == b"fake-video-bytes"
    assert host.said[-1].startswith(f"film.mp4: 1 file saved in {host.dest / 'film'}.")
    assert env["film"].stat().st_size == 5 * MIB  # the original is untouched
    assert host._settings.auphonic_format == VIDEO_FORMAT  # remembered like any format
    (entry,) = load_history(env["history"])
    assert entry.kind == VIDEO and entry.files == [str(saved)]


def test_a_mixed_batch_sends_each_file_as_what_it_is(env) -> None:
    host, fake = env["host"], env["fake"]
    host.process_with_auphonic()
    assert [p.filenames for p in fake.productions.values()] == [["film.mp4"], ["talk.wav"]]
    kinds = {entry.title: entry.kind for entry in load_history(env["history"])}
    assert kinds == {"film": "video", "talk": "audio"}
    assert host.said[-1].startswith("Auphonic: 2 of 2 saved.")


def test_the_saved_video_never_replaces_a_file_already_there(env) -> None:
    host = env["host"]
    env["windows"].change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    host._entries = [(env["film"], None)]
    folder = host.dest / "film"
    folder.mkdir(parents=True)
    (folder / "Fake1.mp4").write_bytes(b"mine")
    host.process_with_auphonic()
    assert (folder / "Fake1.mp4").read_bytes() == b"mine"
    assert (folder / "Fake1 (2).mp4").read_bytes() == b"fake-video-bytes"


# -- refused -------------------------------------------------------------------------


def test_a_video_over_the_limit_is_refused_before_anything_is_asked(env, monkeypatch) -> None:
    host, fake, windows = env["host"], env["fake"], env["windows"]
    monkeypatch.setattr(auphonic_video, "UPLOAD_LIMIT_BYTES", 2 * MIB)
    host._entries = [(env["film"], None)]
    host.process_with_auphonic()
    assert windows.offered == [] and fake.requests == []
    assert host.boxes == [
        "None of the queued files can be sent to Auphonic.\n\n"
        "film.mp4: it is 5 MB, and Quill Converter sends at most 2 MB in one upload "
        "(File, Preferences changes that limit)."
    ]
    # In a batch the rest still goes, and the confirmation names the one left out.
    host._entries = [(env["film"], None), (env["talk"], None)]
    host.process_with_auphonic()
    assert windows.offered[0]["files"] == [env["talk"]] and windows.offered[0]["skipped"] == 1
    assert "film.mp4: it is 5 MB" in windows.shown[0]
    assert [p.filenames for p in fake.productions.values()] == [["talk.wav"]]


def test_a_video_format_auphonic_is_not_sent_is_refused_in_words(env, tmp_path) -> None:
    host = env["host"]
    host._entries = [(_file(tmp_path, "old.wmv"), None)]
    host.process_with_auphonic()
    assert "old.wmv: this does not send .wmv video; convert it to MP4 first." in host.boxes[-1]
    assert env["fake"].requests == []


def test_a_video_cannot_be_a_multitrack_track_or_mixed_into_video_output(env) -> None:
    host, windows = env["host"], env["windows"]
    windows.change = lambda _choices: None  # cancel; the window's own check is what is read
    host.process_with_auphonic()
    check, initial = windows.offered[0]["problem"], windows.offered[0]["initial"]
    reason = check(replace(initial, mode=MULTITRACK, title="Panel"), "tok")
    assert "takes sound files only" in reason and "film.mp4 is a video" in reason
    reason = check(replace(initial, output_format=VIDEO_FORMAT), "tok")
    assert "talk.wav is a sound file" in reason
    assert check(initial, "tok") == ""
    assert _sent(env["fake"]) == []


def test_safe_mode_and_the_beta_switch_still_decline_with_a_video_queued(env) -> None:
    host, fake = env["host"], env["fake"]
    host._safe_mode = True
    host.process_with_auphonic()
    assert host.boxes == ["Processing with Auphonic is unavailable in Safe Mode."]
    host._safe_mode = False
    host._settings.auphonic_beta = False  # off by default
    host.process_with_auphonic()
    assert fake.requests == [] and env["windows"].offered == []


# -- the consent ---------------------------------------------------------------------


def test_the_confirmation_names_the_video_its_size_and_its_credit(env) -> None:
    host, windows = env["host"], env["windows"]
    windows.confirmed = False
    host.process_with_auphonic()
    text = windows.shown[0]
    assert "Video: 1 of these files is a video." in text
    assert "The whole video file is uploaded, the picture as well as the sound" in text
    assert "film.mp4: 5 MB to upload, at least 42 minutes of Auphonic credit." in text
    assert "Auphonic's own terms decide how long it keeps the video." in text
    # Declining sends nothing at all: no production, no upload, no balance read.
    assert env["fake"].requests == []
    assert host.said[-1] == "Nothing was sent to Auphonic."
    assert load_pending(env["pending"]) == [] and not host.dest.exists()


def test_the_consent_window_defaults_to_cancel_and_says_it_once(wx_app, env) -> None:
    host, windows = env["host"], env["windows"]
    windows.confirmed = False
    host.process_with_auphonic()
    said_before = list(host.said)
    dialog = dialogs.AuphonicConfirmDialog(None, windows.shown[0])
    try:
        assert dialog.GetDefaultItem() is dialog.FindWindow(wx.ID_CANCEL)  # Enter declines
        assert "The whole video file is uploaded" in dialog._body.GetValue()
        assert dialog.FindFocus() in (dialog._body, None)  # read by focus, not announced
    finally:
        dialog.Destroy()
    # The text lives in the focused field, which the screen reader reads: the app
    # announces nothing about it, so it is heard once (GATE-13).
    assert host.said == said_before == ["Nothing was sent to Auphonic."]


def test_the_window_lists_a_video_as_one_and_offers_the_video_output(wx_app, env) -> None:
    host, windows = env["host"], env["windows"]
    windows.change = lambda _choices: None
    host.process_with_auphonic()
    offered = windows.offered[0]
    dialog = dialogs.AuphonicDialog(
        None,
        offered["files"],
        skipped=0,
        initial=replace(offered["initial"], output_format=VIDEO_FORMAT),
        token="tok",
        check=lambda _t, _deliver: None,
        announce=lambda _text: None,
    )
    try:
        assert dialog._list.GetStrings() == ["film.mp4 (video)", "talk.wav"]
        assert dialog._format.GetStrings()[-1] == "Video, with the processed sound"
        assert dialog.choices().output_format == VIDEO_FORMAT
        assert dialog.choices().videos == offered["initial"].videos
        assert "uploaded whole, picture and sound" in dialog._list.GetHelpText()
        assert "video back with its processed sound" in dialog._format.GetHelpText()
    finally:
        dialog.Destroy()
    # A sound-only queue is offered no video row, and a remembered one falls back.
    plain = dialogs.AuphonicDialog(
        None,
        [env["talk"]],
        skipped=0,
        initial=AuphonicChoices(output_format=VIDEO_FORMAT),
        token="tok",
        check=lambda _t, _deliver: None,
        announce=lambda _text: None,
    )
    try:
        assert "Video, with the processed sound" not in plain._format.GetStrings()
        assert plain.choices().output_format == ""
    finally:
        plain.Destroy()


# -- stop, resume --------------------------------------------------------------------


def test_stop_during_the_upload_cancels_it_and_nothing_was_started(env) -> None:
    host, fake = env["host"], env["fake"]
    host._entries = [(env["film"], None)]
    note = host._note_progress

    def stop_part_way(text: str, current: int, total: int) -> None:
        note(text, current, total)
        if text.startswith("Uploading film.mp4: 3"):
            host._cancel.cancel()  # what Stop (Ctrl+Enter) does

    host._note_progress = stop_part_way
    host.process_with_auphonic()
    assert "Stopped while uploading film.mp4" in host.said[-1]
    assert "used no credits" in host.said[-1]
    assert not fake.productions["Fake1"].started and fake.posts("/start.json") == []
    assert load_pending(env["pending"]) == []
    assert not [p for p in host.dest.rglob("*") if p.is_file()]  # nothing saved
    assert not host._busy


def test_a_video_production_left_at_auphonic_is_resumed_from_work_waiting(env, monkeypatch) -> None:
    host, fake, windows = env["host"], env["fake"], env["windows"]
    windows.change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    host._entries = [(env["film"], None)]
    fake.processing_polls = 1
    note = host._note_progress

    def stop_while_processing(text: str, current: int, total: int) -> None:
        note(text, current, total)
        if text.startswith("Auphonic is processing") and host._cancel is not None:
            host._cancel.cancel()

    host._note_progress = stop_while_processing
    host.process_with_auphonic()
    assert "Stopped waiting for film.mp4" in host.said[-1]
    (record,) = load_pending(env["pending"])
    assert record.kind == VIDEO
    # Later: Convert > Auphonic Work Waiting lists it as a video, and Resume All fetches it.
    host._note_progress = note
    listed: list[str] = []

    def ask_resume(_host: Any, records: Any, dismiss: Any) -> Any:
        listed.extend(item.describe() for item in records)
        return records

    monkeypatch.setattr(dialogs, "ask_resume", ask_resume)
    host.show_auphonic_work()
    assert "video production of 1 file" in listed[0]
    assert (host.dest / "film" / "Fake1.mp4").read_bytes() == b"fake-video-bytes"
    assert load_pending(env["pending"]) == []
    assert len(fake.posts("/upload.json")) == 1  # fetched, never uploaded again
    (entry,) = load_history(env["history"])
    assert entry.kind == VIDEO and entry.state == "saved"
