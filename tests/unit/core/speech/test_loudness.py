"""Tests for ACX loudness measurement/parsing and the loudnorm filter (§1.5)."""

from __future__ import annotations

from quill.core.speech.loudness import (
    ACX_PEAK_MAX,
    ACX_RMS_MAX,
    ACX_RMS_MIN,
    LoudnessStats,
    build_volumedetect_command,
    loudnorm_filter,
    parse_volumedetect,
)

_SAMPLE = """
[Parsed_volumedetect_0 @ 0x55] n_samples: 123456
[Parsed_volumedetect_0 @ 0x55] mean_volume: -20.4 dB
[Parsed_volumedetect_0 @ 0x55] max_volume: -3.6 dB
[Parsed_volumedetect_0 @ 0x55] histogram_0db: 1
"""


def test_parse_volumedetect_reads_mean_and_peak() -> None:
    stats = parse_volumedetect(_SAMPLE)
    assert stats is not None
    assert stats.mean_db == -20.4
    assert stats.max_db == -3.6
    assert stats.acx_compliant  # -20.4 in [-23,-18], -3.6 <= -3


def test_parse_volumedetect_none_when_absent() -> None:
    assert parse_volumedetect("no volume data here") is None


def test_loudness_stats_flags_out_of_range() -> None:
    # Too loud: RMS above the -18 ceiling and peak above -3.
    loud = LoudnessStats(mean_db=-12.0, max_db=-1.0)
    assert not loud.rms_ok and not loud.peak_ok and not loud.acx_compliant
    assert "exceeds" in loud.summary() and "Normalize to ACX" in loud.summary()

    # In range.
    ok = LoudnessStats(mean_db=ACX_RMS_MIN + 1.0, max_db=ACX_PEAK_MAX - 1.0)
    assert ok.acx_compliant and "within acx" in ok.summary().lower()

    # Edge values are inclusive.
    edge = LoudnessStats(mean_db=ACX_RMS_MAX, max_db=ACX_PEAK_MAX)
    assert edge.acx_compliant


def test_volumedetect_command_shape() -> None:
    from pathlib import Path

    cmd = build_volumedetect_command("ffmpeg", Path("book.m4b"))
    assert cmd[0] == "ffmpeg"
    assert "volumedetect" in cmd
    assert cmd[-2:] == ["-f", "null"] or cmd[-1] == "-"
    assert "book.m4b" in cmd


def test_parse_loudnorm_json_reads_measured_values() -> None:
    from quill.core.speech.loudness import parse_loudnorm_json

    stderr = """
    [Parsed_loudnorm_0 @ 0x55]
    {
        "input_i" : "-27.61",
        "input_tp" : "-9.30",
        "input_lra" : "5.20",
        "input_thresh" : "-37.85",
        "output_i" : "-20.10",
        "target_offset" : "0.10"
    }
    """
    measured = parse_loudnorm_json(stderr)
    assert measured is not None
    assert measured["input_i"] == "-27.61" and measured["target_offset"] == "0.10"
    assert parse_loudnorm_json("no json here") is None


def test_two_pass_apply_command_seeds_measured_values() -> None:
    from pathlib import Path

    from quill.core.speech.loudness import build_loudnorm_apply_command

    measured = {
        "input_i": "-27.6",
        "input_tp": "-9.3",
        "input_lra": "5.2",
        "input_thresh": "-37.8",
        "target_offset": "0.1",
    }
    cmd = build_loudnorm_apply_command("ffmpeg", Path("a.wav"), Path("b.wav"), measured)
    flt = cmd[cmd.index("-af") + 1]
    assert "measured_I=-27.6" in flt and "measured_TP=-9.3" in flt
    assert "offset=0.1" in flt and "linear=true" in flt
    assert cmd[cmd.index("-c:a") + 1] == "pcm_s16le"  # WAV out (duration preserved)


def test_loudnorm_filter_targets_acx_window() -> None:
    flt = loudnorm_filter()
    assert flt.startswith("loudnorm=")
    # Target RMS sits inside the ACX window and true-peak under the ceiling.
    assert "I=-20.0" in flt
    assert "TP=-3.1" in flt
    assert ACX_RMS_MIN < -20.0 < ACX_RMS_MAX


def _write_wav(path, rate: int) -> None:
    import wave

    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * rate)


def test_wav_sample_rate_reads_header_and_tolerates_junk(tmp_path) -> None:
    from quill.core.speech.loudness import wav_sample_rate

    good = tmp_path / "a.wav"
    _write_wav(good, 22050)
    assert wav_sample_rate(good) == 22050
    junk = tmp_path / "b.wav"
    junk.write_bytes(b"not a wav")
    assert wav_sample_rate(junk) is None
    assert wav_sample_rate(tmp_path / "missing.wav") is None


def test_normalize_pins_output_to_source_rate_and_survives_timeout(tmp_path, monkeypatch) -> None:
    """loudnorm hands on 192 kHz unless -ar pins it; a timeout returns False, never raises."""
    import subprocess
    from types import SimpleNamespace

    from quill.core.speech import ffmpeg as ffmpeg_mod
    from quill.core.speech import loudness
    from quill.stability import safe_subprocess

    src = tmp_path / "in.wav"
    _write_wav(src, 22050)
    monkeypatch.setattr(ffmpeg_mod, "find_ffmpeg", lambda: "ffmpeg")
    seen: list[list[str]] = []

    def fake_run(args, timeout_seconds=0.0, **_kw):
        seen.append(list(args))
        if "-y" in args:
            open(args[-1], "wb").write(b"RIFFxxxx")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", fake_run)
    assert loudness.normalize_wav_loudness(src) is True
    apply_args = seen[-1]
    assert apply_args[apply_args.index("-ar") + 1] == "22050"
    assert apply_args.index("-ar") == len(apply_args) - 3  # before the output path

    def timing_out(args, timeout_seconds=0.0, **_kw):
        raise subprocess.TimeoutExpired(args, timeout_seconds)

    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", timing_out)
    assert loudness.normalize_wav_loudness(src) is False
