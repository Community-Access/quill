"""Player's recipes and playlist import use no devices, downloaded filters or media."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from quill.core.media.dsp import Equalizer
from quill.core.media.player_effects import EFFECTS, PRESETS, Chain, Effect
from quill.core.media.player_playlist import track_item
from quill.core.media.player_sound import ListeningChoices, SoundChoice
from quill.core.media.playlist_effects import PREFIX
from quill.core.media.playlist_files import playlist_file_text, read_playlist_text


@pytest.mark.parametrize("key", list(EFFECTS))
def test_choices_round_trip_and_build_only_fixed_recipes(key):
    for index, label in enumerate(EFFECTS[key][1]):
        effect = Effect(key, index)
        assert label in effect.label
        chain = Chain((effect,))
        assert Chain.read(json.loads(json.dumps(chain.data()))) == chain
        if key == "equalizer" and index == 0:
            assert chain.filters() == []
        else:
            assert chain.filters() == [f"lavfi=[{effect.graph()}]"]
        with pytest.raises(ValueError, match="already"):
            Chain((effect, effect))
    with pytest.raises(ValueError):
        Effect(key, len(EFFECTS[key][1]))


def test_tab_edit_keeps_order_custom_bands_and_non_default_settings():
    chain = Chain((Effect("speech"), Effect("silence", 2), Effect("normalize", 1), Effect("room")))
    moved = chain.move(3, -1)
    assert [e.key for e in moved.rows] == ["speech", "silence", "room", "normalize"]
    assert moved.move(0, -1) is moved
    changed = moved.from_controls(
        replace(moved.controls(), boost_db=6, equalizer=Equalizer.preset("voice"))
    )
    assert changed.rows[:4] == moved.rows
    assert changed.controls().boost_db == 6
    assert changed.controls().equalizer.gains == Equalizer.preset("voice").gains
    assert "stop_duration=2" in changed.filters()[0]
    assert "loudnorm=" in changed.filters()[0]
    assert changed.from_controls(changed.controls()) == changed
    clear = changed.set("room", None)
    assert all(e.key != "room" for e in clear.rows)


@pytest.mark.parametrize("suffix", [".m3u8", ".m3u"])
def test_effects_travel_with_a_playlist_without_changing_local_folder_choices(tmp_path, suffix):
    source = tmp_path / "sample.mp3"
    source.touch()
    choices = ListeningChoices()
    choices.put(str(source), "folder", SoundChoice(1.35, effects=PRESETS["One ear"]))
    original = SoundChoice(1.75, 70, effects=PRESETS["Late night"])
    playlist, text = playlist_file_text(
        [track_item(source)], tmp_path / ("mix" + suffix), choice=original, state=choices
    )
    assert text.startswith("#EXTM3U\n" + PREFIX)
    line = text.splitlines()[1]
    assert str(tmp_path) not in line and "1.75" not in line and "volume" not in line
    read = read_playlist_text(text, playlist)
    assert not read.ignored_effects and len(read.items) == 1
    here = ListeningChoices()
    assert here.resolve(str(source), read.sound).effects == PRESETS["Late night"]
    wider = replace(read.sound, effects=None)
    assert here.resolve(str(source), wider).effects == PRESETS["One ear"]
    assert here.resolve(str(source)).effects is None
    here.put(str(source), "folder", SoundChoice(effects=PRESETS["Headphones"]))
    assert here.resolve(str(source), wider).effects == PRESETS["Headphones"]
    here.put(str(source), "item", SoundChoice(effects=Chain()))
    assert here.resolve(str(source), read.sound).effects == Chain()
    for ext in (".xspf", ".pls"):
        _, out = playlist_file_text(
            read.items, playlist.with_suffix(ext), choice=original, state=choices
        )
        assert PREFIX not in out


@pytest.mark.parametrize(
    "row",
    [
        ["amovie", 0, []],
        ["bass", "file", []],
        ["boost", True, []],
        ["mono", 99, []],
        ["room", 0, [1] * 10],
        ["equalizer", 1, [-13] * 10],
        ["equalizer", 1, [False] * 10],
        ["equalizer", 1, ["loudnorm"] * 10],
        [[], 0, []],
        [],
        None,
    ],
)
def test_bad_effect_metadata_does_not_drop_local_tracks_or_reach_engine(tmp_path, row):
    path = tmp_path / "one.mp3"
    path.touch()
    value = {"v": 1, "list": {"v": 1, "rows": [row]}, "folders": []}
    text = f"#EXTM3U\n{PREFIX}{json.dumps(value)}\n{path.name}\n"
    read = read_playlist_text(text, tmp_path / "music.m3u8")
    assert read.ignored_effects and read.sound == SoundChoice()
    assert len(read.items) == 1


@pytest.mark.parametrize("raw", ["{", "[]" * 40000, "[" * 5000, "null", '{"v":false}'])
def test_limits_on_unknown_or_unreadable_metadata(tmp_path, raw):
    playlist = read_playlist_text(
        PREFIX + raw + "\nhttps://example.org/test.mp3\n", tmp_path / "list.m3u"
    )
    assert playlist.ignored_effects and len(playlist.items) == 1


def test_missing_audio_does_not_shift_the_next_folder_import(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    a = first / "one.mp3"
    b = second / "two.mp3"
    b.touch()
    state = ListeningChoices()
    state.put(str(a), "folder", SoundChoice(effects=PRESETS["One ear"]))
    path, text = playlist_file_text(
        [track_item(a), track_item(b)], tmp_path / "two.m3u", state=state
    )
    result = read_playlist_text(text, path)
    assert len(result.items) == 1 and result.skipped == 1
    assert state.resolve(str(b), result.sound).effects is None
