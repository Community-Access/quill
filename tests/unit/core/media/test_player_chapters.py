"""Local chapter editing, preservation and failure paths, using generated media only."""

from __future__ import annotations

import json
from unittest.mock import Mock

import mutagen
import pytest
from mutagen.mp4 import MP4, MP4Cover

from quill.core.media import player_chapter_files as files
from quill.core.media import player_remux as mux
from quill.core.media.player_chapters import ChapterDraft, proposed, time_words
from quill.core.media.player_edits import revision
from quill.core.speech.chapters import Chapter, ChapterEditError
from quill.core.speech.ffmpeg import find_ffmpeg, find_ffprobe
from quill.stability.safe_subprocess import run_subprocess_safely
from tests.unit.core.speech.test_audio_tag_patch import _extras, _frames
from tests.unit.core.speech.test_audio_tags import _PNG_1X1
from tests.unit.core.speech.test_audio_tags import silent_mp3 as silent_mp3

pytestmark = pytest.mark.usefixtures("quill_data_dir")


def draft(path, rows=(), duration=4000):
    return ChapterDraft(path, revision(path), duration, tuple(rows), files.cue_revision(path))


def recording(folder, suffix, *, extra=False):
    tool = find_ffmpeg()
    if not tool or not find_ffprobe():
        pytest.skip("FFmpeg and FFprobe needed for generated containers")
    path = folder / ("Chapter sample " + suffix)
    args = [tool, "-nostdin", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
    if extra:
        args += [
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=64x64:r=5",
            "-map",
            "0:a",
            "-map",
            "0:a",
            "-map",
            "1:v",
            "-c:v",
            "mpeg4",
            "-metadata:s:a:0",
            "language=eng",
            "-metadata:s:a:1",
            "language=fra",
            "-disposition:a:1",
            "visual_impaired",
        ]
    codec = {".flac": "flac", ".ogg": "libvorbis", ".opus": "libopus", ".wav": "pcm_s16le"}.get(
        suffix, "aac"
    )
    args += ["-t", "4", "-c:a", codec, "-metadata", "title=Original"]
    if suffix == ".m4b":
        args += ["-f", "ipod"]
    result = run_subprocess_safely([*args, str(path)], timeout_seconds=30)
    if result.returncode and "Unknown encoder" in result.stderr:
        pytest.skip(f"Missing encoder for {suffix}")
    assert result.returncode == 0, result.stderr
    return path


def test_draft_history_and_preview(silent_mp3):
    state = draft(silent_mp3, duration=800_000)
    original = silent_mp3.read_bytes()
    assert state.history() == "Nothing to undo."
    assert state.insert(723_000) == "Chapter 2 added at 12 minutes 3 seconds."
    assert state.focus == 1
    assert state.retime(-250) == "12 minutes 2.75 seconds"
    state.rename("New title")
    assert state.remove() == "Removed New title."
    assert "Undid removing" in state.history()
    assert state.focus == 1 and state.selected().title == "New title"
    assert "Redid removing" in state.history(redo=True)
    state.history()
    state.rename("New ending")
    assert state.history(redo=True) == "Nothing to redo."
    for _ in range(4):
        state.history()
    assert not state.changed
    assert not state.rows and state.focus == 0
    assert silent_mp3.read_bytes() == original
    assert not (silent_mp3.parent / "Backups").exists()


@pytest.mark.parametrize(
    ("ms", "words"),
    [
        (0, "0 seconds"),
        (1000, "1 second"),
        (3600000, "1 hour"),
        (61000, "1 minute 1 second"),
        (7250, "7.25 seconds"),
    ],
)
def test_clock(ms, words):
    assert time_words(ms) == words


def test_invalid_operations(silent_mp3):
    state = draft(silent_mp3)
    with pytest.raises(ValueError):
        state.insert(4000)
    with pytest.raises(ValueError):
        state.remove()
    state.insert(0)
    assert state.focus == 0 and len(state.rows) == 1
    with pytest.raises(ChapterEditError):
        state.insert(10)
    for bad in ["", "a" * 301, "one\ntwo", "null\x00"]:
        with pytest.raises(ValueError):
            state.rename(bad)
    state.insert(3000)
    state.retime(5000)
    assert state.selected().start_ms == 3750
    assert "boundary" in state.retime(250)


@pytest.mark.parametrize("version", [3, 4])
def test_id3_backup_once_keeps_all_other_frames(silent_mp3, version):
    _frames(silent_mp3, version)
    original = silent_mp3.read_bytes()
    extras = _extras(silent_mp3)
    state = draft(silent_mp3)
    state.insert(1000)
    result = files.save_chapters(state)
    assert result.backup.read_bytes() == original
    assert result.backup.parent == silent_mp3.parent / "Backups"
    assert str(result.backup.parent) in result.message()
    assert tuple(files.read_track_chapters(silent_mp3)) == state.rows
    assert {
        k: v for k, v in _extras(silent_mp3).items() if not k.startswith(("CHAP", "CTOC"))
    } == extras
    state = draft(silent_mp3, result.rows)
    state.remove()
    state.remove()
    again = files.save_chapters(state)
    assert again.backup == result.backup and again.backup.read_bytes() == original
    assert files.read_track_chapters(silent_mp3) == []
    assert extras == _extras(silent_mp3)


@pytest.mark.parametrize("suffix", [".m4b", ".m4a", ".mp4", ".mka", ".ogg", ".opus", ".flac"])
def test_write_read_rename_remove_all(tmp_path, suffix):
    path = recording(tmp_path, suffix)
    if suffix in {".m4a", ".m4b", ".mp4"}:
        audio = MP4(str(path))
        audio["----:com.apple.iTunes:Custom"] = [b"Keep me"]
        audio["covr"] = [MP4Cover(_PNG_1X1, imageformat=MP4Cover.FORMAT_PNG)] * 2
        audio.save()
        tags = dict(audio.tags)
    elif suffix != ".mka":
        audio = mutagen.File(path)
        audio["chapter_author"] = ["Original", "Other"]
        audio.save()
    original = path.read_bytes()
    state = draft(path)
    state.insert(1260)
    state.rename("One = #1 ; café")
    result = files.save_chapters(state)
    assert result.backup.read_bytes() == original
    assert [(c.start_ms, c.title) for c in files.read_track_chapters(path)] == [
        (0, "Chapter 1"),
        (1260, "One = #1 ; café"),
    ]
    state = draft(path, result.rows)
    state.rename("Start here")
    saved = files.save_chapters(state)
    assert files.read_track_chapters(path)[0].title == "Start here"
    state = draft(path, saved.rows)
    state.remove()
    state.remove()
    files.save_chapters(state)
    assert not files.read_track_chapters(path)
    if suffix in {".m4a", ".m4b", ".mp4"}:
        assert dict(MP4(str(path)).tags) == tags
    elif suffix != ".mka":
        assert mutagen.File(path)["chapter_author"] == ["Original", "Other"]


@pytest.mark.parametrize("suffix", [".mp4", ".mka"])
def test_two_audio_languages_and_video_survive(tmp_path, suffix):
    path = recording(tmp_path, suffix, extra=True)
    before = mux._inventory(mux._inspect(path))
    assert sum(before.values()) == 3
    state = draft(path)
    state.insert(2000)
    files.save_chapters(state)
    assert before == mux._inventory(mux._inspect(path))


def test_lossy_remux_keeps_original(tmp_path, monkeypatch):
    path = recording(tmp_path, ".m4a")
    original = path.read_bytes()
    state = draft(path)
    state.insert(1000)
    monkeypatch.setattr(mux, "_inventory", Mock(side_effect=[{"one": 1}, {}]))
    with pytest.raises(OSError, match="tracks"):
        files.save_chapters(state)
    assert path.read_bytes() == original
    assert not list(tmp_path.glob(".quill-*"))


@pytest.mark.parametrize("failure", ["backup", "changed", "busy", "invalid", "copy"])
def test_no_replacement_when_unsafe(silent_mp3, monkeypatch, failure):
    state = draft(silent_mp3)
    state.insert(1000)
    if failure == "backup":
        monkeypatch.setattr(files, "_backup", Mock(side_effect=PermissionError("Backups")))
    elif failure == "changed":
        silent_mp3.write_bytes(b"new")
    elif failure == "busy":
        from quill.core.media.player_edits import PreparedEdit

        monkeypatch.setattr(PreparedEdit, "install", Mock(return_value=False))
    elif failure == "invalid":
        state.rows = (Chapter(0, "bad", 0, 9999),)
    else:
        monkeypatch.setattr(files, "read_mp3_chapters", Mock(return_value=[]))
    content = silent_mp3.read_bytes()
    with pytest.raises((OSError, ValueError)):
        files.save_chapters(state)
    assert silent_mp3.read_bytes() == content and state.changed
    assert not list(silent_mp3.parent.glob(".quill-*"))


def test_damaged_backup_never_overwritten(silent_mp3):
    state = draft(silent_mp3)
    state.insert(1000)
    result = files.save_chapters(state)
    result.backup.write_bytes(b"unexpected")
    original = silent_mp3.read_bytes()
    new = draft(silent_mp3, result.rows)
    new.rename("Later")
    with pytest.raises(OSError, match="existing backup"):
        files.save_chapters(new)
    assert result.backup.read_bytes() == b"unexpected"
    assert original == silent_mp3.read_bytes()


def test_cue_no_overwrite_then_round_trip(tmp_path):
    path = recording(tmp_path, ".wav")
    original = path.read_bytes()
    state = draft(path)
    state.insert(1260)
    cue = path.with_suffix(".cue")
    cue.write_text("An editor created this separately.")
    with pytest.raises(ValueError, match="existing CUE"):
        files.save_chapters(state)
    assert cue.read_text() == "An editor created this separately."
    cue.rename(path.with_suffix(".prior"))
    saved = files.save_chapters(state)
    assert saved.destination == cue and saved.backup is None and "CUE sheet" in saved.message()
    assert abs(files.read_track_chapters(path)[1].start_ms - 1260) <= 7
    state = draft(path, saved.rows)
    state.rename("Begin")
    previous = cue.read_bytes()
    again = files.save_chapters(state)
    assert again.backup.read_bytes() == previous
    assert files.read_track_chapters(path)[0].title == "Begin"
    assert path.read_bytes() == original


def test_local_suggestions(tmp_path, monkeypatch):
    stream = tmp_path / "audio.wav"
    marks = [Chapter(0, "First", 0, 5000), Chapter(1, "Last", 5000, 9000)]
    monkeypatch.setattr("quill.core.speech.silence.detect_silence_chapters", lambda path: marks)
    assert proposed(stream, 9000) == marks
    document = tmp_path / "local.json"
    document.write_text(
        json.dumps({
            "segments": [
                {
                    "startTime": i * 15,
                    "body": "garden compost soil seedling"
                    if i < 16
                    else "engine gearbox clutch piston",
                }
                for i in range(32)
            ]
        })
    )
    rows = proposed(stream, 480000, document)
    assert len(rows) >= 2 and "garden" in rows[0].title.lower() and rows[-1].end_ms == 480000
    document.write_text("No timestamps.")
    assert proposed(stream, 480000, document) == []
    assert not stream.exists()


def test_another_editor_changed_markers_before_the_first_key(silent_mp3):
    state = draft(silent_mp3)
    state.insert(1000)
    files.save_chapters(state)
    new_audio = silent_mp3.read_bytes()
    stale = draft(silent_mp3, rows=())
    stale.insert(1500)
    with pytest.raises(OSError, match="do not match"):
        files.save_chapters(stale)
    assert silent_mp3.read_bytes() == new_audio
