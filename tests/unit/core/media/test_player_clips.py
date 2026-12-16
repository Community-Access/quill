"""Clip selection and local index, independent of the audio renderer and user data."""

from __future__ import annotations

import json
from dataclasses import asdict, replace

import pytest

from quill.core.audio.sections import Section
from quill.core.media import clips as common
from quill.core.media.player_clips import PlayerClips, PlayerMarks, source_id
from quill.core.podcasts import clips as cast


@pytest.mark.parametrize(
    "name",
    [
        "Clip",
        "ClipMarks",
        "ClipRender",
        "ClipStore",
        "nudge",
        "precise",
        "parse_time",
        "new_id",
        "from_chapter",
    ],
)
def test_cast_and_player_share_one_implementation(name):
    assert getattr(cast, name) is getattr(common, name)


def test_mark_then_nudge_to_exact_quarter_second(tmp_path):
    path = tmp_path / "my track.mp3"
    marks = PlayerMarks(path, 300000)
    assert marks.mark("start", 250000) == "Start, 4 minutes 10 seconds."
    assert marks.move("start", -250) == "Start, 4 minutes 9.75 seconds."
    with pytest.raises(ValueError):
        marks.selection()
    assert marks.mark("end", 265000) == "End, 4 minutes 25 seconds."
    assert marks.move("end", 250) == "End, 4 minutes 25.25 seconds."
    clip = marks.selection("Guest talk")
    assert marks.range_for(clip) == Section(path, 249750, 265250, "Guest talk")
    assert clip.length_ms == 15500


def test_end_alone_and_limits(tmp_path):
    with pytest.raises(ValueError):
        PlayerMarks(tmp_path, 499)
    marks = PlayerMarks(tmp_path / "song.mp3", 4200)
    with pytest.raises(ValueError):
        marks.move("start", 250)
    marks.mark("end", 0)
    assert marks.selection().start_ms == 0
    assert marks.selection().end_ms == 500
    marks.marks.clear()
    marks.mark("start", 4200)
    marks.mark("end", 500)
    assert marks.selection().start_ms == 3700
    assert marks.selection().end_ms == 4200
    assert "cannot move further" in marks.move("end", 250)
    assert "cannot move further" in marks.move("start", 250)


def test_ranges_do_not_move_across_files_or_replacements(tmp_path):
    path = tmp_path / "sample.mp3"
    marks = PlayerMarks(path, 10000)
    marks.mark("end", 9000)
    clip = marks.selection()
    with pytest.raises(ValueError):
        PlayerMarks(tmp_path / "other.mp3", 10000).range_for(clip)
    with pytest.raises(ValueError):
        PlayerMarks(path, 3000).range_for(clip)
    with pytest.raises(ValueError):
        marks.range_for(replace(clip, start_ms=-1))


def test_store_rename_delete_and_stale_change(tmp_path):
    path = tmp_path / "private original.mp3"
    alias = tmp_path / "alias.mp3"
    marks = PlayerMarks(path, 30000)
    marks.mark("end", 9000)
    clip = marks.selection("Opening")
    collection = PlayerClips(tmp_path)
    collection.remember(clip)
    assert collection.for_file(alias) == []
    assert collection.for_file(path) == [clip]
    assert str(tmp_path) not in collection.path.read_text()
    assert path.name not in collection.path.read_text()
    assert not (tmp_path / "podcast-clips.json").exists()
    with pytest.raises(ValueError):
        collection.remember(clip)
    restored = PlayerClips(tmp_path)
    restored.revise(clip, "New name")
    with pytest.raises(ValueError):
        collection.revise(clip, None)
    changed = collection.for_file(path)[0]
    assert changed.title == "New name"
    restored.revise(changed, None)
    assert not restored.for_file(path)


@pytest.mark.parametrize(
    "broken",
    [
        b"unreadable",
        b"[]",
        b'{"schema_version":2,"clips":[]}',
        b'{"schema_version":1,"clips":[null]}',
    ],
)
def test_index_is_never_overwritten_after_a_bad_read(tmp_path, broken):
    collection = PlayerClips(tmp_path)
    collection.path.parent.mkdir()
    collection.path.write_bytes(broken)
    marks = PlayerMarks(tmp_path / "song.wav", 5000)
    marks.mark("end", 3000)
    with pytest.raises(OSError, match="untouched"):
        collection.remember(marks.selection())
    assert collection.path.read_bytes() == broken


@pytest.mark.parametrize(
    "updates",
    [
        {"id": "unrelated"},
        {"start_ms": True},
        {"start_ms": -1},
        {"end_ms": 100},
        {"title": "bad\nname"},
        {"created": None},
        {"episode_guid": "not a path"},
        {"show_id": "cast"},
        {"unknown": 1},
    ],
)
def test_reject_bad_rows_without_losing_other_records(tmp_path, updates):
    path = tmp_path / "song.wav"
    clip = common.Clip(common.new_id(), "player", source_id(path), "Verse", 0, 3000)
    store = PlayerClips(tmp_path)
    store.remember(clip)
    extra = asdict(replace(clip, id=common.new_id())) | updates
    raw = json.dumps({"schema_version": 1, "clips": [asdict(clip), extra]})
    store.path.write_text(raw)
    with pytest.raises(OSError):
        store.revise(clip, "Replacement")
    assert store.path.read_text() == raw


def test_new_invalid_clip_is_not_persisted(tmp_path):
    store = PlayerClips(tmp_path)
    with pytest.raises(ValueError):
        store.remember(common.Clip("id", "show", "episode", "No", 0, 0))
    assert not store.path.exists()
