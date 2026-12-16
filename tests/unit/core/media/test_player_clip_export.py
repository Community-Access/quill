"""Make Player clips on synthetic sources. No user files, UI or service calls."""

from __future__ import annotations

import json
import wave
from dataclasses import replace
from unittest.mock import Mock

import pytest

from quill.core.audio.sections import Section
from quill.core.media import player_clip_export as export
from quill.core.media.player_clip_probe import (
    ClipAudio,
    ClipCut,
    audio_info,
    choose_cut,
    inspect_cut,
)
from quill.core.media.player_clips import PlayerClips, PlayerMarks
from quill.core.speech.ffmpeg import find_ffmpeg, find_ffprobe
from quill.stability.safe_subprocess import run_subprocess_safely


def sample(folder, suffix, dual=False):
    tool = find_ffmpeg()
    if not tool or not find_ffprobe():
        pytest.skip("Synthetic clip fixtures need FFmpeg and FFprobe")
    path = folder / ("Example with spaces" + suffix)
    args = [tool, "-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=f=480:r=48000:d=4"]
    if dual:
        args += ["-f", "lavfi", "-i", "sine=f=510:r=44100:d=4", "-map", "0:a", "-map", "1:a"]
    codec = {
        ".flac": "flac",
        ".mp3": "libmp3lame",
        ".ogg": "libvorbis",
        ".opus": "libopus",
        ".wav": "pcm_s16le",
    }.get(suffix, "aac")
    args += ["-c:a", codec]
    if suffix == ".flac":
        args += ["-frame_size", "4608", "-sample_fmt", "s16"]
    if suffix not in (".wav", ".flac"):
        args += ["-b:a", "128000"]
    if suffix == ".m4b":
        args += ["-f", "ipod"]
    result = run_subprocess_safely([*args, str(path)], timeout_seconds=30)
    if result.returncode and "Unknown encoder" in result.stderr:
        pytest.skip(f"No {codec} encoder")
    assert not result.returncode, result.stderr
    return path


def marks(path, start=733, end=2233):
    state = PlayerMarks(path, 4000)
    state.mark("start", start)
    state.mark("end", end)
    return state


def hashes(path):
    args = [
        find_ffprobe(),
        "-v",
        "error",
        "-show_packets",
        "-show_data_hash",
        "sha256",
        "-show_entries",
        "packet=data_hash",
        "-of",
        "json",
        str(path),
    ]
    result = run_subprocess_safely(args, timeout_seconds=30)
    assert not result.returncode
    return [row["data_hash"] for row in json.loads(result.stdout)["packets"]]


@pytest.mark.parametrize(
    "suffix", [".mp3", ".m4a", ".m4b", ".mp4", ".mka", ".wav", ".flac", ".ogg", ".opus"]
)
def test_encode_between_packets_keeps_format(tmp_path, suffix):
    src = sample(tmp_path, suffix)
    original = src.read_bytes()
    dst = tmp_path / ("Short" + suffix)
    state = marks(src)
    clip = state.selection("Short")
    shelf = PlayerClips(tmp_path)
    before = audio_info(src)
    cut = inspect_cut(src, 0, before, 733)
    assert not cut.copy
    result = export.make_clip(state, clip, dst, shelf)
    assert result.indexed and not result.copied
    assert dst.name in result.message() and str(dst.parent) in result.message()
    assert shelf.for_file(src) == [clip]
    assert src.read_bytes() == original
    after = audio_info(dst)
    assert after.codec == before.codec and after.rate == before.rate
    assert abs(after.duration - 1.5) < 0.12
    if suffix == ".mp3":
        assert before.bitrate == after.bitrate == 128000
    if suffix == ".wav":
        with wave.open(str(src)) as a, wave.open(str(dst)) as b:
            a.setpos(733 * 48)
            assert a.readframes(1500 * 48) == b.readframes(1500 * 48)
    shelf.revise(clip, None)
    assert dst.exists()


@pytest.mark.parametrize("suffix", [".mp3", ".m4a", ".wav", ".flac", ".ogg", ".opus"])
def test_copy_first_packet_with_no_reencode(tmp_path, suffix):
    src = sample(tmp_path, suffix)
    dst = tmp_path / ("Cut" + suffix)
    state = marks(src, 0, 2000)
    result = export.make_clip(state, state.selection(), dst, PlayerClips(tmp_path))
    assert result.copied and result.indexed
    initial = hashes(src)
    copied = hashes(dst)
    assert len(copied) > 4 and len(copied) < len(initial)
    assert copied[2:6] == initial[2:6] or copied[2:6] == initial[3:7]


def test_nonzero_packet_boundary_copies_original_pcm(tmp_path):
    src = sample(tmp_path, ".wav")
    info = audio_info(src)
    # Find an actual packet rather than depending on one FFmpeg build's block size.
    result = run_subprocess_safely(
        [
            find_ffprobe(),
            "-v",
            "error",
            "-show_packets",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "json",
            str(src),
        ],
        timeout_seconds=30,
    )
    packets = json.loads(result.stdout)["packets"]
    point = next(p for p in packets if float(p["pts_time"]) > 0.6)
    at = float(point["pts_time"])
    ms = round(at * 1000)
    assert inspect_cut(src, 0, info, ms).copy
    state = marks(src, ms, ms + 1000)
    target = tmp_path / "copy.wav"
    assert export.make_clip(state, state.selection(), target, PlayerClips(tmp_path)).copied
    with wave.open(str(src)) as a, wave.open(str(target)) as b:
        a.setpos(round(at * 48000))
        assert a.readframes(1024) == b.readframes(1024)


def test_selected_track_only(tmp_path):
    src = sample(tmp_path, ".mka", True)
    target = tmp_path / "Language.mka"
    state = marks(src)
    export.make_clip(state, state.selection(), target, PlayerClips(tmp_path), audio=1)
    assert audio_info(target).rate == 44100
    with pytest.raises(ValueError):
        audio_info(target, 1)


def test_command_keeps_source_bitrate_and_ignores_untrusted_codec(tmp_path):
    part = Section(tmp_path / "source.mp3", 1250, 3500, "Verse")
    dst = tmp_path / "verse.mp3"
    info = ClipAudio("mp3", 44100, 2, 192000, 30.0, 0.025)
    decision = choose_cut(
        info, 1250, [{"pts_time": "1.250", "duration_time": ".024", "size": "256"}]
    )
    assert not decision.copy
    args = export.clip_command("ffmpeg", part, dst, 1, info, decision)
    assert args[args.index("-b:a") + 1] == "192000"
    assert args[args.index("-map") + 1] == "0:a:1"
    assert args[args.index("-protocol_whitelist") + 1] == "file"
    assert "-n" in args and "-y" not in args
    with pytest.raises(ValueError):
        export.clip_command("ffmpeg", part, dst, 1, replace(info, codec="untrusted"), decision)
    with pytest.raises(ValueError):
        export.clip_command("ffmpeg", part, dst, 1, info, ClipCut(False, 1.25, 0, 0.02))


def test_boundaries_account_for_container_start_and_rate_estimate():
    info = ClipAudio("aac", 48000, 1, 0, 100, 0.125)
    cut = choose_cut(info, 1000, [{"pts_time": "1.125", "duration_time": ".020", "size": "320"}])
    assert cut == ClipCut(True, 1.0, 128000, 0.02)


@pytest.mark.parametrize(
    "problem", ["existing", "source", "extension", "race", "changed", "failed", "duration"]
)
def test_no_partial_or_overwritten_outputs(tmp_path, problem, monkeypatch):
    src = sample(tmp_path, ".wav")
    before = src.read_bytes()
    library = PlayerClips(tmp_path)
    target = (
        src
        if problem == "source"
        else tmp_path / ("out.mp3" if problem == "extension" else "out.wav")
    )
    if problem == "existing":
        target.write_bytes(b"untouched")
    real = export._verify

    def check(*args):
        real(*args)
        if problem == "race":
            target.write_bytes(b"untouched")
        if problem == "changed":
            src.write_bytes(b"revised")
        if problem == "duration":
            raise OSError("mismatched duration")

    monkeypatch.setattr(export, "_verify", check)
    if problem == "failed":
        monkeypatch.setattr(export, "run_ffmpeg", Mock(return_value=Mock(ok=False)))
    state = marks(src)
    with pytest.raises((OSError, ValueError)):
        export.make_clip(state, state.selection(), target, library)
    assert src.read_bytes() == (b"revised" if problem == "changed" else before)
    if problem in ("existing", "race"):
        assert target.read_bytes() == b"untouched"
    elif problem != "source":
        assert not target.exists()
    assert not list(tmp_path.glob(".quill-clip-*")) and not library.for_file(src)


def test_failed_index_still_reports_export_location(tmp_path):
    src = sample(tmp_path, ".wav")
    library = PlayerClips(tmp_path)
    library.path.parent.mkdir()
    library.path.write_bytes(b"corrupt")
    state = marks(src)
    target = tmp_path / "chapter.wav"
    result = export.make_clip(state, state.selection(), target, library)
    assert not result.indexed and target.exists()
    assert "Could not add" in result.message() and target.name in result.message()
    assert library.path.read_bytes() == b"corrupt"


def test_partial_flac_copy_has_correct_samples_checksum_and_original_subframes(tmp_path):
    from mutagen.flac import FLAC

    src = sample(tmp_path, ".flac")
    state = marks(src, 960, 2976)
    path = tmp_path / "Partial.flac"
    assert export.make_clip(state, state.selection(), path, PlayerClips(tmp_path)).copied
    info = FLAC(path).info
    assert info.total_samples == 96768 and info.sample_rate == 48000
    result = run_subprocess_safely(
        [
            find_ffmpeg(),
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(path),
            "-c:a",
            "pcm_s16le",
            "-f",
            "hash",
            "-hash",
            "md5",
            "-",
        ],
        timeout_seconds=30,
    )
    assert result.returncode == 0 and info.md5_signature == int(
        result.stdout.strip().split("=")[1], 16
    )
    assert audio_info(path).start == 0
    assert flac_subframes(path) == flac_subframes(src)[10:31]


def flac_subframes(path):
    from quill.core.media.player_flac import _layout

    probe = run_subprocess_safely(
        [
            find_ffprobe(),
            "-v",
            "error",
            "-show_entries",
            "packet=pos,size",
            "-of",
            "json",
            str(path),
        ],
        timeout_seconds=30,
    )
    data = path.read_bytes()
    encoded = []
    for entry in json.loads(probe.stdout)["packets"]:
        pos = int(entry["pos"])
        packet = data[pos : pos + int(entry["size"])]
        encoded.append(packet[_layout(packet)[2] + 1 : -2])
    return encoded


@pytest.mark.parametrize(
    "number",
    [0, 127, 128, 2047, 2048, 65535, 65536, 2**21 - 1, 2**21, 2**26, 2**31 - 1, 2**31, 2**36 - 1],
)
def test_flac_extended_positions_and_checksums(number):
    from quill.core.media.player_flac import _checksum, _encode, _header_check, _layout, _rebase

    header = b"\xff\xf9\x6d\x08" + _encode(number) + b"\x1f\xac\x44"
    payload = header + bytes([_header_check(header)]) + b"Unchanged"
    packet = payload + _checksum(payload).to_bytes(2, "big")
    assert _layout(packet)[0] == number
    moved = _rebase(packet, number, 0)
    assert _layout(moved)[0] == 0 and moved.endswith(b"Unchanged" + moved[-2:])
    with pytest.raises(OSError):
        _layout(packet[:-3] + b"X" + packet[-2:])
    with pytest.raises(OSError):
        _rebase(packet, number, 1)


def test_nonzero_flac_clip_seeks_correctly_after_variable_width_header_change(tmp_path):
    from mutagen.flac import FLAC

    tool = find_ffmpeg()
    if not tool or not find_ffprobe():
        pytest.skip("Generated FLAC fixture needs FFmpeg")
    path = tmp_path / "Noise.flac"
    made = run_subprocess_safely(
        [
            tool,
            "-nostdin",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=color=pink:d=16:r=48000:seed=123456",
            "-sample_fmt",
            "s32",
            "-c:a",
            "flac",
            "-frame_size",
            "4608",
            str(path),
        ],
        timeout_seconds=60,
    )
    assert not made.returncode, made.stderr
    part = PlayerMarks(path, 16000)
    part.mark("start", 12288)  # Frame 128 has a two-byte number. Frame zero needs one byte.
    part.mark("end", 14304)
    dst = tmp_path / "Slice.flac"
    assert export.make_clip(part, part.selection(), dst, PlayerClips(tmp_path)).copied
    assert FLAC(dst).info.bits_per_sample == 24
    assert flac_subframes(dst) == flac_subframes(path)[128:149]

    def decoded(source, start):
        result = run_subprocess_safely(
            [
                tool,
                "-v",
                "error",
                "-nostdin",
                "-ss",
                f"{start / 1000:.3f}",
                "-i",
                str(source),
                "-t",
                "0.1",
                "-c:a",
                "pcm_s24le",
                "-f",
                "hash",
                "-hash",
                "sha256",
                "-",
            ],
            timeout_seconds=30,
        )
        assert not result.returncode and "SHA256=" in result.stdout
        return result.stdout

    assert decoded(dst, 275) == decoded(path, 12563)
    assert decoded(dst, 1480) == decoded(path, 13768)
