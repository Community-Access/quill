"""The sound effects round (winamp.md part 4): every effect, the chain order,
the automatic limiter, Effects off, and the per-item memory and presets."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.media import sound_effects as fx
from quill.core.media.dsp import (
    DspSettings,
    Equalizer,
    build_audio_filters,
    effects_in_order,
    lavfi_chain,
)
from quill.core.media.sound_effects import SoundEffects
from quill.core.media.sound_memory import SoundMemory, SoundSetup, item_scopes

LIMITER = fx.LIMITER_FILTER


def _chain(**effects: object) -> list[str]:
    return build_audio_filters(DspSettings(effects=SoundEffects(**effects)))  # type: ignore[arg-type]


# -- each effect's filter ---------------------------------------------------------


@pytest.mark.parametrize(
    ("effects", "expected"),
    [
        ({"loudness": "measure"}, ["loudnorm=I=-16:TP=-1.5:LRA=11", "aresample=48000"]),
        ({"low_cut": "light"}, ["highpass=f=60"]),
        ({"low_cut": "strong"}, ["highpass=f=120"]),
        ({"noise": "light"}, ["afftdn=nr=10:nf=-50"]),
        ({"noise": "strong"}, ["afftdn=nr=20:nf=-40"]),
        ({"deesser": "light"}, ["deesser=i=0.3:m=0.5:f=0.5"]),
        ({"deesser": "strong"}, ["deesser=i=0.7:m=0.5:f=0.5"]),
        (
            {"compressor": "light"},
            ["acompressor=threshold=-24dB:ratio=2:attack=20:release=250:makeup=1.26"],
        ),
        (
            {"compressor": "medium"},
            ["acompressor=threshold=-30dB:ratio=3:attack=20:release=250:makeup=1.58"],
        ),
        (
            {"compressor": "strong"},
            ["acompressor=threshold=-36dB:ratio=4:attack=20:release=250:makeup=2"],
        ),
        ({"crossfeed": "light"}, ["crossfeed=strength=0.2:range=0.5"]),
        ({"crossfeed": "strong"}, ["crossfeed=strength=0.5:range=0.5"]),
        ({"width": 0}, ["extrastereo=m=0"]),
        ({"width": 150}, ["extrastereo=m=1.5"]),
        ({"swap": True}, ["pan=stereo|c0=c1|c1=c0"]),
        ({"vocal_reduction": True}, ["stereotools=mlev=0.015625"]),
    ],
)
def test_each_effect_compiles_to_its_filter(effects: dict, expected: list[str]) -> None:
    assert _chain(**effects) == expected


def test_the_bass_enhancer_and_voice_clarity_lift_enough_to_bring_the_limiter() -> None:
    assert _chain(bass="light") == ["bass=g=4:f=100", LIMITER]
    assert _chain(bass="strong") == ["bass=g=8:f=100", LIMITER]
    assert _chain(voice_clarity=True) == [*fx.VOICE_CLARITY_FILTERS, LIMITER]


def test_night_mode_is_strong_compression_and_the_limiter() -> None:
    assert _chain(night_mode=True) == [*fx.NIGHT_MODE_FILTERS, LIMITER]
    # Night mode takes the compressor's place rather than stacking on it.
    assert _chain(night_mode=True, compressor="light") == [*fx.NIGHT_MODE_FILTERS, LIMITER]


def test_pitch_moves_the_pitch_and_keeps_the_speed() -> None:
    up = _chain(pitch=12 // 2)
    assert up == [
        "aresample=48000",
        "asetrate=48000*1.414214",
        "aresample=48000",
        "atempo=0.707107",
    ]
    down = _chain(pitch=-1)
    assert down[1] == "asetrate=48000*0.943874" and down[3] == "atempo=1.059463"
    assert _chain(pitch=0) == []
    assert SoundEffects(pitch=9).pitch == 6 and SoundEffects(pitch=-9).pitch == -6


# -- the order of the chain ----------------------------------------------------------


def test_the_chain_runs_in_the_order_the_spec_gives() -> None:
    settings = DspSettings(
        equalizer=Equalizer(gains=(1, 0, 0, 0, 0, 0, 0, 0, 0, 0)),
        boost_db=3,
        balance=-50,
        effects=SoundEffects(
            loudness="measure",
            low_cut="light",
            noise="light",
            bass="light",
            voice_clarity=True,
            deesser="light",
            compressor="light",
            pitch=1,
            width=120,
            crossfeed="light",
            swap=True,
            vocal_reduction=True,
        ),
    )
    chain = build_audio_filters(settings)

    def at(prefix: str) -> int:
        return next(i for i, step in enumerate(chain) if step.startswith(prefix))

    order = [
        at("loudnorm"),
        at("highpass=f=60"),
        at("afftdn"),
        at("equalizer=f=31"),
        at("bass="),
        at("equalizer=f=3000"),  # voice clarity's presence lift
        at("deesser"),
        at("acompressor=threshold=-24dB:ratio=2:attack=20"),
        at("asetrate"),
        at("extrastereo"),
        at("crossfeed"),
        at("pan=stereo|c0=c1"),
        at("stereotools"),
        at("pan=stereo|c0=1*c0"),  # balance, 50 percent left
        at("volume=3dB"),
    ]
    assert order == sorted(order)
    assert chain[-1] == LIMITER  # always last


def test_a_default_setting_changes_nothing() -> None:
    assert build_audio_filters(DspSettings()) == []
    assert SoundEffects() == SoundEffects.from_dict(SoundEffects().to_dict())


# -- the automatic limiter -------------------------------------------------------------


@pytest.mark.parametrize(
    ("boost", "band", "on"),
    [
        (0, 0, False),
        (2, 0, False),
        (3, 0, True),
        (0, 2, False),
        (0, 3, True),
        (2, 1, True),
        (0, -9, False),
    ],
)
def test_the_limiter_turns_on_when_the_gain_can_clip(boost: float, band: float, on: bool) -> None:
    settings = DspSettings(equalizer=Equalizer(gains=(band,) + (0,) * 9), boost_db=boost)
    assert (build_audio_filters(settings)[-1:] == [LIMITER]) is on
    assert fx.LIMITER_THRESHOLD_DB == 3.0


# -- Effects off -----------------------------------------------------------------------


def test_effects_off_sets_everything_aside_but_balance_and_mono() -> None:
    effects = SoundEffects(night_mode=True, pitch=2, low_cut="strong", bypass=True)
    settings = DspSettings(
        equalizer=Equalizer.preset("bass"), boost_db=6, normalize=True, mono=True, effects=effects
    )
    chain = build_audio_filters(settings)
    assert len(chain) == 1 and chain[0].startswith("pan=stereo")
    assert build_audio_filters(DspSettings(effects=effects)) == []
    assert effects_in_order(settings) == []
    # The settings are kept: only the comparison is not saved.
    assert "bypass" not in effects.to_dict()
    assert SoundEffects.from_dict(effects.to_dict()).pitch == 2


# -- even loudness ----------------------------------------------------------------------


def test_replaygain_is_the_engine_option_and_an_untagged_file_is_measured() -> None:
    track = SoundEffects(loudness="track")
    assert fx.replaygain_option(track, has_tags=True) == "track"
    assert fx.replaygain_option(SoundEffects(loudness="album"), has_tags=True) == "album"
    assert fx.replaygain_option(track, has_tags=False) == "no"
    assert fx.replaygain_option(SoundEffects(loudness="measure")) == "no"
    assert fx.replaygain_option(SoundEffects(loudness="track", bypass=True)) == "no"
    with_tags = build_audio_filters(DspSettings(effects=track), has_replaygain_tags=True)
    without = build_audio_filters(DspSettings(effects=track), has_replaygain_tags=False)
    assert with_tags == []
    assert without[0].startswith("loudnorm=")


def test_replaygain_tags_are_found_in_any_spelling(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import sys
    from types import SimpleNamespace

    from quill.core.media.audio_facts import has_replaygain_tags

    mutagen = SimpleNamespace(File=None)
    monkeypatch.setitem(sys.modules, "mutagen", mutagen)

    class _Media:
        def __init__(self, tags: list[object]) -> None:
            self.tags = tags

    song = tmp_path / "song.mp3"
    song.write_bytes(b"")
    monkeypatch.setattr(mutagen, "File", lambda _p: _Media(["TXXX:REPLAYGAIN_TRACK_GAIN"]))
    assert has_replaygain_tags(song)
    monkeypatch.setattr(mutagen, "File", lambda _p: _Media([("replaygain_album_gain", "-3 dB")]))
    assert has_replaygain_tags(song)
    monkeypatch.setattr(mutagen, "File", lambda _p: _Media(["TIT2"]))
    assert not has_replaygain_tags(song)
    assert not has_replaygain_tags("https://example.com/a.mp3")
    assert not has_replaygain_tags(None)


# -- the words ---------------------------------------------------------------------------


def test_every_step_is_said_in_words() -> None:
    assert [fx.step_words(s) for s in fx.COMPRESSOR_STEPS] == ["Off", "Light", "Medium", "Strong"]
    assert fx.pitch_words(0) == "normal"
    assert fx.pitch_words(2) == "up 2 semitones"
    assert fx.pitch_words(-1) == "down 1 semitone"
    assert fx.width_words(0) == "mono"
    assert fx.width_words(100) == "as recorded"
    assert fx.width_words(150) == "150 percent"
    assert fx.LOUDNESS_WORDS["album"] == "ReplayGain, album"


def test_the_summary_names_every_effect_in_the_order_applied() -> None:
    settings = DspSettings(
        equalizer=Equalizer.preset("bass"),
        skip_silence=True,
        effects=SoundEffects(
            loudness="track", low_cut="light", night_mode=True, pitch=-2, swap=True
        ),
    )
    assert effects_in_order(settings) == [
        "Skip silence",
        "Even loudness, ReplayGain, track",
        "Low-cut light",
        "Equalizer",
        "Night mode",
        "Pitch down 2 semitones",
        "Left and right swapped",
        "Limiter",
    ]


def test_the_advanced_page_has_the_numbers_for_every_word() -> None:
    text = "\n".join(fx.advanced_lines())
    for chain in fx.STEP_FILTERS.values():
        for steps in chain.values():
            for step in steps:
                assert step in text
    assert fx.LIMITER_FILTER in text and fx.VOCAL_REDUCTION_FILTER in text


def test_the_chain_goes_to_libmpv_as_one_lavfi_graph() -> None:
    assert lavfi_chain([]) == ""
    assert lavfi_chain(["pan=stereo|c0=c1|c1=c0", "volume=3dB"]) == (
        "lavfi=[pan=stereo|c0=c1|c1=c0,volume=3dB]"
    )


def test_unknown_saved_values_fall_back_rather_than_fail() -> None:
    odd = SoundEffects.from_dict({"compressor": "huge", "width": 999, "nonsense": 1})
    assert odd.compressor == "off" and odd.width == 200
    assert SoundEffects.from_dict("not a dict") == SoundEffects()


# -- remembered per item, and presets ----------------------------------------------------


def test_item_scopes_name_the_book_the_folder_and_the_show(tmp_path: Path) -> None:
    book = tmp_path / "Books" / "Dune.m4b"
    scopes = item_scopes(str(book), str(book))
    assert [scope for scope, _key in scopes] == ["book", "folder"]
    assert scopes[1][1].endswith(str(tmp_path / "Books").casefold())
    show = item_scopes("https://example.com/feeds/show/episode-1.mp3")
    assert show == [("show", "show:https://example.com/feeds/show")]
    assert item_scopes("librivox:123") == [("book", "librivox:123")]
    assert item_scopes("") == []


def test_a_remembered_setup_loads_and_the_book_beats_the_folder(tmp_path: Path) -> None:
    memory = SoundMemory(tmp_path / "player_sound.json")
    book = tmp_path / "Books" / "Dune.m4b"
    scopes = item_scopes(str(book), str(book))
    folder_setup = SoundSetup(effects=SoundEffects(night_mode=True))
    book_setup = SoundSetup(boost_db=3.0, effects=SoundEffects(pitch=-2, bypass=True))
    memory.remember(scopes[1][1], folder_setup)
    assert memory.remembered(scopes)[0] == "folder"  # type: ignore[index]
    memory.remember(scopes[0][1], book_setup)
    again = SoundMemory(tmp_path / "player_sound.json")  # read back from the file
    scope, _key, setup = again.remembered(scopes)  # type: ignore[misc]
    assert scope == "book" and setup.boost_db == 3.0 and setup.effects.pitch == -2
    assert setup.effects.bypass is False  # a comparison is never remembered
    assert again.forget(scopes[0][1])
    assert again.remembered(scopes)[0] == "folder"  # type: ignore[index]
    assert not again.forget(scopes[0][1])


def test_presets_save_load_and_delete_by_name(tmp_path: Path) -> None:
    memory = SoundMemory(tmp_path / "player_sound.json")
    setup = SoundSetup(
        gains=(3.0,) * 10, preset="bass", normalize=True, effects=SoundEffects(compressor="medium")
    )
    memory.save_preset("Late Audiobook", setup)
    memory.save_preset("alpha", SoundSetup())
    reread = SoundMemory(tmp_path / "player_sound.json")
    assert reread.preset_names() == ["alpha", "Late Audiobook"]
    loaded = reread.preset("Late Audiobook")
    assert loaded == setup
    assert reread.delete_preset("alpha") and reread.preset_names() == ["Late Audiobook"]
    assert reread.preset("missing") is None


def test_a_damaged_memory_file_is_an_empty_memory(tmp_path: Path) -> None:
    path = tmp_path / "player_sound.json"
    path.write_text("{not json", encoding="utf-8")
    memory = SoundMemory(path)
    assert memory.preset_names() == [] and memory.remembered([("book", "x")]) is None
    assert SoundSetup.from_dict({"gains": ["x"]}) is None
