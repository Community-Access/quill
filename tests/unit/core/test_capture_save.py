"""QUILL Capture's Save As formats, plans and outcome sentence (wx-free)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from quill.core.audio.convert import build_convert_command
from quill.core.capture_save import (
    SAVE_FORMATS,
    choice_from_settings,
    duration_words,
    format_by_key,
    formats_for,
    outcome_sentence,
    plan_save,
    track_files,
    wildcard,
    with_extension,
)


def test_every_row_is_a_format_the_shared_converter_writes(tmp_path):
    take = tmp_path / "take.m4a"
    for row in SAVE_FORMATS:
        plan = plan_save(take, tmp_path / f"out{row.extension}", row, take=(True, []))
        command = build_convert_command("ffmpeg", plan.jobs[0])
        assert command[-1] == str(tmp_path / f"out{row.extension}")
        if row.bitrate_kbps:
            assert f"{row.bitrate_kbps}k" in command


def test_low_speech_rates_and_lossless_depths_are_offered():
    keys = {row.key for row in SAVE_FORMATS}
    assert {"mp3-32", "mp3-48", "mp3-64", "opus-24", "m4a-64"} <= keys
    assert {"wav16", "wav24", "flac", "ogg-96"} <= keys
    assert format_by_key("wav24").bit_depth == 24


def test_mp4_is_offered_only_for_a_take_with_a_picture():
    assert formats_for(True)[0].key == "mp4"
    assert all(not row.video for row in formats_for(False))


def test_wildcard_is_one_type_per_row():
    text = wildcard(formats_for(False))
    parts = text.split("|")
    assert len(parts) == 2 * len(formats_for(False))
    assert parts[0] == "WAV, 16-bit, uncompressed, for editing (*.wav)" and parts[1] == "*.wav"


def test_extension_follows_the_row():
    mp3 = format_by_key("mp3-64")
    assert with_extension(Path("a.wav"), mp3).name == "a.mp3"
    assert with_extension(Path("a"), mp3).name == "a.mp3"
    assert with_extension(Path("Chapter 1.5"), mp3).name == "Chapter 1.5.mp3"
    assert with_extension(Path("a.MP3"), mp3).name == "a.MP3"


def test_metadata_is_title_date_and_note(tmp_path):
    plan = plan_save(
        tmp_path / "take.mp4",
        tmp_path / "talk.mp3",
        format_by_key("mp3-64"),
        when=date(2026, 12, 14),
        take=(True, []),
    )
    meta = plan.jobs[0].spec.metadata
    assert (meta.title, meta.year) == ("talk", "2026-12-14")
    assert "QUILL Capture" in meta.comment
    assert plan.jobs[0].spec.extract_from_video  # sound from a picture take


def test_track_files_are_found_by_number_and_renamed(tmp_path):
    take = tmp_path / "Sound [1] - 2026.m4a"  # glob characters in the name
    take.write_bytes(b"x")
    for name in ("Track 10 - Music", "Track 2 - Zoom", "Track 1 - Microphone"):
        take.with_name(f"{take.stem} - {name}.wav").write_bytes(b"t")
    (tmp_path / "Other - Track 1 - Microphone.wav").write_bytes(b"t")
    found = track_files(take)
    assert [(number, who) for number, who, _path in found] == [
        (1, "Microphone"),
        (2, "Zoom"),
        (10, "Music"),
    ]
    plan = plan_save(take, tmp_path / "show.opus", format_by_key("opus-32"), tracks="tracks")
    assert not plan.mixed
    assert [path.name for path in plan.tracks] == [
        "show - Track 1 - Microphone.opus",
        "show - Track 2 - Zoom.opus",
        "show - Track 10 - Music.opus",
    ]


def test_an_mp4_copy_never_splits_tracks(tmp_path):
    found = [(1, "Microphone", tmp_path / "t1.wav")]
    plan = plan_save(
        tmp_path / "take.mp4",
        tmp_path / "v.mp4",
        format_by_key("mp4"),
        tracks="both",
        take=(True, found),
    )
    assert len(plan.jobs) == 1 and plan.jobs[0].spec.copy_video


def test_the_outcome_sentence(tmp_path):
    row = format_by_key("mp3-64")
    found = [(1, "Microphone", tmp_path / "a.wav"), (2, "Zoom", tmp_path / "b.wav")]
    target = tmp_path / "interview.mp3"
    mixed = plan_save(tmp_path / "t.m4a", target, row, take=(True, found))
    assert outcome_sentence(mixed, 725) == "Saved interview.mp3, MP3 64 kbps, 12 minutes."
    assert outcome_sentence(mixed) == "Saved interview.mp3, MP3 64 kbps."
    both = plan_save(tmp_path / "t.m4a", target, row, tracks="both", take=(True, found))
    assert outcome_sentence(both, 30, copy=True) == (
        "Saved a copy, interview.mp3 and 2 track files, MP3 64 kbps, 30 seconds."
    )
    flac = plan_save(
        tmp_path / "t.m4a", tmp_path / "x.flac", format_by_key("flac"), take=(True, [])
    )
    assert outcome_sentence(flac, 3900) == "Saved x.flac, FLAC, 1 hour 5 minutes."


def test_duration_words():
    assert duration_words(1) == "1 second"
    assert duration_words(59.4) == "59 seconds"
    assert duration_words(60) == "1 minute"
    assert duration_words(3600) == "1 hour"
    assert duration_words(7260) == "2 hours 1 minute"


def test_remembered_choices_are_checked():
    assert choice_from_settings({
        "save_folder": "C:/x",
        "save_format": "opus-24",
        "save_tracks": "both",
    }) == {"save_folder": "C:/x", "save_format": "opus-24", "save_tracks": "both"}
    assert choice_from_settings({"save_folder": " ", "save_format": "zip", "save_tracks": 3}) == {}


def test_a_take_that_is_its_own_first_track(tmp_path):
    from quill.core.capture_save import take_name, take_tracks

    base = "Sound - 2026.12.14"  # a dot in the name is not an extension
    for number, who in ((1, "Microphone"), (2, "Zoom")):
        (tmp_path / f"{base} - Track {number} - {who}.wav").write_bytes(b"t")
    first = tmp_path / f"{base} - Track 1 - Microphone.wav"
    assert take_name(first) == base
    has_mix, found = take_tracks(first)
    assert not has_mix and [number for number, _who, _path in found] == [1, 2]
    plan = plan_save(first, tmp_path / "talk.flac", format_by_key("flac"), tracks="mix")
    assert not plan.mixed and len(plan.tracks) == 2
    plain = tmp_path / f"{base}.m4a"
    plain.write_bytes(b"x")
    assert take_tracks(plain) == (True, found)
    assert take_name(tmp_path / "Lone - Track 1 - Mic.wav") == "Lone - Track 1 - Mic"
