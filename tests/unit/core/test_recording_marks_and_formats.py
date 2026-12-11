"""Mark this moment's .cue (G5), the one-ear after-check (G7) and the sound format (G9)."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import pytest

from quill.core.audio.chapter_plan import find_chapter_list
from quill.core.demo_recording import SOUND_FORMATS, DemoPlan, MarkerLog, SoundSource
from quill.core.demo_recording_ffmpeg import sound_file_command
from quill.core.demo_recording_session import SessionRecord, markers_from_session
from quill.core.demo_recording_verify import (
    ProbeResult,
    SourceLevel,
    Verification,
    classify,
    cue_sheet,
    save_reports,
)
from quill.core.quick_capture import QuickCaptureRequest, build_plan

# -- G5: Mark this moment -----------------------------------------------------


def _marks() -> MarkerLog:
    log = MarkerLog()
    log.add(5.0, "Screen hidden")  # automatic: never a chapter
    log.add(724.25, "Mark 1", user=True)
    log.add(1800.5, "Mark 2", user=True)
    return log


def test_the_cue_names_the_file_starts_at_zero_and_has_one_track_per_mark():
    text = cue_sheet(Path("Take.mp3"), _marks(), 2000.0)
    assert text.splitlines()[0] == 'FILE "Take.mp3" MP3'
    assert text.count("TRACK") == 3 and "Screen hidden" not in text
    assert "INDEX 01 00:00:00" in text
    assert "INDEX 01 12:04:19" in text  # 724.25 s: 12 min 4 s and 19/75
    assert 'TITLE "Mark 2"' in text and "INDEX 01 30:00:38" in text


def test_no_mark_means_no_cue():
    log = MarkerLog()
    log.add(3.0, "Microphone muted")
    assert cue_sheet(Path("Take.m4a"), log) == ""


def test_the_saved_cue_is_what_studios_chapter_workbench_finds(tmp_path):
    video = tmp_path / "Take.m4a"
    video.write_bytes(b"")
    plan = DemoPlan(
        target_kind="desktop", target_label="Audio only", bounds=(0, 0, 0, 0), folder=str(tmp_path)
    )
    save_reports(video, Verification("Verified", "", duration=2000.0), plan, _marks())
    assert (tmp_path / "Take.cue").is_file()
    found = find_chapter_list(video, 2_000_000)
    assert found is not None
    path, chapters = found
    assert path.name == "Take.cue"
    assert [c.title for c in chapters] == ["Start", "Mark 1", "Mark 2"]
    assert (tmp_path / "Take.markers.txt").read_text().count("Mark") == 2


def test_a_recovered_session_keeps_which_marks_were_the_persons():
    session = SessionRecord(plan={}, output="x.m4a", started="")
    session.markers = [
        {"seconds": 1.0, "label": "Mark 1", "failure": False, "user": True},
        {"seconds": 2.0, "label": "Screen hidden", "failure": False},
    ]
    log = markers_from_session(session)
    assert [m.label for m in log.user_marks] == ["Mark 1"]


# -- G7: one ear, after the fact -----------------------------------------------


def _plan(**kw) -> DemoPlan:
    values = dict(target_kind="desktop", target_label="Audio only", bounds=(0, 0, 0, 0), folder=".")
    values.update(kw)
    return DemoPlan(**values)


def _evaluate(levels):
    plan = _plan(screen=False, sources=(SoundSource("app", "Zoom", "application", enabled=True),))
    probe = ProbeResult(audio_streams=1, duration=10.0, audio_codec="aac")
    return classify(
        plan,
        probe,
        expected_duration=10.0,
        decode_errors=[],
        black=[],
        levels=levels,
        markers=MarkerLog(),
    )


def test_a_one_sided_source_is_needs_review_and_said_by_name():
    result = _evaluate([SourceLevel("Zoom", -6.0, -20.0, False, 10.0, one_ear="left")])
    assert result.state == "Needs review"
    assert "Zoom is only in the left ear" in result.sentence
    assert any(c.name == "Zoom is only in the left ear" and not c.passed for c in result.checks)


def test_a_centred_source_is_not_reported():
    result = _evaluate([SourceLevel("Zoom", -6.0, -20.0, False, 10.0)])
    assert result.state == "Verified"
    assert not any("ear" in c.name for c in result.checks)


def _wav(path: Path, left: int, right: int, frames: int = 4800) -> Path:
    import struct

    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(48000)
        handle.writeframes(struct.pack("<hh", left, right) * frames)
    return path


def test_the_wav_parts_of_a_source_are_measured_per_channel(tmp_path):
    from quill.platform.windows.wav_balance import one_ear_of_wavs

    assert one_ear_of_wavs([_wav(tmp_path / "a.wav", 8000, 0)]) == "left"
    assert one_ear_of_wavs([_wav(tmp_path / "b.wav", 0, 8000)]) == "right"
    assert one_ear_of_wavs([_wav(tmp_path / "c.wav", 8000, 8000)]) == ""  # centred
    assert one_ear_of_wavs([_wav(tmp_path / "d.wav", 0, 0)]) == ""  # silence is not one ear


# -- G9: the sound-only file format ---------------------------------------------


def _request(**kw) -> QuickCaptureRequest:
    return QuickCaptureRequest(
        "audio",
        Path("."),
        microphone=True,
        microphone_device="Mic",
        microphone_endpoint="{mic}",
        **kw,
    )


@pytest.mark.parametrize("fmt", ["m4a", "mp3", "wav", "flac", "opus"])
def test_each_format_reaches_the_plan_and_names_the_file(fmt):
    plan = build_plan(_request(sound_format=fmt), recorder_pid=1)
    assert plan.sound_format == fmt
    assert plan.extension == SOUND_FORMATS[fmt][1]


def test_m4a_stays_the_default_and_an_unknown_format_falls_back():
    assert build_plan(_request(), recorder_pid=1).sound_format == "m4a"
    assert build_plan(_request(sound_format="aiff"), recorder_pid=1).sound_format == "m4a"


def test_a_picture_is_always_mp4_whatever_the_sound_format():
    from quill.core.studio_capture import CaptureTarget

    target = CaptureTarget("display", "Display 1", (0, 0, 10, 10), device=r"\\.\DISPLAY1")
    request = QuickCaptureRequest(
        "both", Path("."), target, microphone=True, microphone_endpoint="{m}", sound_format="wav"
    )
    assert build_plan(request, recorder_pid=1).extension == ".mp4"


@pytest.mark.parametrize(
    ("fmt", "codec"),
    [("m4a", "aac"), ("mp3", "libmp3lame"), ("wav", "pcm_s16le"), ("flac", "flac")],
)
def test_each_format_encodes_with_its_own_codec(fmt, codec):
    command = sound_file_command("ffmpeg", Path("list.txt"), Path(f"out.{fmt}"), fmt)
    assert command[command.index("-c:a") + 1] == codec
    assert command[-1] == f"out.{fmt}"


def test_the_saved_preference_is_read_back_and_a_bad_value_is_m4a(tmp_path):
    from types import SimpleNamespace

    from quill.apps.capture_accessibility import CaptureAccessibility

    owner = SimpleNamespace(_capture_recording_file=tmp_path / "capture-recording.json")
    read = CaptureAccessibility._read_capture_sound_format
    assert read(owner) == "m4a"
    owner._capture_recording_file.write_text(json.dumps({"sound_format": "flac"}))
    assert read(owner) == "flac"
    owner._capture_recording_file.write_text(json.dumps({"sound_format": "exe"}))
    assert read(owner) == "m4a"
