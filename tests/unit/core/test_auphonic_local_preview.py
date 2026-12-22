"""Local preview never contacts the provider or changes source audio."""

import pytest

from quill.core.audio.ffmpeg_live import LiveResult
from quill.core.audio.multitrack_mix import LocalMixError
from quill.core.audio.multitrack_preview import preview_command, render_selection
from quill.core.publish.auphonic_tracks import TrackPlan, TrackSettings


def test_solo_pan_gain_and_offset_omission(tmp_path):
    source = tmp_path / "one.wav"
    plan = TrackPlan("Host", TrackSettings(pan="L100", gain=-3, offset_seconds=10))
    args, notes = preview_command("ffmpeg", [source], [plan], tmp_path / "preview.wav")
    graph = args[args.index("-filter_complex") + 1]
    assert "pan=stereo|c0=1*c0|c1=0*c0" in graph
    assert "volume=-3dB" in graph
    assert "adelay" not in graph and "amix" not in graph
    assert args.count("-t") == 2 and "15" in args


def test_selected_tracks_only_and_cancel_cleanup(tmp_path):
    sources = [tmp_path / "guest.wav", tmp_path / "host.wav"]
    plans = [TrackPlan("Guest"), TrackPlan("Host")]
    output = tmp_path / "preview.wav"
    seen = []

    def run(args, **kwargs):
        seen.extend(args)
        output.write_bytes(b"unfinished")
        return LiveResult(-1, "", cancelled=True)

    with pytest.raises(LocalMixError, match="stopped"):
        render_selection("ffmpeg", sources, plans, output, cancel=None, run=run)
    assert not output.exists()
    assert str(sources[0]) in seen and str(sources[1]) in seen
    assert "amix=inputs=2" in " ".join(seen)


def test_empty_preview_is_refused(tmp_path):
    with pytest.raises(LocalMixError, match="at least one"):
        preview_command("ffmpeg", [], [], tmp_path / "preview.wav")


def test_actual_local_render_has_one_silent_channel_and_source_unchanged(tmp_path):
    import shutil
    import struct
    import wave

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg unavailable")
    source = tmp_path / "mono.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(48000)
        audio.writeframes(struct.pack("<h", 10000) * 4800)
    original = source.read_bytes()
    out = tmp_path / "preview.wav"
    render_selection(
        ffmpeg, [source], [TrackPlan("Host", TrackSettings(pan="L100"))], out, cancel=None
    )
    with wave.open(str(out), "rb") as audio:
        assert audio.getnchannels() == 2
        frames = list(struct.iter_unpack("<hh", audio.readframes(audio.getnframes())))
        assert max(abs(left) for left, _ in frames) > 500
        assert max(abs(right) for _, right in frames) == 0
    assert source.read_bytes() == original
