"""Per-source effects in Capture reach the recorder, the rehearsal mix and the saved mix.

The effects are QUILL's existing chains (MicProcessing live, the Converter's
FFmpeg filters when saved); these tests pin that each source's chain is its
own, runs where the sound for that source is, and never touches another.
"""

from __future__ import annotations

import importlib.util
import struct
from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.capture_mix_rows import MixEntry, row_text, track_items
from quill.core.capture_source_effects import (
    SourceEffects,
    dump_effects,
    effects_key,
    load_effects,
)
from quill.core.demo_recording import SoundSource
from quill.core.demo_recording_ffmpeg import AudioInput, _audio_chain
from quill.core.mic_processing import MicProcessing

needs_numpy = pytest.mark.skipif(
    importlib.util.find_spec("numpy") is None, reason="numpy is optional on non-audio CI jobs"
)
APP = SoundSource(
    "application",
    "Zoom",
    "app",
    True,
    process_id=33_444,
    process_name="zoom.exe",
    process_created=12.0,
)


def test_presets_split_into_a_live_half_and_a_saved_half():
    voice = replace(SourceEffects().with_compression("voice"), eq="voice", deesser=True)
    live = voice.dynamics()
    assert live is not None and live.compressor and (live.threshold_db, live.ratio) == (-18, 3)
    assert not live.high_pass and not live.limiter  # an app starts plain
    saved = voice.saved_filters()
    assert saved[0].startswith("deesser") and any("equalizer" in f for f in saved)
    assert SourceEffects().dynamics() is None and SourceEffects().saved_filters() == ()


def test_loudness_is_last_and_restores_the_recording_rate():
    filters = replace(SourceEffects(), loudness="broadcast", noise_reduction=True).saved_filters()
    assert filters[-2].startswith("loudnorm=I=-23") and filters[-1] == "aresample=48000"
    assert filters[0].startswith("afftdn")


def test_compression_names_and_custom_numbers():
    assert SourceEffects().compression == "off"
    assert SourceEffects().with_compression("strong").compression == "strong"
    custom = replace(SourceEffects().with_compression("gentle"), ratio=7.0)
    assert custom.compression == "custom" and custom.describe() == "Compression 7 to 1"


def test_the_microphone_keeps_its_own_sound_underneath():
    base = MicProcessing(gain_db=6.0, attack_ms=40.0)
    effects = SourceEffects.from_processing(base)
    assert effects.bass_cut and effects.limiter  # the microphone's defaults
    chosen = replace(effects, gate=True).dynamics(base)
    assert chosen.gain_db == 6.0 and chosen.gate and chosen.attack_ms == 40.0


def test_saved_effects_round_trip_and_reject_damage():
    book = {
        "app:zoom.exe": SourceEffects().with_compression("voice"),
        "reader:jaws": SourceEffects(),
    }
    data = dump_effects(book)
    assert list(data["sources"]) == ["app:zoom.exe"]  # nothing to keep for a plain source
    assert load_effects(data) == {"app:zoom.exe": book["app:zoom.exe"]}
    damaged = {"version": 1, "sources": {"app:x": {"eq": "loud", "ratio": "3", "gate": 1}}}
    assert load_effects(damaged) == {"app:x": SourceEffects()}
    assert load_effects({"version": 9}) == {} and load_effects([]) == {}
    assert SourceEffects.from_dict({"ratio": 99.0}).ratio == 20.0  # clamped to the compressor's


def test_a_source_is_remembered_by_what_it_is():
    assert effects_key("microphone", "Yeti") == "microphone"
    assert effects_key("screen_reader", "JAWS") == "reader:jaws"
    assert effects_key("application", "Zoom Meeting", "Zoom.exe") == "app:zoom.exe"


def test_the_saved_mix_runs_each_sources_filters_before_its_level():
    chain = _audio_chain(
        0, AudioInput(Path("a.wav"), -6.0, 0.0, filters=("deesser=i=0.4", "loudnorm=I=-16"))
    )
    assert chain.index("deesser") < chain.index("loudnorm") < chain.index("volume=-6.0dB")
    plain = _audio_chain(1, AudioInput(Path("b.wav"), 0.0, 0.0))
    assert "deesser" not in plain and "loudnorm" not in plain


def test_a_saved_plan_keeps_each_sources_filters():
    from quill.core.demo_recording_session import _source_from_dict

    row = {"kind": "application", "label": "Zoom", "source_id": "app", "filters": ["afftdn"]}
    assert _source_from_dict(row).filters == ("afftdn",)
    assert _source_from_dict({**row, "filters": "bad"}).filters == ()


def test_build_plan_carries_the_microphone_filters():
    import os

    from quill.core.quick_capture import QuickCaptureRequest, build_plan

    request = QuickCaptureRequest(
        "audio",
        Path("unused"),
        microphone=True,
        microphone_device="Mic",
        microphone_endpoint="e",
        microphone_filters=("deesser=i=0.4",),
        application_audio=(replace(APP, filters=("afftdn",), processing=MicProcessing()),),
    )
    plan = build_plan(request, recorder_pid=os.getpid())
    by_id = {s.source_id: s for s in plan.sources}
    assert by_id["microphone"].filters == ("deesser=i=0.4",)
    assert by_id["app"].filters == ("afftdn",) and by_id["app"].processing == MicProcessing()


# -- rows -----------------------------------------------------------------------------


def test_row_text_and_the_track_choice():
    jaws = MixEntry("r", "JAWS", "screen_reader", 80, 0, 2)
    zoom = MixEntry("z", "Zoom", "application", 100, -20, 2, SourceEffects(gate=True))
    assert row_text(jaws, "both") == "JAWS, screen reader, level 80 percent, center, Track 2"
    assert row_text(zoom, "mix") == "Zoom, level 100 percent, 20 percent left, Mixed track, Gate"
    items = track_items(jaws, [jaws, zoom], "mix")
    assert items[0] == (0, "Mixed track") and items[2] == (2, "Track 2, shared with Zoom")
    separate = track_items(jaws, [jaws], "separate")
    assert separate[0] == (0, "Mixed track only, no track files")
    assert separate[1] == (1, "Track 1, own track")


# -- live chains ---------------------------------------------------------------------


class _Stream:
    channels = 2

    def __init__(self, written):
        self.written = written

    def write(self, payload, _captured_at):
        self.written.append(payload)


@needs_numpy
def test_live_effects_run_on_an_app_as_its_sound_arrives(tmp_path):
    from quill.platform.windows import demo_audio

    loud = struct.pack("<hh", 30_000, -30_000) * 4_800
    compressed = replace(APP, processing=SourceEffects().with_compression("strong").dynamics())
    for source, changed in ((APP, False), (compressed, True)):
        capture = demo_audio.LoopbackSource(source, lambda *_: None, studio_pid=1)
        written = []
        capture.stream = _Stream(written)
        for _ in range(10):
            capture._sink(loud, 0.0)
        assert (written[-1] != loud) is changed


@needs_numpy
def test_the_rehearsal_mix_runs_each_sources_effects_and_only_its_own():
    from quill.platform.windows.capture_monitor_mix import BLOCK, HeadphoneMix

    block = {"app": struct.pack("<hh", 20_000, 20_000) * BLOCK}
    limited = replace(APP, processing=MicProcessing(high_pass=False, ceiling_db=-12.0))
    plain_mix, limited_mix = HeadphoneMix(), HeadphoneMix()
    for _ in range(5):
        plain = plain_mix.render((APP,), block, BLOCK, volume=100, mono=False)
        quieter = limited_mix.render((limited,), block, BLOCK, volume=100, mono=False)
    peak = lambda pcm: max(abs(v) for v in struct.unpack(f"<{len(pcm) // 2}h", pcm))  # noqa: E731
    assert peak(quieter) < peak(plain) * 0.6


def test_effects_and_level_are_adjustable_while_rehearsing_but_identity_is_not():
    from quill.platform.windows.capture_monitor import _Settings

    before = _Settings((APP,), False, 50)
    after = _Settings((replace(APP, processing=MicProcessing(), filters=("x",)),), False, 50)
    assert before.routes == after.routes
    moved = _Settings((replace(APP, process_id=1),), False, 50)
    assert moved.routes != before.routes
