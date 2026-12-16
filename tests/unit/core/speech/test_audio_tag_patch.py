"""Preserve every unrelated MP3 frame and MP4 atom on narrowly selected edits (#2877)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import mutagen
import pytest
from mutagen import id3
from mutagen.mp4 import MP4, MP4Cover

from quill.core.media import player_edits as disk
from quill.core.speech.audio_tag_patch import FIELDS, checked_edits, patch_copy, read_fields
from quill.core.speech.audio_tags import TagReadError, TagWriteError
from tests.unit.core.speech.test_audio_tags import _PNG_1X1
from tests.unit.core.speech.test_audio_tags import empty_m4a as empty_m4a
from tests.unit.core.speech.test_audio_tags import silent_mp3 as silent_mp3

FIELDS_ALL = dict(
    title="Example",
    artist="Voice",
    album="Album",
    album_artist="Band",
    track="3/12",
    year="2025",
    genre="Speech",
    comment="Listen again",
)


def _frames(path: Path, version=4):
    block = id3.ID3()
    block.add(id3.TIT2(encoding=1, text=["Original"]))
    block.add(id3.TXXX(encoding=1, desc="Custom", text=["keep"]))
    for index, (desc, lang) in enumerate([("", "eng"), ("second", "deu")]):
        block.add(id3.COMM(encoding=1, lang=lang, desc=desc, text=[f"Remark {index}"]))
        block.add(id3.USLT(encoding=1, lang=lang, desc=desc, text=f"Lyrics {index}"))
        block.add(id3.APIC(encoding=1, mime="image/png", type=index + 3, desc=desc, data=_PNG_1X1))
    block.save(str(path), v2_version=version)


def _extras(path):
    return {k: v.pprint() for k, v in id3.ID3(path).items() if not k.startswith("TIT2")}


@pytest.mark.parametrize("version", [3, 4])
def test_one_title_preserves_all_pictures_lyrics_and_comments(silent_mp3, version, quill_data_dir):
    _frames(silent_mp3, version)
    before = _extras(silent_mp3)
    assert len(before) == 7
    old = silent_mp3.read_bytes()
    prepared = disk.prepare_edit(
        silent_mp3, disk.revision(silent_mp3), lambda p: patch_copy(p, {"title": "Different"})
    )
    assert prepared and silent_mp3.read_bytes() == old
    assert prepared.install()
    tag = id3.ID3(silent_mp3)
    assert tag.version[1] == version
    assert tag["TIT2"].text == ["Different"]
    assert [f.data for f in tag.getall("APIC")] == [_PNG_1X1, _PNG_1X1]
    assert _extras(silent_mp3) == before


def test_comment_only_touches_the_primary_id(silent_mp3):
    _frames(silent_mp3)
    assert read_fields(silent_mp3).get("comment") == "Remark 0"
    assert patch_copy(silent_mp3, {"comment": "Changed"})
    assert id3.ID3(silent_mp3)["COMM:second:deu"].text == ["Remark 1"]
    assert patch_copy(silent_mp3, {"comment": ""})
    assert read_fields(silent_mp3).get("comment") == ""
    assert id3.ID3(silent_mp3)["COMM:second:deu"].text == ["Remark 1"]


def test_mp4_preserves_multiple_pictures_and_unrelated_atoms(empty_m4a):
    audio = MP4(empty_m4a)
    if audio.tags is None:
        audio.add_tags()
    audio.tags["covr"] = [MP4Cover(_PNG_1X1, imageformat=MP4Cover.FORMAT_PNG) for _ in range(2)]
    audio.tags["©lyr"] = ["Verse"]
    audio.save()
    assert patch_copy(empty_m4a, FIELDS_ALL)
    assert read_fields(empty_m4a).values == FIELDS_ALL
    saved = MP4(empty_m4a).tags
    assert len(saved["covr"]) == 2 and saved["©lyr"] == ["Verse"]


def test_model_and_no_change(silent_mp3):
    assert {field.key for field in FIELDS} == FIELDS_ALL.keys()
    assert len({f.label.split("&")[1][0].lower() for f in FIELDS}) == 8
    assert patch_copy(silent_mp3, FIELDS_ALL)
    assert read_fields(silent_mp3).values == FIELDS_ALL
    before = silent_mp3.read_bytes()
    assert not patch_copy(silent_mp3, {"artist": "Voice"})
    assert before == silent_mp3.read_bytes()


@pytest.mark.parametrize(
    "suffix,codec", [(".flac", "flac"), (".ogg", "libvorbis"), (".opus", "libopus")]
)
def test_vorbis_fields_keep_other_keys(tmp_path, suffix, codec):
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.stability.safe_subprocess import run_subprocess_safely

    tool = find_ffmpeg()
    if tool is None:
        pytest.skip("FFmpeg is required for silent container fixtures")
    path = tmp_path / ("clip" + suffix)
    args = [
        tool,
        "-nostdin",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=48000:cl=mono",
        "-t",
        "0.1",
        "-c:a",
        codec,
        str(path),
    ]
    if run_subprocess_safely(args, timeout_seconds=30).returncode:
        pytest.skip(f"No {codec} encoder available")
    audio = mutagen.File(path)
    audio["custom"] = ["one", "two"]
    audio.save()
    assert patch_copy(path, FIELDS_ALL)
    assert read_fields(path).values == FIELDS_ALL
    assert mutagen.File(path)["custom"] == ["one", "two"]
    assert patch_copy(path, {"comment": ""})
    assert not read_fields(path).get("comment")


@pytest.mark.parametrize(
    "edits",
    [
        {"track": "2/1"},
        {"track": "0"},
        {"track": "65536"},
        {"track": "wrong"},
        {"year": "bad"},
        {"other": ""},
        {"title": "\0"},
    ],
)
def test_refuses_invalid_edits(edits):
    with pytest.raises(TagWriteError):
        checked_edits(edits)


def test_unsupported_and_invalid(tmp_path):
    for suffix in [".jpg", ".mp3", ".flac", ".opus", ".m4a"]:
        path = tmp_path / ("other" + suffix)
        path.write_bytes(b"not a recording")
        with pytest.raises(TagReadError):
            read_fields(path)


def test_retry_only_after_lock_lifts(silent_mp3, monkeypatch, quill_data_dir):
    before = silent_mp3.read_bytes()
    work = disk.prepare_edit(
        silent_mp3, disk.revision(silent_mp3), lambda path: patch_copy(path, {"title": "Saved"})
    )
    assert work and work.copy.parent == silent_mp3.parent
    original = disk.os.replace

    def locked(source, target):
        if Path(target) == silent_mp3:
            raise PermissionError("playing")
        return original(source, target)

    monkeypatch.setattr(disk.os, "replace", locked)
    assert not work.install()
    assert silent_mp3.read_bytes() == before and work.copy.exists()
    monkeypatch.setattr(disk.os, "replace", original)
    assert work.install() and not work.copy.exists()
    assert read_fields(silent_mp3).get("title") == "Saved"


@pytest.mark.parametrize("side", ["path", "copy"])
def test_no_replacement_if_either_version_changes(silent_mp3, quill_data_dir, side):
    older = disk.revision(silent_mp3)
    work = disk.prepare_edit(silent_mp3, older, lambda p: patch_copy(p, {"title": "Pending"}))
    assert work
    getattr(work, side).write_bytes(b"a different edit")
    before = silent_mp3.read_bytes()
    with pytest.raises(OSError, match="changed"):
        work.install()
    assert before == silent_mp3.read_bytes() and work.copy.exists()


def test_stale_input_and_failed_writer_leave_no_extra_files(silent_mp3):
    expected = disk.revision(silent_mp3)
    writer = Mock(side_effect=OSError("out of space"))
    with pytest.raises(OSError, match="space"):
        disk.prepare_edit(silent_mp3, expected, writer)
    assert not list(silent_mp3.parent.glob(".quill-edit-*"))
    assert disk.prepare_edit(silent_mp3, expected, lambda p: False) is None
    silent_mp3.write_bytes(b"other change")
    with pytest.raises(OSError, match="changed"):
        disk.prepare_edit(silent_mp3, expected, writer)
    writer.assert_called_once()
