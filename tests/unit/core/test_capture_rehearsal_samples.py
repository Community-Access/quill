"""Offline checks for Capture's rehearsal material without opening an audio device."""

from __future__ import annotations

import struct

import pytest

from quill.core.capture_rehearsal_samples import SAMPLE_CHOICES, SAMPLE_RATE, SampleLoop


def _mono(block: bytes) -> list[int]:
    frames = list(struct.iter_unpack("<hh", block))
    assert all(left == right for left, right in frames)
    return [(left + right) // 2 for left, right in frames]


def test_sample_menu_excludes_the_separate_test_chime() -> None:
    assert SAMPLE_CHOICES == (("music", "Music sample"), ("speech", "Speech sample"))
    assert SAMPLE_RATE == 48_000
    with pytest.raises(ValueError):
        SampleLoop("microphone")


@pytest.mark.parametrize("kind", ["music", "speech", "test"])
def test_monitor_material_has_headroom_and_consistent_stereo_frames(kind: str) -> None:
    source = SampleLoop(kind)
    peak = 0
    for offset in range(0, source.frames, SAMPLE_RATE):
        block = source.render(offset, min(SAMPLE_RATE, source.frames - offset), loop=True)
        assert len(block) == 4 * min(SAMPLE_RATE, source.frames - offset)
        peak = max(peak, max(map(abs, _mono(block))))
    assert 3000 <= peak <= 8191


@pytest.mark.parametrize("kind", ["music", "speech", "test"])
def test_play_once_fades_out_and_pads_without_restarting(kind: str) -> None:
    source = SampleLoop(kind)
    tail = source.render(source.frames - 960, 1200, loop=False)
    assert tail[-241 * 4 :] == bytes(241 * 4)
    assert tail == source.render(source.frames - 960, 703, loop=False) + source.render(
        source.frames - 257, 497, loop=False
    )
    assert source.render(source.frames + 1, 128, loop=False) == bytes(128 * 4)
    assert source.render(0, 0) == b""
    with pytest.raises(ValueError):
        source.render(-1, 1)
    with pytest.raises(ValueError):
        source.render(0, -1)


def test_music_retains_audible_tail_across_ten_seams_in_stereo_and_mono() -> None:
    music = SampleLoop("music")
    assert music.frames == SAMPLE_RATE * 24
    for cycle in range(1, 11):
        seam = music.frames * cycle
        block = music.render(seam - 480, 960)
        assert block == music.render(music.frames - 480, 480) + music.render(0, 480)
        mono = _mono(block)
        assert min(max(map(abs, half)) for half in (mono[:480], mono[480:])) > 100
        assert abs(mono[480] - mono[479]) < 350
    assert music.render(0, 480) != music.render(3 * SAMPLE_RATE, 480)
    ending = _mono(music.render(music.frames - 480, 480, loop=False))
    continuous = _mono(music.render(music.frames - 480, 480))
    assert ending == [round(value * (479 - i) / 480) for i, value in enumerate(continuous)]


def test_speech_has_a_quiet_seam_and_does_not_drift_over_repeated_blocks() -> None:
    speech = SampleLoop("speech")
    assert SAMPLE_RATE * 2 < speech.frames < SAMPLE_RATE * 5
    assert speech.render(speech.frames - 480, 960) == bytes(960 * 4)
    phrase = speech.render(0, speech.frames)
    assert speech.render(0, speech.frames * 10 + 256) == phrase * 10 + phrase[: 256 * 4]
    assert max(map(abs, _mono(phrase[: len(phrase) // 2]))) > 500
    assert max(map(abs, _mono(phrase[len(phrase) // 2 :]))) > 500


def test_short_positioning_chime_has_two_rising_notes() -> None:
    chime = SampleLoop("test")
    assert SAMPLE_RATE < chime.frames < 2 * SAMPLE_RATE

    def pitch(start: int) -> int:
        samples = _mono(chime.render(start, SAMPLE_RATE // 5))
        return 5 * sum(left <= 0 < right for left, right in zip(samples, samples[1:], strict=False))

    assert 430 <= pitch(1200) <= 450
    assert 650 <= pitch(SAMPLE_RATE // 2) <= 670
