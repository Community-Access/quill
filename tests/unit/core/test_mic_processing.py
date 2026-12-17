"""Microphone sound: the chain measured, and its settings loaded safely (drop.md G1)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quill.core.mic_processing import FIELDS, MicProcessing, MicProcessor, spoken_value

RATE = 48_000


def _tone(hz: float, amplitude: float, seconds: float = 1.0) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return amplitude * np.sin(2 * math.pi * hz * t)


def _run(settings: MicProcessing, signal: np.ndarray, block: int = 960) -> np.ndarray:
    """Through the chain in 20 ms blocks, as the microphone thread hands them over."""
    processor = MicProcessor(settings, RATE)
    return np.concatenate([
        processor.process(signal[i : i + block]) for i in range(0, signal.size, block)
    ])


def _rms_db(x: np.ndarray) -> float:
    return 20 * math.log10(math.sqrt(float((x**2).mean())) / 32768)


def _change_db(before: np.ndarray, after: np.ndarray) -> float:
    half = before.size // 2  # skip the filters settling
    return _rms_db(after[half:]) - _rms_db(before[half:])


def test_the_high_pass_takes_out_30_hertz_and_leaves_a_voice_alone():
    only_filter = MicProcessing(limiter=False)
    low, voice = _tone(30, 8000), _tone(1000, 8000)
    assert _change_db(low, _run(only_filter, low)) < -15
    assert abs(_change_db(voice, _run(only_filter, voice))) < 0.5


def test_gain_turns_the_microphone_up_and_down_by_its_decibels():
    voice = _tone(1000, 4000)
    for gain in (6.0, -6.0):
        settings = MicProcessing(gain_db=gain, high_pass=False, limiter=False)
        assert _change_db(voice, _run(settings, voice)) == pytest.approx(gain, abs=0.05)


def test_the_limiter_never_crosses_its_ceiling():
    settings = MicProcessing(high_pass=False, gain_db=12.0, ceiling_db=-6.0)
    shout = _tone(1000, 30000) + _tone(3100, 2000)
    out = _run(settings, shout)
    ceiling = 32768 * 10 ** (-6 / 20)
    assert np.abs(out).max() <= ceiling + 1e-6
    # ...and it is not just silence: it sits at the ceiling.
    assert np.abs(out).max() > ceiling * 0.95


def test_a_sudden_peak_is_held_with_no_added_delay():
    settings = MicProcessing(high_pass=False, ceiling_db=-1.0)
    signal = np.zeros(RATE // 2)
    signal[12_000:12_048] = 32000.0  # one millisecond of a cough at full scale
    out = _run(settings, signal)
    assert np.abs(out).max() <= 32768 * 10 ** (-1 / 20) + 1e-6
    assert np.argmax(np.abs(out)) >= 12_000  # nothing moved earlier or later
    assert out[12_000] != 0


def test_the_gate_turns_down_between_phrases_but_never_off():
    settings = MicProcessing(high_pass=False, limiter=False, gate=True, gate_reduction_db=15)
    breath = _tone(1000, 30)  # about -60 dBFS, under the -50 threshold
    out = _run(settings, breath)
    change = _change_db(breath, out)
    assert change == pytest.approx(-15, abs=0.5)
    assert np.abs(out[-4800:]).max() > 0  # turned down, not shut


def test_the_gate_opens_at_once_for_speech():
    settings = MicProcessing(high_pass=False, limiter=False, gate=True)
    speech = _tone(1000, 8000)  # far above the threshold
    assert abs(_change_db(speech, _run(settings, speech))) < 0.1


def test_the_compressor_evens_out_by_its_ratio():
    settings = MicProcessing(
        high_pass=False, limiter=False, compressor=True, threshold_db=-30, ratio=4
    )
    loud = _tone(1000, 32768 * 10 ** (-10 / 20) * math.sqrt(2))  # -10 dBFS RMS
    out = _run(settings, loud)
    # 20 dB over the threshold at 4 to 1 comes out 5 dB over it.
    assert _rms_db(out[-RATE // 4 :]) == pytest.approx(-25, abs=0.5)


def test_make_up_gain_is_added_after_compressing():
    base = MicProcessing(high_pass=False, limiter=False, compressor=True, threshold_db=-30)
    loud = _tone(1000, 10000)
    plain = _run(base, loud)
    lifted = _run(MicProcessing(**{**base.to_dict(), "makeup_db": 6.0}), loud)
    assert _change_db(plain, lifted) == pytest.approx(6, abs=0.2)


def test_settings_that_do_nothing_leave_the_sound_exactly_as_it_was():
    off = MicProcessing(high_pass=False, limiter=False)
    assert not off.does_anything
    voice = _tone(440, 5000, 0.1)
    assert np.array_equal(_run(off, voice), voice)


def test_defaults_are_the_safe_ones():
    settings = MicProcessing()
    assert settings.gain_db == 0 and settings.high_pass and settings.limiter
    assert settings.ceiling_db == -1.0 and not settings.gate and not settings.compressor


def test_saved_settings_load_clamped_and_a_damaged_value_loads_as_the_default():
    loaded = MicProcessing.from_dict({
        "gain_db": 99,
        "ratio": float("nan"),
        "gate": "yes",
        "limiter": False,
        "mystery": 1,
    })
    assert loaded.gain_db == 24.0  # clamped to the top of its range
    assert loaded.ratio == MicProcessing().ratio  # NaN is not +anything
    assert loaded.gate is False  # a string is not a switch
    assert loaded.limiter is False
    assert MicProcessing.from_dict(["not", "a", "dict"]) == MicProcessing()
    assert MicProcessing.from_dict(loaded.to_dict()) == loaded


def test_every_setting_has_a_row_and_reads_in_words():
    assert [spec.key for spec in FIELDS][0] == "gain_db"
    by_key = {spec.key: spec for spec in FIELDS}
    assert spoken_value(by_key["gain_db"], 6.0) == "+6 decibels"
    assert spoken_value(by_key["ceiling_db"], -1.0) == "-1 decibels"
    assert spoken_value(by_key["ratio"], 3.0) == "3 to 1"
    assert spoken_value(by_key["attack_ms"], 10.0) == "10 milliseconds"
    assert spoken_value(by_key["limiter"], True) == "On"


def test_with_value_clamps_one_setting():
    settings = MicProcessing().with_value("ceiling_db", 5).with_value("gate", 1)
    assert settings.ceiling_db == 0.0 and settings.gate is True
