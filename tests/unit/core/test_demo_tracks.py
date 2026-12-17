"""One mixed track, separate tracks, or both (Capture and Studio, for multitrack editing)."""

from __future__ import annotations

import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.demo_recording import SoundSource
from quill.core.demo_tracks import assign_tracks, track_file_name, tracks_wanted


def src(source_id, label, track=0, kind="application"):
    return SoundSource(kind, label, source_id, True, track=track)


def test_numbered_sources_share_and_the_rest_get_their_own():
    mic = src("microphone", "Microphone", track=1, kind="microphone")
    music, browser, game = src("a", "Music", 2), src("b", "Browser", 2), src("c", "Game")
    tracks = assign_tracks([music, mic, game, browser])
    assert [(n, [s.label for s in group]) for n, group in tracks] == [
        (1, ["Microphone"]),
        (2, ["Music", "Browser"]),
        (3, ["Game"]),
    ]


def test_names_and_modes():
    music, browser = src("a", "Music"), src("b", "Browser")
    assert track_file_name(Path("C:/r/Talk.m4a"), 2, [music, browser]) == (
        "Talk - Track 2 - Music and Browser.wav"
    )
    assert not tracks_wanted("mix")
    assert tracks_wanted("separate") and tracks_wanted("both")
    assert tracks_wanted("mix", keep_stems=True)  # Studio's Keep stems is "both"


def _wav(path: Path, seconds: float, value: int = 2000) -> Path:
    frames = int(48_000 * seconds)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(48_000)
        out.writeframes((value.to_bytes(2, "little", signed=True) * 2) * frames)
    return path


def _seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


@pytest.mark.parametrize("mode", ["both", "separate"])
def test_tracks_are_aligned_and_as_long_as_the_recording(tmp_path, mode):
    from quill.core.demo_recording_ffmpeg import AudioInput
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.platform.windows import screen_recorder_finish as finish

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        pytest.skip("needs FFmpeg")
    one, two = tmp_path / "seg1", tmp_path / "seg2"
    one.mkdir()
    two.mkdir()
    # Segment 1: microphone 2 s, music stops after 1 s. Segment 2: microphone only.
    pieces = [
        (
            one,
            2.0,
            {
                "microphone": AudioInput(_wav(one / "microphone.wav", 2.0), 0.0, 0.0, 1.0),
                "a": AudioInput(_wav(one / "a.wav", 1.0), 0.0, 0.0, 1.0),
            },
        ),
        (two, 1.5, {"microphone": AudioInput(_wav(two / "microphone.wav", 1.5), 0.0, 0.0, 1.0)}),
    ]
    labels = {
        "microphone": src("microphone", "Microphone", 1, "microphone"),
        "a": src("a", "Music", 2),
    }
    final = tmp_path / "Talk.wav"
    final.write_bytes(b"mixed")
    plan = SimpleNamespace(tracks=mode, has_picture=False)
    result = SimpleNamespace(sentence="Saved.", path=str(final))
    finish._separate_tracks(ffmpeg, tmp_path, final, plan, pieces, labels, result)
    tracks = sorted(tmp_path.glob("Talk - Track *.wav"))
    assert [t.name for t in tracks] == [
        "Talk - Track 1 - Microphone.wav",
        "Talk - Track 2 - Music.wav",
    ]
    for track in tracks:
        assert _seconds(track) == pytest.approx(3.5, abs=0.01)  # every one lines up
    if mode == "both":
        assert final.exists() and result.sentence == "Saved. 2 separate tracks are saved beside it."
    else:
        assert not final.exists() and result.path == str(tracks[0])
        assert "in its place" in result.sentence


def test_a_picture_keeps_its_mixed_sound_with_separate_tracks(tmp_path, monkeypatch):
    from quill.platform.windows import screen_recorder_finish as finish

    monkeypatch.setattr(finish, "_run", lambda command, _t: _fake_run(command))
    final = tmp_path / "Talk.mp4"
    final.write_bytes(b"video")
    folder = tmp_path / "seg"
    folder.mkdir()
    pieces = [(folder, 1.0, {})]
    labels = {"a": src("a", "Music")}
    plan = SimpleNamespace(tracks="separate", has_picture=True)
    result = SimpleNamespace(sentence="Saved.", path=str(final))
    finish._separate_tracks("ffmpeg", tmp_path, final, plan, pieces, labels, result)
    assert final.exists() and result.path == str(final)


def test_a_failed_track_keeps_the_mixed_recording(tmp_path, monkeypatch):
    from quill.platform.windows import screen_recorder_finish as finish

    monkeypatch.setattr(finish, "_run", lambda *_a: SimpleNamespace(returncode=1, stderr=""))
    final = tmp_path / "Talk.wav"
    final.write_bytes(b"mixed")
    folder = tmp_path / "seg"
    folder.mkdir()
    plan = SimpleNamespace(tracks="separate", has_picture=False)
    result = SimpleNamespace(sentence="Saved.", path=str(final))
    finish._separate_tracks(
        "ffmpeg", tmp_path, final, plan, [(folder, 1.0, {})], {"a": src("a", "Music")}, result
    )
    assert final.exists()
    assert result.sentence == "Saved. Track 1 could not be made. The mixed recording is kept."


def _fake_run(command):
    Path(command[-1]).write_bytes(b"RIFF")
    return SimpleNamespace(returncode=0, stderr="")


def test_grouped_audio_uses_only_assigned_sources_at_their_offsets(tmp_path):
    """Two non-overlapping pulses share track one. The negative pulse stays on two."""
    from quill.core.demo_recording_ffmpeg import AudioInput
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.platform.windows import screen_recorder_finish as finish

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        pytest.skip("needs FFmpeg")
    labels = {"a": src("a", "A", 1), "b": src("b", "B", 1), "c": src("c", "C", 2)}
    inputs = {
        "a": AudioInput(_wav(tmp_path / "a.wav", 0.15), 0, 0.10),
        "b": AudioInput(_wav(tmp_path / "b.wav", 0.15), -6, 0.60),
        "c": AudioInput(_wav(tmp_path / "c.wav", 0.15, -2000), 0, 0.35),
    }
    final = tmp_path / "Test.wav"
    result = SimpleNamespace(sentence="Saved.", path=str(final))
    finish._separate_tracks(
        ffmpeg,
        tmp_path,
        final,
        SimpleNamespace(tracks="both", has_picture=False),
        [(tmp_path, 1.0, inputs)],
        labels,
        result,
    )

    def samples(track):
        with wave.open(str(next(tmp_path.glob(f"Test - Track {track} - *.wav"))), "rb") as wav:
            values = []
            for ms in (50, 175, 425, 675, 900):
                wav.setpos(48 * ms)
                values.append(int.from_bytes(wav.readframes(1)[:2], "little", signed=True))
            return values

    first = samples(1)
    second = samples(2)
    assert first[0] == first[2] == first[4] == 0
    assert first[1] > 1500
    assert first[3] == pytest.approx(first[1] / 2, abs=10)
    assert second[0] == second[1] == second[3] == second[4] == 0
    assert second[2] < -1500
