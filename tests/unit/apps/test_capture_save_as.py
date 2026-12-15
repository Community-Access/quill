"""QUILL Capture's File > Save recording, Save recording as and Save a copy.

Each test drives the real window. The dialogs are answered through
``_show_modal_dialog`` (the one door every Capture dialog goes through), and a
save runs at once instead of on the task manager, so what is asserted is what a
person would hear and what would be written. The conversion itself is the
shared converter's and is tested there; here the plan handed to it is checked.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps.capture_save_as import _write as real_write
from tests.wx_session import patch_call_after

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps import capture_save_as
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    window.written = []
    window.started = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))

    def write(plan, _progress=None, _cancel=None):
        window.written.append(plan)
        return capture_save_as.SaveOutcome(plan)

    monkeypatch.setattr(capture_save_as, "_write", write)

    def submit(name, work, ready, **_kw):  # at once, as the task manager would
        ready(work())

    monkeypatch.setattr(window, "_submit", submit)
    monkeypatch.setattr(window, "_start", lambda rehearsal=False: window.started.append(rehearsal))
    yield window
    window._take_unsaved = False  # nothing to ask about on the way out
    window.frame.Close()


def answering(capture, monkeypatch, *, path=None, row=None, tracks=None, question=None):
    """Answer each dialog Capture shows; record the titles it showed."""
    import wx

    from quill.core.capture_save import TRACK_CHOICES

    shown = []

    def show(dialog, title):
        shown.append(title)
        if isinstance(dialog, wx.FileDialog):
            if path is None:
                return wx.ID_CANCEL
            dialog.SetPath(str(path))
            if row is not None:
                dialog.SetFilterIndex(row)
            return wx.ID_OK
        if isinstance(dialog, wx.SingleChoiceDialog):
            if tracks is None:
                return wx.ID_CANCEL
            dialog.SetSelection([key for key, _label in TRACK_CHOICES].index(tracks))
            return wx.ID_OK
        if isinstance(dialog, wx.MessageDialog):
            return {"save": wx.ID_YES, "discard": wx.ID_NO}.get(question, wx.ID_CANCEL)
        raise AssertionError(f"unexpected dialog {title}")

    monkeypatch.setattr(capture, "_show_modal_dialog", show)
    return shown


def a_take(capture, folder: Path, *, seconds=725.0, suffix=".m4a") -> Path:
    """Stop and save finished a take: a file in the recordings folder."""
    folder.mkdir(parents=True, exist_ok=True)
    take = folder / f"Sound - 2026-12-14 101500{suffix}"
    take.write_bytes(b"take")
    capture._path = take
    capture._take_finished(SimpleNamespace(duration=seconds, path=str(take)))
    capture._enable_controls()
    return take


def row_index(capture, take, key):
    from quill.core.capture_save import formats_for

    return [row.key for row in formats_for(take.suffix == ".mp4")].index(key)


# -- the menu -------------------------------------------------------------------------


def test_the_file_menu_starts_with_the_three_saves(capture):
    labels = [item.GetItemLabel() for item in capture.frame.GetMenuBar().GetMenu(0).GetMenuItems()]
    assert labels[:3] == [
        "&Save recording\tCtrl+S",
        "Save recording &as…\tCtrl+Shift+S",
        "Save a &copy…",
    ]
    assert "Record a&gain" in labels  # gave A to Save recording as
    for command in ("capture.save", "capture.save_as", "capture.save_copy"):
        assert capture.commands.get(command) is not None


def test_f12_is_a_second_key_for_save_as(capture, monkeypatch):
    import wx

    tables = []
    monkeypatch.setattr(capture.frame, "SetAcceleratorTable", tables.append)
    item = SimpleNamespace(GetId=lambda: 4242)
    capture._add_save_alias({"save_as": item})
    assert len(tables) == 1 and isinstance(tables[0], wx.AcceleratorTable)


def test_nothing_to_save_before_a_take(capture):
    assert capture._save_recording() is False
    assert capture.said[-1] == "There is no recording to save yet. Record a take first."
    assert not capture.save_as_btn.IsEnabled()


def test_a_rehearsal_is_never_an_unsaved_take(capture, tmp_path):
    rehearsal = tmp_path / "rehearsal-1"
    capture._last_rehearsal = rehearsal
    a_take(capture, rehearsal)
    assert not capture._unsaved_take()
    assert capture._save_recording_as() is False


# -- Save As --------------------------------------------------------------------------


def test_save_the_first_time_is_save_as_and_says_one_sentence(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    assert capture._unsaved_take() and capture.save_as_btn.IsEnabled()
    mine = tmp_path / "mine"
    mine.mkdir()
    shown = answering(
        capture, monkeypatch, path=mine / "interview", row=row_index(capture, take, "mp3-64")
    )
    assert capture._save_recording() is True
    assert shown == ["Save recording as"]
    (plan,) = capture.written
    (job,) = plan.jobs
    assert job.source == take and job.dest == mine / "interview.mp3"
    assert (job.spec.fmt, job.spec.bitrate_kbps) == ("mp3", 64)
    assert job.spec.metadata.title == "interview"
    assert job.spec.metadata.year  # the take's date
    assert capture.said[-1] == "Saved interview.mp3, MP3 64 kbps, 12 minutes."
    assert "Folder: " in capture.details.GetValue()
    assert not capture._unsaved_take()
    remembered = json.loads(capture._capture_recording_file.read_text(encoding="utf-8"))
    assert remembered["save_format"] == "mp3-64"
    assert remembered["save_folder"] == str(mine)
    assert remembered["sound_format"] == "m4a"  # the rest of the file is kept


def test_save_again_does_not_ask_and_does_not_rewrite(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    target = tmp_path / "interview.flac"
    answering(capture, monkeypatch, path=target, row=row_index(capture, take, "flac"))
    capture._save_recording_as()
    target.write_bytes(b"written")
    shown = answering(capture, monkeypatch)
    assert capture._save_recording() is False
    assert shown == []
    assert capture.said[-1] == "Already saved as interview.flac."
    target.unlink()  # gone since: Save writes it again, same place and format
    assert capture._save_recording() is True
    assert capture.written[-1].jobs[0].dest == target and shown == []


def test_save_as_remembers_the_folder_and_format_next_time(capture, monkeypatch, tmp_path):
    import wx

    take = a_take(capture, tmp_path / "recordings")
    answering(
        capture, monkeypatch, path=tmp_path / "a.opus", row=row_index(capture, take, "opus-32")
    )
    capture._save_recording_as()
    seen = {}

    def look(dialog, _title):
        seen["folder"] = dialog.GetDirectory()
        seen["row"] = dialog.GetFilterIndex()
        seen["name"] = dialog.GetFilename()
        return wx.ID_CANCEL

    monkeypatch.setattr(capture, "_show_modal_dialog", look)
    assert capture._save_recording_as() is False
    assert seen == {
        "folder": str(tmp_path),
        "row": row_index(capture, take, "opus-32"),
        "name": take.stem + ".opus",
    }


def test_cancelling_save_as_saves_nothing(capture, monkeypatch, tmp_path):
    a_take(capture, tmp_path / "recordings")
    answering(capture, monkeypatch)
    assert capture._save_recording_as() is False
    assert capture.written == [] and capture._unsaved_take()


def test_the_typed_extension_follows_the_chosen_type(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    answering(
        capture, monkeypatch, path=tmp_path / "talk.mp3", row=row_index(capture, take, "wav24")
    )
    capture._save_recording_as()
    job = capture.written[-1].jobs[0]
    assert job.dest.name == "talk.wav" and job.spec.bit_depth == 24
    assert capture.said[-1] == "Saved talk.wav, WAV 24-bit, 12 minutes."


def test_the_recording_itself_is_refused(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    answering(capture, monkeypatch, path=take, row=row_index(capture, take, "mp3-128"))
    capture._take_seconds = 0
    take_mp3 = take.with_suffix(".mp3")
    take_mp3.write_bytes(b"")
    capture._path = take_mp3
    answering(capture, monkeypatch, path=take_mp3, row=row_index(capture, take_mp3, "mp3-128"))
    assert capture._save_recording_as() is False
    assert capture.said[-1] == "That is the recording itself. Choose another name or folder."


def test_a_picture_take_keeps_its_picture_or_gives_its_sound(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings", suffix=".mp4")
    answering(capture, monkeypatch, path=tmp_path / "demo", row=row_index(capture, take, "mp4"))
    capture._save_recording_as()
    job = capture.written[-1].jobs[0]
    assert job.dest.name == "demo.mp4" and job.spec.copy_video
    answering(capture, monkeypatch, path=tmp_path / "demo", row=row_index(capture, take, "m4a-64"))
    capture._save_a_copy()
    job = capture.written[-1].jobs[0]
    assert job.dest.name == "demo.m4a" and job.spec.extract_from_video


def test_a_copy_leaves_the_take_unsaved(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    shown = answering(
        capture, monkeypatch, path=tmp_path / "copy.mp3", row=row_index(capture, take, "mp3-32")
    )
    assert capture._save_a_copy() is True
    assert shown == ["Save a copy of the recording"]
    assert capture.said[-1] == "Saved a copy, copy.mp3, MP3 32 kbps, 12 minutes."
    assert capture._unsaved_take()


# -- tracks ---------------------------------------------------------------------------


def with_tracks(take: Path) -> None:
    for number, who in ((1, "Microphone"), (2, "Zoom and Chrome")):
        take.with_name(f"{take.stem} - Track {number} - {who}.wav").write_bytes(b"t")


def test_tracks_are_asked_about_and_saved_beside(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    with_tracks(take)
    shown = answering(
        capture,
        monkeypatch,
        path=tmp_path / "show.flac",
        row=row_index(capture, take, "flac"),
        tracks="both",
    )
    capture._save_recording_as()
    assert shown == ["Save recording as", "Tracks"]
    plan = capture.written[-1]
    assert [job.dest.name for job in plan.jobs] == [
        "show.flac",
        "show - Track 1 - Microphone.flac",
        "show - Track 2 - Zoom and Chrome.flac",
    ]
    assert plan.jobs[2].spec.metadata.track == "2"
    assert capture.said[-1] == "Saved show.flac and 2 track files, FLAC, 12 minutes."


def test_tracks_only_and_cancelling_the_track_question(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    with_tracks(take)
    answering(
        capture,
        monkeypatch,
        path=tmp_path / "show.wav",
        row=row_index(capture, take, "wav16"),
        tracks=None,
    )
    assert capture._save_recording_as() is False and capture.written == []
    answering(
        capture,
        monkeypatch,
        path=tmp_path / "show.wav",
        row=row_index(capture, take, "wav16"),
        tracks="tracks",
    )
    capture._save_recording_as()
    assert capture.said[-1] == "Saved 2 track files for show, WAV 16-bit, 12 minutes."


# -- unsaved takes --------------------------------------------------------------------


def test_record_asks_about_an_unsaved_take(capture, monkeypatch, tmp_path):
    a_take(capture, tmp_path / "recordings")
    shown = answering(capture, monkeypatch, question="cancel")
    capture._record_from_window()
    assert shown == ["Unsaved recording"] and capture.started == []
    answering(capture, monkeypatch, question="discard")
    capture._record_again()
    assert capture.started == [False]
    assert not capture._unsaved_take()  # asked once; the take stays on disk


def test_save_from_the_record_question_saves_and_does_not_start(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    shown = answering(
        capture,
        monkeypatch,
        question="save",
        path=tmp_path / "keep.mp3",
        row=row_index(capture, take, "mp3-128"),
    )
    capture._record_from_window()
    assert shown == ["Unsaved recording", "Save recording as"]
    assert capture.started == [] and len(capture.written) == 1


def test_a_saved_take_is_not_asked_about(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    answering(
        capture, monkeypatch, path=tmp_path / "x.mp3", row=row_index(capture, take, "mp3-128")
    )
    capture._save_recording_as()
    shown = answering(capture, monkeypatch)
    capture._record_from_window()
    assert shown == [] and capture.started == [False]


def test_closing_with_an_unsaved_take(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    answering(capture, monkeypatch, question="cancel")
    assert capture._close_confirm() is None
    answering(capture, monkeypatch, question="discard")
    assert capture._close_confirm() == "exit"
    closes = []
    monkeypatch.setattr("wx.CallAfter", lambda fn, *a, **k: closes.append(fn))
    answering(
        capture,
        monkeypatch,
        question="save",
        path=tmp_path / "late.mp3",
        row=row_index(capture, take, "mp3-128"),
    )
    assert capture._close_confirm() is None  # stays open until the save ends ...
    assert closes == [capture.frame.Close]  # ... which then closes Capture
    assert capture._exit_requested
    capture._exit_requested = False


def test_closing_with_nothing_unsaved_does_not_ask(capture, monkeypatch):
    shown = answering(capture, monkeypatch)
    assert capture._close_confirm() == "exit" and shown == []


def test_the_question_says_nothing_is_deleted(capture, monkeypatch, tmp_path):
    import wx

    a_take(capture, tmp_path / "recordings")
    seen = {}

    def show(dialog, title):
        seen["text"] = dialog.GetMessage() + " " + dialog.GetExtendedMessage()
        return wx.ID_CANCEL

    monkeypatch.setattr(capture, "_show_modal_dialog", show)
    capture._record_from_window()
    assert seen["text"].startswith("Save this recording before recording another?")
    assert "Don't Save deletes nothing" in seen["text"]
    assert str(tmp_path / "recordings") in seen["text"]


def test_a_failed_save_does_not_close_later(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")

    def fail(name, work, ready, *, failure=None, **_kw):
        failure()

    monkeypatch.setattr(capture, "_submit", fail)
    answering(
        capture,
        monkeypatch,
        question="save",
        path=tmp_path / "late.mp3",
        row=row_index(capture, take, "mp3-128"),
    )
    assert capture._close_confirm() is None
    assert capture._close_after_save is False and capture._unsaved_take()


# -- the writing, through the shared converter ----------------------------------------


def test_writing_reports_progress_and_failures_in_words(tmp_path, monkeypatch):
    from quill.apps import capture_save_as
    from quill.core.audio import convert
    from quill.core.audio.convert import BatchResult, JobResult
    from quill.core.capture_save import format_by_key, plan_save
    from quill.core.speech import ffmpeg

    take = tmp_path / "take.m4a"
    take.write_bytes(b"x")
    plan = plan_save(take, tmp_path / "out.mp3", format_by_key("mp3-64"))
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    heard = []

    def runs(_ffmpeg, jobs, *, workers, on_file_progress, cancel):
        for fraction in (0.05, 0.31, 0.39, 1.0):
            on_file_progress(jobs[0], fraction)
        return BatchResult([JobResult(jobs[0], ok=True)])

    monkeypatch.setattr(convert, "run_conversion_batch", runs)
    assert capture_save_as._write(plan, heard.append).plan is plan
    assert heard == [0, 30, 100]

    def fails(_ffmpeg, jobs, **_kw):
        return BatchResult([JobResult(jobs[0], ok=False, error="disk full")])

    monkeypatch.setattr(convert, "run_conversion_batch", fails)
    with pytest.raises(RuntimeError, match=r"out\.mp3: disk full\."):
        capture_save_as._write(plan)
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: None)
    with pytest.raises(RuntimeError, match="FFmpeg was not found"):
        capture_save_as._write(plan)


def test_the_save_runs_on_the_task_manager_with_progress_in_the_status_bar(
    wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors, tmp_path
):
    from quill.apps import capture_save_as
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    try:
        submitted = {}

        def submit(name, worker, *, on_success, on_failure, on_progress):
            submitted.update(name=name, worker=worker, done=on_success, progress=on_progress)

        monkeypatch.setattr(window._task_manager, "submit", submit)
        monkeypatch.setattr(
            capture_save_as,
            "_write",
            lambda plan, report=None, _cancel=None: report(40) or capture_save_as.SaveOutcome(plan),
        )
        monkeypatch.setattr(window, "_announce", lambda *_a, **_k: None)
        take = a_take(window, tmp_path / "recordings")
        answering(
            window, monkeypatch, path=tmp_path / "bg.mp3", row=row_index(window, take, "mp3-128")
        )
        window._save_recording_as()
        assert submitted["name"] == "Save" and window._busy
        from quill.core.capture_state import state_word

        assert state_word(window) == "Saving"
        plan = submitted["worker"](progress_callback=lambda p: submitted["progress"]("t", p))
        assert window.frame.GetStatusBar().GetStatusText().startswith("Saving bg.mp3, 40 percent")
        submitted["done"]("t", plan)
        assert not window._busy and not window._unsaved_take()
    finally:
        window._take_unsaved = False
        window.frame.Close()


def test_a_take_kept_as_tracks_only_saves_every_track(capture, monkeypatch, tmp_path):
    folder = tmp_path / "recordings"
    take = a_take(capture, folder, suffix=".m4a")
    with_tracks(take)
    first = take.with_name(f"{take.stem} - Track 1 - Microphone.wav")
    take.unlink()  # Separate tracks, no picture: the first track is the take
    capture._path = first
    seen = {}

    def show(dialog, title):
        import wx

        seen.setdefault("titles", []).append(title)
        seen["name"] = dialog.GetFilename()
        dialog.SetPath(str(tmp_path / "talk.mp3"))
        dialog.SetFilterIndex(row_index(capture, first, "mp3-64"))
        return wx.ID_OK

    monkeypatch.setattr(capture, "_show_modal_dialog", show)
    capture._save_recording_as()
    assert seen["titles"] == ["Save recording as"]  # no track question: no mix
    assert seen["name"] == take.stem + ".mp3"
    plan = capture.written[-1]
    assert [job.dest.name for job in plan.jobs] == [
        "talk - Track 1 - Microphone.mp3",
        "talk - Track 2 - Zoom and Chrome.mp3",
    ]
    assert capture.said[-1] == "Saved 2 track files for talk, MP3 64 kbps, 12 minutes."


# -- cancelling a save, and closing during one ----------------------------------------


def deferred(capture, monkeypatch):
    """Hold a started save until the test lets it run: (run,) to finish it."""
    pending = []

    def submit(name, work, ready, *, failure=None, **_kw):
        capture._busy = True
        pending.append((work, ready))

    monkeypatch.setattr(capture, "_submit", submit)

    def run():
        work, ready = pending.pop()
        outcome = work()
        capture._busy = False
        ready(outcome)

    return run


def stopping_runner(started, finished):
    """A converter runner shaped like the real one: temp file, then move.

    The first track finishes. The second writes its temporary file, presses
    Cancel save half way, and then does what the real runner does when the
    batch is stopped: removes the temp file and reports itself skipped.
    """
    import threading

    from quill.core.audio.convert import JobResult

    first_done = threading.Event()

    def runner(_ffmpeg, job, *, hooks=None):
        temp = job.dest.with_name(".convert-partial" + job.dest.suffix)
        if "Track 1" in job.dest.name:
            job.dest.write_bytes(b"finished")
            finished.append(job.dest)
            first_done.set()
            return JobResult(job, ok=True)
        first_done.wait(5)
        temp.write_bytes(b"half")
        started.append(temp)
        hooks.cancel.cancel()  # the person presses Cancel save now
        temp.unlink()
        return JobResult(job, ok=False, skipped=True, error="stopped")

    return runner


def test_cancel_mid_save_keeps_the_take_and_the_finished_file(capture, monkeypatch, tmp_path):
    from quill.apps import capture_save_as
    from quill.core.audio import convert_runner
    from quill.core.speech import ffmpeg

    monkeypatch.setattr(capture_save_as, "_write", real_write)
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    started, finished = [], []
    monkeypatch.setattr(
        convert_runner, "_default_single_runner", stopping_runner(started, finished)
    )
    take = a_take(capture, tmp_path / "recordings")
    with_tracks(take)
    out = tmp_path / "out"
    out.mkdir()
    answering(
        capture,
        monkeypatch,
        path=out / "show.flac",
        row=row_index(capture, take, "flac"),
        tracks="tracks",
    )
    run = deferred(capture, monkeypatch)
    capture._save_recording_as()
    assert capture._saving_now()
    run()
    assert capture.said.count("Save cancelled.") == 1 and capture.said[-1] == "Save cancelled."
    assert not capture._saving_now()
    assert take.is_file() and take.read_bytes() == b"take"  # the take survives
    assert [path.name for path in finished] == ["show - Track 1 - Microphone.flac"]
    assert finished[0].is_file()  # a finished file is never deleted
    assert started and not started[0].exists()  # only the partial output is gone
    assert sorted(path.name for path in out.iterdir()) == ["show - Track 1 - Microphone.flac"]
    assert "kept: show - Track 1 - Microphone.flac" in capture.details.GetValue()
    assert capture._unsaved_take()  # still unsaved
    assert capture._saved_as is None


def test_cancel_before_the_converter_starts_writes_nothing(capture, monkeypatch, tmp_path):
    from quill.apps import capture_save_as
    from quill.core.audio import convert_runner
    from quill.core.speech import ffmpeg

    monkeypatch.setattr(capture_save_as, "_write", real_write)
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    ran = []
    monkeypatch.setattr(
        convert_runner, "_default_single_runner", lambda *a, hooks=None: ran.append(a)
    )
    take = a_take(capture, tmp_path / "recordings")
    answering(capture, monkeypatch, path=tmp_path / "x.mp3", row=row_index(capture, take, "mp3-64"))
    run = deferred(capture, monkeypatch)
    capture._save_recording_as()
    assert capture._cancel_save() is True
    assert capture.frame.GetStatusBar().GetStatusText().startswith("Cancelling the save of x.mp3")
    assert "Save cancelled." not in capture.said  # said once, when it has stopped
    run()
    assert ran == [] and not (tmp_path / "x.mp3").exists()
    assert capture.said[-1] == "Save cancelled." and capture._unsaved_take()


def test_cancel_save_with_nothing_running(capture):
    assert capture._cancel_save() is False
    assert capture.said[-1] == "No save is running."
    labels = [item.GetItemLabel() for item in capture.frame.GetMenuBar().GetMenu(0).GetMenuItems()]
    assert "Cancel sa&ve" in labels
    assert capture.commands.get("capture.cancel_save") is not None


def escape(modifiers=0):
    import wx

    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_ESCAPE)
    if modifiers:
        event.SetControlDown(True)
    return event


def test_escape_cancels_only_while_saving_and_never_a_rehearsal(capture):
    from quill.core.audio.convert import CancelToken

    event = escape()
    capture._save_escape(event)
    assert event.GetSkipped()  # nothing saving: Escape is left to everything else
    token = capture._save_cancel = CancelToken()
    capture._saving_name = "x.mp3"
    playing = SimpleNamespace(active=True)
    real_monitor = capture._mix_rehearsal.monitor
    capture._mix_rehearsal.monitor = playing
    try:
        event = escape()
        capture._save_escape(event)
        assert event.GetSkipped() and not token.is_cancelled()  # Escape stops the rehearsal
    finally:
        capture._mix_rehearsal.monitor = real_monitor
    event = escape(modifiers=1)
    capture._save_escape(event)
    assert event.GetSkipped() and not token.is_cancelled()
    event = escape()
    capture._save_escape(event)
    assert not event.GetSkipped() and token.is_cancelled()
    capture._save_cancel = None


def start_a_held_save(capture, monkeypatch, tmp_path):
    take = a_take(capture, tmp_path / "recordings")
    answering(
        capture,
        monkeypatch,
        path=tmp_path / "interview.mp3",
        row=row_index(capture, take, "mp3-64"),
    )
    run = deferred(capture, monkeypatch)
    capture._save_recording_as()
    return take, run


def test_closing_during_a_save_asks_and_keep_saving_is_the_default(capture, monkeypatch, tmp_path):
    import wx

    take, run = start_a_held_save(capture, monkeypatch, tmp_path)
    later = []
    patch_call_after(monkeypatch, lambda fn, *a, **k: later.append(fn))
    vetoed = []
    capture._capture_close(SimpleNamespace(CanVeto=lambda: True, Veto=lambda: vetoed.append(1)))
    assert vetoed and later == [capture._ask_close_while_saving]  # asked outside EVT_CLOSE
    seen = {}

    def keep(dialog, title):
        seen.update(
            title=title,
            text=dialog.GetMessage(),
            enter=dialog.GetAffirmativeId(),
            escape=dialog.GetEscapeId(),
        )
        return wx.ID_NO

    monkeypatch.setattr(capture, "_show_modal_dialog", keep)
    capture._ask_close_while_saving()
    assert seen["text"] == (
        "Capture is still saving interview.mp3. Stop the save and close, or keep saving?"
    )
    assert seen["enter"] == seen["escape"] == wx.ID_NO  # Keep saving, either way
    assert not capture._save_cancel.is_cancelled() and not capture._close_after_cancel
    run()  # the save goes on to the end, and Capture stays open
    assert capture.said[-1] == "Saved interview.mp3, MP3 64 kbps, 12 minutes."
    assert later == [capture._ask_close_while_saving]
    assert take.is_file()


def test_stop_the_save_and_close(capture, monkeypatch, tmp_path):
    import wx

    from quill.apps import capture_save_as
    from quill.core.audio import convert_runner
    from quill.core.speech import ffmpeg

    monkeypatch.setattr(capture_save_as, "_write", real_write)
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    monkeypatch.setattr(
        convert_runner, "_default_single_runner", lambda *a, hooks=None: pytest.fail("ran")
    )
    take, run = start_a_held_save(capture, monkeypatch, tmp_path)
    monkeypatch.setattr(capture, "_show_modal_dialog", lambda dialog, title: wx.ID_YES)
    later = []
    patch_call_after(monkeypatch, lambda fn, *a, **k: later.append(fn))
    capture._ask_close_while_saving()
    assert capture._save_cancel.is_cancelled() and later == []  # closes once stopped
    run()
    assert capture.said.count("Save cancelled.") == 1
    assert later == [capture.frame.Close] and capture._exit_requested
    assert take.is_file() and not (tmp_path / "interview.mp3").exists()
    capture._exit_requested = False
