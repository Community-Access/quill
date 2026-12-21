"""The local multitrack mixdown: golden graphs, commands, the run and the Studio adapter (#2200)."""

from __future__ import annotations

import json
import math
import shutil
import struct
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.audio import multitrack_mix as mix
from quill.core.audio.multitrack_capture import capture_tracks, takes_in
from quill.core.audio.multitrack_mix_run import MixResult, run_mix
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)

FFMPEG = shutil.which("ffmpeg")


def plan(*tracks: TrackPlan, master: MasterSettings | None = None) -> MultitrackPlan:
    return MultitrackPlan(tuple(tracks), master or MasterSettings())


def two(
    a: TrackSettings | None = None,
    b: TrackSettings | None = None,
    *,
    master: MasterSettings | None = None,
) -> MultitrackPlan:
    return plan(
        TrackPlan("Voice", a or TrackSettings()),
        TrackPlan("Music", b or TrackSettings()),
        master=master,
    )


def write_wav(path: Path, hz: float, seconds: float, amp: float = 0.3, channels: int = 1) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(16000)
        frames = bytearray()
        for i in range(int(16000 * seconds)):
            value = int(amp * 32767 * math.sin(2 * math.pi * hz * i / 16000))
            frames += struct.pack("<h", value) * channels
        w.writeframes(bytes(frames))
    return path


# -- golden graphs -----------------------------------------------------------------------------


def test_plain_two_track_graph_is_golden() -> None:
    graph = mix.build_graph(two())
    assert graph.text == (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[t0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[t1];"
        "[t0][t1]amix=inputs=2:duration=longest:normalize=0[mix];"
        "[mix]alimiter=limit=0.8913[out]"
    )
    assert graph.out_label == "out"
    assert graph.loudness is None


def test_every_track_setting_has_its_filter() -> None:
    settings = TrackSettings(
        role="foreground",
        gain=-3,
        compressor="hard",
        leveler_strength=50,
        pan="R50",
        filtering=True,
        denoise=True,
        denoise_amount=18,
        hum_frequency=60,
        offset_seconds=1.5,
    )
    filters, notes = mix.track_filters(TrackPlan("Voice", settings))
    assert filters == [
        "aresample=48000",
        "aformat=channel_layouts=mono",
        "pan=stereo|c0=0.5*c0|c1=1*c0",
        "highpass=f=80",
        "afftdn=nr=18:nf=-40",
        "bandreject=f=60:width_type=q:w=30",
        "bandreject=f=120:width_type=q:w=30",
        "bandreject=f=180:width_type=q:w=30",
        "acompressor=threshold=-36dB:ratio=4:attack=20:release=250:makeup=2",
        "dynaudnorm=f=400:g=15:m=6:p=0.95",
        "volume=-3dB",
        "adelay=1500|1500",
    ]
    assert notes == []


def test_unchanged_track_keeps_its_sound_but_its_offset() -> None:
    settings = TrackSettings(role="unchanged", offset_seconds=2.0)
    filters, notes = mix.track_filters(TrackPlan("Stem", settings))
    assert filters == [
        "aresample=48000",
        "aformat=channel_layouts=stereo",
        "adelay=2000|2000",
    ]
    assert notes == []
    ignored = TrackSettings(role="unchanged", gain=-3)
    assert "ignored" in " ".join(mix.track_filters(TrackPlan("Stem", ignored))[1])


def test_background_gain_lowers_a_background_track() -> None:
    settings = TrackSettings(role="background", gain=-2, background_gain=-10)
    filters, _ = mix.track_filters(TrackPlan("Music", settings))
    assert "volume=-12dB" in filters


def test_ducking_listens_to_the_foreground_and_says_it_is_approximate() -> None:
    graph = mix.build_graph(
        two(
            TrackSettings(role="foreground"),
            TrackSettings(role="ducking", background_gain=-12, ducking_fade_ms=250),
        )
    )
    assert graph.text == (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[t0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[t1];"
        "[t0]anull[fg];"
        "[fg]asplit=2[fgout][key0];"
        "[t1][key0]sidechaincompress=threshold=0.03:ratio=7:attack=250:release=250:makeup=1[dt1];"
        "[fgout][dt1]amix=inputs=2:duration=longest:normalize=0[mix];"
        "[mix]alimiter=limit=0.8913[out]"
    )
    assert any("roughly" in n for n in graph.notes)


def test_two_ducking_tracks_each_get_their_own_key() -> None:
    p = plan(
        TrackPlan("Voice", TrackSettings(role="foreground")),
        TrackPlan("Music", TrackSettings(role="ducking")),
        TrackPlan("Beds", TrackSettings(role="ducking", background_gain=-20)),
    )
    text = mix.build_graph(p).text
    assert "[fg]asplit=3[fgout][key0][key1]" in text
    assert "[t1][key0]sidechaincompress" in text and "[t2][key1]sidechaincompress" in text
    assert "ratio=11" in text  # -20 dB lowers harder than the default -12


def test_ducking_without_a_foreground_is_refused() -> None:
    p = two(TrackSettings(role="ducking"), TrackSettings(role="background"))
    assert any("foreground" in text for text in mix.local_problems(p))
    with pytest.raises(mix.LocalMixError):
        mix.build_graph(p)


def test_master_loudness_two_pass_filters() -> None:
    p = two(master=MasterSettings(normalize=True, loudness_target=-19, max_peak=-2.0))
    measuring = mix.build_graph(p, loudness_step=mix.loudnorm_filter(-19, -2.0, measure=True))
    assert measuring.loudness == (-19.0, -2.0)
    assert measuring.text.endswith(
        "[mix]loudnorm=I=-19:TP=-2:LRA=11:print_format=json,aresample=48000[out]"
    )
    measured = {
        "input_i": "-23.1",
        "input_tp": "-4.0",
        "input_lra": "3.2",
        "input_thresh": "-33.5",
        "target_offset": "0.4",
    }
    applying = mix.build_graph(p, loudness_step=mix.loudnorm_filter(-19, -2.0, measured))
    assert applying.text.endswith(
        "[mix]loudnorm=I=-19:TP=-2:LRA=11:measured_I=-23.1:measured_TP=-4.0:measured_LRA=3.2"
        ":measured_thresh=-33.5:offset=0.4:linear=true,aresample=48000[out]"
    )


def test_normalize_off_means_no_loudnorm_and_normalize_on_without_target_uses_default() -> None:
    off = mix.build_graph(two(master=MasterSettings(normalize=False)))
    assert off.loudness is None and "loudnorm" not in off.text
    default = mix.build_graph(two(master=MasterSettings(normalize=True)))
    assert default.loudness == (-16.0, -1.0)
    assert any("-16 LUFS" in n for n in default.notes)


def test_master_leveler_and_dual_mono_and_ceiling() -> None:
    p = two(master=MasterSettings(leveler=True, dual_mono=True, max_peak=-6.0))
    text = mix.build_graph(p).text
    assert text.endswith(
        "[mix]dynaudnorm=f=500:g=15:p=0.95,pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1,"
        "alimiter=limit=0.5012[out]"
    )


def test_unsupported_settings_are_named_not_dropped() -> None:
    p = two(
        TrackSettings(
            role="foreground",
            filtering=True,
            filter_method="studiovoice",
            denoise=True,
            denoise_method="speech_isolation",
            breath_amount=6,
            hum_frequency=0,
            classifier="music",
            loop_trim=True,
        ),
        master=MasterSettings(
            normalize=True, loudness_target=-16, loudness_method="dialog", sync_tracks=True
        ),
    )
    notes = " ".join(mix.build_graph(p).notes)
    for fragment in (
        "Studio Voice",
        "speech is Auphonic's own",
        "Breath reduction",
        "Automatic hum detection",
        "speech from music",
        "Loop and trim",
        "Dialogue and RMS loudness",
        "lines tracks up",
    ):
        assert fragment in notes


def test_what_it_does_is_honest_and_lists_every_track() -> None:
    lines = mix.what_it_does(
        two(TrackSettings(gain=-3), master=MasterSettings(normalize=True, loudness_target=-16))
    )
    text = "\n".join(lines)
    assert text.startswith("This is a local mix made with ffmpeg")
    assert "not Auphonic's result" in text
    assert "no credit is used" in text
    assert "Track 1: Voice" in text and "Track 2: Music" in text
    assert "two passes" in text and "-16 LUFS" in text


def test_what_it_does_says_when_the_plan_cannot_be_mixed() -> None:
    lines = mix.what_it_does(plan(TrackPlan("Only")))
    assert "Not ready to mix yet" in "\n".join(lines)


def test_commands_are_argument_lists_and_never_overwrite() -> None:
    paths = [Path("C:/a b/voice one.wav"), Path("C:/a b/it's.wav")]
    graph = mix.build_graph(two())
    command = mix.mix_command(
        "ffmpeg", paths, graph.text, Path("out.flac"), mix.output_format("flac")
    )
    assert isinstance(command, list)
    assert command.count("-i") == 2
    assert str(paths[1]) in command  # passed whole: a quote or a space cannot change the command
    assert command[-2:] == ["-n", "out.flac"]
    assert "-y" not in command
    assert command[command.index("-c:a") + 1] == "flac"
    measure = mix.measure_command("ffmpeg", paths, graph.text)
    assert measure[-3:] == ["-f", "null", "-"]


def test_unknown_format_is_refused() -> None:
    with pytest.raises(mix.LocalMixError):
        mix.output_format("ogg")


def test_output_stem_uses_the_take_or_the_folder() -> None:
    take = [Path("C:/r/interview - Track 1 - Mic.wav"), Path("C:/r/interview - Track 2 - Zoom.wav")]
    assert mix.output_stem(take) == "interview - Local mix"
    other = [Path("C:/shows/ep7/voice.wav"), Path("C:/shows/ep7/music.wav")]
    assert mix.output_stem(other) == "ep7 - Local mix"


def test_the_plan_problems_come_first() -> None:
    p = plan(TrackPlan("Same"), TrackPlan("Same"))
    assert any("another track already has this name" in t for t in mix.local_problems(p))


# -- the run, with a fake ffmpeg ---------------------------------------------------------------


class FakeFfmpeg:
    """Records each command and writes the output file the way ffmpeg would."""

    def __init__(self, *, fail_on: int | None = None, cancel_on: int | None = None) -> None:
        self.commands: list[list[str]] = []
        self.fail_on = fail_on
        self.cancel_on = cancel_on

    def __call__(self, command, *, duration_s, hooks, timeout_seconds):  # noqa: ANN001
        self.commands.append(list(command))
        number = len(self.commands)
        if hooks.on_fraction is not None:
            hooks.on_fraction(0.5)
        if number == self.cancel_on:
            return SimpleNamespace(returncode=1, stderr="", cancelled=True)
        if number == self.fail_on:
            return SimpleNamespace(returncode=1, stderr="Invalid data found", cancelled=False)
        stderr = ""
        if "print_format=json" in " ".join(command):
            stderr = json.dumps({
                "input_i": "-23.0",
                "input_tp": "-5.0",
                "input_lra": "2.0",
                "input_thresh": "-33.0",
                "target_offset": "0.1",
            })
        target = Path(command[-1])
        if target.suffix and command[-2] == "-n":
            target.write_bytes(b"audio")
        return SimpleNamespace(returncode=0, stderr=stderr, cancelled=False)


def job(tmp_path: Path, master: MasterSettings | None = None, **options) -> mix.MixJob:  # noqa: ANN003
    a = write_wav(tmp_path / "voice.wav", 220, 0.2)
    b = write_wav(tmp_path / "music.wav", 440, 0.2)
    return mix.MixJob(two(master=master), (a, b), mix.MixOptions(**options))


def test_run_measures_then_applies_and_leaves_no_working_folder(tmp_path: Path) -> None:
    fake = FakeFfmpeg()
    p = job(tmp_path, MasterSettings(normalize=True, loudness_target=-16))
    seen: list[tuple[str, float]] = []
    result = run_mix(
        p, "ffmpeg", run=fake, probe=None, on_progress=lambda t, f: seen.append((t, f))
    )
    assert result.ok, result.message
    assert len(fake.commands) == 2
    assert "print_format=json" in " ".join(fake.commands[0])
    assert "measured_I=-23.0" in " ".join(fake.commands[1])
    assert result.files[0].name == f"{tmp_path.name} - Local mix.wav"
    assert result.files[0].is_file()
    assert not [x for x in tmp_path.iterdir() if x.name.startswith(".quill-mix-")]
    assert seen[-1] == ("Done", 1.0)
    assert all(0.0 <= f <= 1.0 for _t, f in seen)


def test_run_never_overwrites_an_existing_mix(tmp_path: Path) -> None:
    p = job(tmp_path)
    (tmp_path / f"{tmp_path.name} - Local mix.wav").write_bytes(b"precious")
    result = run_mix(p, "ffmpeg", run=FakeFfmpeg(), probe=None)
    assert result.ok
    assert result.files[0].name == f"{tmp_path.name} - Local mix (2).wav"
    assert (tmp_path / f"{tmp_path.name} - Local mix.wav").read_bytes() == b"precious"


def test_run_exports_each_track_when_asked(tmp_path: Path) -> None:
    fake = FakeFfmpeg()
    result = run_mix(job(tmp_path, export_tracks=True), "ffmpeg", run=fake, probe=None)
    assert result.ok
    assert len(fake.commands) == 3
    names = [p.name for p in result.files]
    assert names[1].endswith("Track 1 - Voice.wav") and names[2].endswith("Track 2 - Music.wav")
    assert all(p.is_file() for p in result.files)


def test_run_failure_says_why_and_cleans_up(tmp_path: Path) -> None:
    result = run_mix(job(tmp_path), "ffmpeg", run=FakeFfmpeg(fail_on=1), probe=None)
    assert not result.ok and not result.cancelled and result.files == ()
    assert "mixing" in result.message
    assert not [x for x in tmp_path.iterdir() if x.name.startswith(".quill-mix-")]
    assert not [x for x in tmp_path.iterdir() if "Local mix" in x.name]


def test_run_stop_saves_nothing(tmp_path: Path) -> None:
    result = run_mix(job(tmp_path), "ffmpeg", run=FakeFfmpeg(cancel_on=1), probe=None)
    assert result.cancelled and not result.ok and result.files == ()
    assert not [x for x in tmp_path.iterdir() if "Local mix" in x.name or x.name.startswith(".")]


def test_run_refuses_a_missing_file_before_starting(tmp_path: Path) -> None:
    p = job(tmp_path)
    (tmp_path / "music.wav").unlink()
    fake = FakeFfmpeg()
    result = run_mix(p, "ffmpeg", run=fake, probe=None)
    assert not result.ok and "music.wav cannot be found" in result.message
    assert fake.commands == []


def test_run_silent_measure_falls_back_to_one_pass(tmp_path: Path) -> None:
    class Silent(FakeFfmpeg):
        def __call__(self, command, **kw):  # noqa: ANN001, ANN003
            live = super().__call__(command, **kw)
            if len(self.commands) == 1:
                live.stderr = live.stderr.replace("-23.0", "-inf")
            return live

    fake = Silent()
    p = job(tmp_path, MasterSettings(normalize=True, loudness_target=-16))
    assert run_mix(p, "ffmpeg", run=fake, probe=None).ok
    assert "measured_I" not in " ".join(fake.commands[1])


def test_run_never_builds_a_shell_string(tmp_path: Path) -> None:
    fake = FakeFfmpeg()
    run_mix(job(tmp_path, export_tracks=True), "ffmpeg", run=fake, probe=None)
    assert all(isinstance(c, list) and all(isinstance(a, str) for a in c) for c in fake.commands)


# -- the Studio / Capture adapter --------------------------------------------------------------


def test_capture_folder_becomes_an_aligned_plan(tmp_path: Path) -> None:
    for number, sources in ((1, "Mic"), (2, "Zoom")):
        write_wav(tmp_path / f"talk - Track {number} - {sources}.wav", 200, 0.1)
    found = capture_tracks(tmp_path)
    assert found is not None
    assert found.take == "talk" and found.aligned
    assert [p.name for p in found.paths] == [
        "talk - Track 1 - Mic.wav",
        "talk - Track 2 - Zoom.wav",
    ]
    assert found.plan.ids == ["Track 1 - Mic", "Track 2 - Zoom"]
    assert found.plan.master.sync_tracks is False
    assert mix.local_problems(found.plan) == []


def test_capture_takes_and_one_take_from_its_recording(tmp_path: Path) -> None:
    for take in ("a", "b"):
        for number in (1, 2):
            write_wav(tmp_path / f"{take} - Track {number} - Mic.wav", 200, 0.1)
    assert sorted(takes_in(tmp_path)) == ["a", "b"]
    picked = capture_tracks(tmp_path, take="a")
    assert picked is not None and picked.take == "a"
    via_file = capture_tracks(tmp_path / "b.wav")
    assert via_file is not None and via_file.take == "b"


def test_capture_with_fewer_than_two_tracks_is_none(tmp_path: Path) -> None:
    write_wav(tmp_path / "solo - Track 1 - Mic.wav", 200, 0.1)
    assert capture_tracks(tmp_path) is None
    assert capture_tracks(tmp_path / "missing") is None


# -- real ffmpeg ---------------------------------------------------------------------------------

real_ffmpeg = pytest.mark.skipif(
    FFMPEG is None,
    reason="ffmpeg is not installed on this machine; the golden-graph tests above still run",
)


@real_ffmpeg
@pytest.mark.parametrize("fmt", ["wav", "flac", "mp3"])
def test_real_ffmpeg_mixes_with_ducking_and_loudness(tmp_path: Path, fmt: str) -> None:
    assert FFMPEG is not None
    a = write_wav(tmp_path / "voice.wav", 220, 3.0, 0.4)
    b = write_wav(tmp_path / "music.wav", 440, 3.0, 0.3, channels=2)
    p = two(
        TrackSettings(
            role="foreground",
            compressor="soft",
            pan="L25",
            denoise=True,
            denoise_amount=12,
            filtering=True,
            hum_frequency=50,
        ),
        TrackSettings(role="ducking", background_gain=-12, offset_seconds=0.5, gain=-3),
        master=MasterSettings(normalize=True, loudness_target=-16, max_peak=-1.0),
    )
    result = run_mix(mix.MixJob(p, (a, b), mix.MixOptions(format=fmt, export_tracks=True)), FFMPEG)
    assert isinstance(result, MixResult)
    assert result.ok, result.message
    assert result.files[0].suffix == "." + fmt
    assert result.files[0].stat().st_size > 1000
    assert [f.suffix for f in result.files[1:]] == [".wav", ".wav"]
    assert not [x for x in tmp_path.iterdir() if x.name.startswith(".quill-mix-")]


@real_ffmpeg
def test_real_ffmpeg_stop_leaves_nothing(tmp_path: Path) -> None:
    assert FFMPEG is not None
    a = write_wav(tmp_path / "voice.wav", 220, 1.0)
    b = write_wav(tmp_path / "music.wav", 440, 1.0)
    result = run_mix(mix.MixJob(two(), (a, b)), FFMPEG, is_cancelled=lambda: True)
    # A stop requested before ffmpeg finishes either lands as a stop or the mix was already
    # done; both leave no half-written file and no working folder behind.
    assert not [x for x in tmp_path.iterdir() if x.name.startswith(".quill-mix-")]
    if result.cancelled:
        assert not [x for x in tmp_path.iterdir() if "Local mix" in x.name]
