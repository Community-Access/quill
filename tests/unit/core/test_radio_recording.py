"""Tests for radio stream recording: filename building, command building, and
the recorder's start/stop lifecycle (no real ffmpeg or network)."""

from __future__ import annotations

import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import pytest

import quill.core.radio.recording as recording
import quill.core.radio.recording_outcome as recording_outcome
from quill.core.radio.recording import (
    RadioRecorder,
    RecordingError,
    RecordingJob,
    RecordingLimitError,
    RecordingSettings,
    build_filename,
    build_record_command,
    format_uses_bitrate,
    load_recording_settings,
    save_recording_settings,
)


def _make_job(process: object, *, station_name: str = "WQXR") -> RecordingJob:
    """A minimal RecordingJob wrapping *process* for the stderr-drain tests."""
    when = datetime(2026, 7, 14, 8, 0, 0)
    return RecordingJob(
        job_id="job1",
        process=process,  # type: ignore[arg-type]
        destination=Path("out.mp3"),
        final_destination=Path("out.mp3"),
        station_name=station_name,
        stream_url="https://example.com/stream",
        settings=RecordingSettings(),
        minutes=60,
        filter_graph="",
        extension="mp3",
        started_at=when,
        scheduled_end=when,
    )


def test_format_uses_bitrate_only_for_lossy_reencode() -> None:
    # #1155: the Recording Settings dialog hides its bitrate control for any
    # format that ignores bitrate -- the raw stream copy and the lossless
    # re-encodes. Only the lossy re-encoders honour it.
    assert format_uses_bitrate("mp3") is True
    assert format_uses_bitrate("ogg") is True
    for fmt in ("flac", "wav", "copy", "unknown"):
        assert format_uses_bitrate(fmt) is False, fmt


def test_settings_to_dict_from_dict_round_trip() -> None:
    original = RecordingSettings(
        format="ogg",
        bitrate_kbps=256,
        destination_root="D:/recordings",
        temp_dir="E:/scratch/radio",
        filename_pattern="{station}_{date}",
        max_duration_minutes=45,
    )
    restored = RecordingSettings.from_dict(original.to_dict())
    assert restored == original
    assert restored.temp_dir == "E:/scratch/radio"


def test_settings_from_dict_defaults_and_rejects_unknown_format() -> None:
    settings = RecordingSettings.from_dict({"format": "wma"})
    assert settings.format == "mp3"
    settings = RecordingSettings.from_dict({})
    assert settings.max_duration_minutes == 180


def test_build_filename_fills_tokens_and_sanitizes() -> None:
    when = datetime(2026, 7, 14, 8, 30, 0)
    name = build_filename("{station}: Live/Show? {date} {time}", station="WXYZ", when=when)
    assert name == "WXYZ LiveShow 2026-07-14 08-30-00"


def test_build_filename_falls_back_when_sanitized_to_empty() -> None:
    when = datetime(2026, 7, 14, 8, 30, 0)
    assert build_filename("???", station="", when=when) == "recording"


def test_build_record_command_mp3_includes_bitrate_and_duration_cap() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=3600,
    )
    assert "libmp3lame" in args
    assert "192k" in args
    assert "3600" in args
    assert "-t" in args


def test_build_record_command_includes_user_agent_before_input() -> None:
    # quill-radio #6: the recorder identifies as Quill Radio, and the UA is an
    # input option, so it must sit before -i.
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        user_agent="Quill Radio/1.1.0 (+https://example)",
    )
    assert "-user_agent" in args
    ua_index = args.index("-user_agent")
    assert args[ua_index + 1] == "Quill Radio/1.1.0 (+https://example)"
    assert ua_index < args.index("-i")


def test_local_now_is_close_to_wall_clock() -> None:
    # #1223: the recording timestamp source. It must track the actual local
    # wall clock (on Windows it reads GetLocalTime; elsewhere datetime.now()).
    from quill.core.radio import local_clock

    got = local_clock.local_now()
    assert isinstance(got, datetime)
    assert got.tzinfo is None  # naive local, as build_filename's strftime expects
    assert abs((got - datetime.now()).total_seconds()) < 5


def test_local_now_falls_back_to_now_when_os_api_unavailable(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # Force the non-Windows branch: it must still return a sane local datetime.
    from quill.core.radio import local_clock

    monkeypatch.setattr(local_clock.os, "name", "posix")
    got = local_clock.local_now()
    assert isinstance(got, datetime)
    assert abs((got - datetime.now()).total_seconds()) < 5


def test_build_record_command_http_sets_rw_timeout_before_input() -> None:
    # #1222: a stalled read must abort ffmpeg instead of wedging it forever.
    # -rw_timeout is an input option (microseconds), so it precedes -i.
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
    )
    assert "-rw_timeout" in args
    idx = args.index("-rw_timeout")
    assert args[idx + 1] == str(30 * 1_000_000)  # 30s default, in microseconds
    assert idx < args.index("-i")


def test_build_record_command_rw_timeout_can_be_disabled() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        rw_timeout_seconds=0,
    )
    assert "-rw_timeout" not in args


def test_build_record_command_no_rw_timeout_for_non_http_input() -> None:
    args = build_record_command(
        "ffmpeg",
        "/local/stream.aac",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
    )
    assert "-rw_timeout" not in args


def test_build_record_command_default_loglevel_is_error() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
    )
    assert args[args.index("-loglevel") + 1] == "error"


def test_build_record_command_debug_uses_verbose_loglevel() -> None:
    # quill-radio #5: debug mode records at -loglevel verbose so the connection
    # and codec decisions land in the log.
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        loglevel="verbose",
    )
    assert args[args.index("-loglevel") + 1] == "verbose"


def test_build_record_command_unknown_loglevel_falls_back_to_error() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        loglevel="chatty",
    )
    assert args[args.index("-loglevel") + 1] == "error"


def test_drain_stderr_logs_lines_redacted_and_by_severity(caplog: pytest.LogCaptureFixture) -> None:
    # quill-radio #4/#5: ffmpeg's live stderr is drained to the log so it can
    # never stall the pipe, error-shaped lines at WARNING, the rest at DEBUG,
    # and a stream token in a URL is redacted.
    class _FakeStderr:
        def __init__(self, lines: list[bytes]) -> None:
            self._lines = iter(lines)

        def readline(self) -> bytes:
            return next(self._lines, b"")

        def close(self) -> None:
            pass

    class _FakeProcess:
        def __init__(self, lines: list[bytes]) -> None:
            self.stderr = _FakeStderr(lines)

    lines = [
        b"Opening 'https://cdn.example.com/s?token=a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2'\n",
        b"Failed to reconnect to server\n",
        b"",
    ]
    recorder = RadioRecorder()
    with caplog.at_level("DEBUG", logger="quill.core.radio.recording"):
        recorder._drain_stderr(_make_job(_FakeProcess(lines)))
    warnings = [r for r in caplog.records if r.levelname == "WARNING"]
    debugs = [r for r in caplog.records if r.levelname == "DEBUG"]
    assert any("Failed to reconnect" in r.getMessage() for r in warnings)
    assert any("Opening" in r.getMessage() for r in debugs)
    assert not any("a1b2c3d4e5f6" in r.getMessage() for r in caplog.records)
    # The field name stays and the value goes: since #3848 a secret-named
    # query value reads "[REDACTED]" whatever its shape (it was "[TOKEN]" when
    # only the 32-plus hex shape was cut), so a report still shows which
    # request it was.
    assert any("s?token=[REDACTED]" in r.getMessage() for r in debugs)


def test_finalize_move_relocates_finished_recording(tmp_path: Path) -> None:
    # quill-radio #5: a finished recording moves from the temp dir to its home.
    temp = tmp_path / "temp"
    home = tmp_path / "home"
    temp.mkdir()
    src = temp / "show.mp3"
    src.write_bytes(b"audio")
    dst = home / "show.mp3"
    landed = recording._finalize_move(src, dst)
    assert landed == dst
    assert dst.read_bytes() == b"audio"
    assert not src.exists()


def test_finalize_move_missing_source_returns_destination(tmp_path: Path) -> None:
    src = tmp_path / "gone.mp3"
    dst = tmp_path / "home" / "gone.mp3"
    assert recording._finalize_move(src, dst) == dst


def test_build_record_command_no_user_agent_for_non_http_input() -> None:
    args = build_record_command(
        "ffmpeg",
        "file:///tmp/local.mp3",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        user_agent="Quill Radio/1.1.0 (+https://example)",
    )
    assert "-user_agent" not in args


def test_build_probe_codec_command_includes_user_agent_for_http() -> None:
    from quill.core.radio.recording import build_probe_codec_command

    args = build_probe_codec_command(
        "ffprobe", "https://example.com/stream", user_agent="Quill Radio/1.1.0 (+u)"
    )
    assert "-user_agent" in args
    assert args[args.index("-user_agent") + 1] == "Quill Radio/1.1.0 (+u)"
    # The URL stays the last argument.
    assert args[-1] == "https://example.com/stream"


def test_default_dir_is_a_visible_folder_under_music(tmp_path) -> None:
    # quill-radio #4: recordings default to ~/Music/Quill Radio Recordings, not
    # a buried AppData folder.
    from quill.core.radio.recording import _default_dir

    (tmp_path / "Music").mkdir()
    result = _default_dir(home=tmp_path)
    assert result == tmp_path / "Music" / "Quill Radio Recordings"


def test_default_dir_falls_back_to_home_without_music(tmp_path) -> None:
    from quill.core.radio.recording import _default_dir

    result = _default_dir(home=tmp_path)  # no Music folder
    assert result == tmp_path / "Quill Radio Recordings"


def test_build_record_command_flac_has_no_bitrate_flag() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.flac"),
        format="flac",
        bitrate_kbps=192,
        duration_seconds=60,
    )
    assert "flac" in args
    assert "192k" not in args


def test_build_record_command_omits_af_flag_by_default() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
    )
    assert "-af" not in args


def test_build_record_command_includes_af_flag_when_filter_graph_given() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        filter_graph="acompressor=threshold=-18dB",
    )
    af_index = args.index("-af")
    assert args[af_index + 1] == "acompressor=threshold=-18dB"
    assert args.index("-i") < af_index  # -af belongs to the output side, after -i


def test_build_record_command_copy_streams_verbatim() -> None:
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mka"),
        format="copy",
        bitrate_kbps=192,
        duration_seconds=3600,
    )
    # -c:a copy, no re-encode, no bitrate, and still duration-capped.
    assert args[args.index("-c:a") + 1] == "copy"
    assert "192k" not in args
    assert "libmp3lame" not in args
    assert "-t" in args


def test_build_record_command_copy_ignores_filter_graph() -> None:
    # Nothing is decoded in a raw copy, so a Sound Enhancements filter can't
    # apply and must be dropped rather than produce a broken command.
    args = build_record_command(
        "ffmpeg",
        "https://example.com/stream",
        Path("out.mka"),
        format="copy",
        bitrate_kbps=192,
        duration_seconds=60,
        filter_graph="acompressor=threshold=-18dB",
    )
    assert "-af" not in args
    assert args[args.index("-c:a") + 1] == "copy"


def test_build_probe_codec_command_targets_first_audio_stream() -> None:
    args = recording.build_probe_codec_command("ffprobe", "https://example.com/stream")
    assert args[0] == "ffprobe"
    assert "a:0" in args
    assert "stream=codec_name" in args
    assert args[-1] == "https://example.com/stream"


def test_parse_probe_codec_reads_first_nonblank_line_lowercased() -> None:
    assert recording.parse_probe_codec("\nMP3\n") == "mp3"
    assert recording.parse_probe_codec("") == ""


def test_raw_capture_extension_maps_known_codecs_and_falls_back() -> None:
    assert recording.raw_capture_extension("mp3") == "mp3"
    assert recording.raw_capture_extension("aac") == "aac"
    assert recording.raw_capture_extension("vorbis") == "ogg"
    assert recording.raw_capture_extension("opus") == "opus"
    assert recording.raw_capture_extension("flac") == "flac"
    # Unknown codec -> Matroska audio, the universal lossless copy container.
    assert recording.raw_capture_extension("some_new_codec") == "mka"


def test_record_format_labels_cover_every_format() -> None:
    from quill.core.radio.recording import RECORD_FORMAT_LABELS, RECORD_FORMATS

    assert set(RECORD_FORMAT_LABELS) == set(RECORD_FORMATS)


def test_start_copy_probes_extension_and_names_file_by_codec(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    # Stand in for the ffprobe subprocess: the stream is AAC.
    monkeypatch.setattr(recording, "probe_capture_extension", lambda _url: "aac")
    recorder = RadioRecorder()
    dest = recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/stream",
        settings=RecordingSettings(format="copy", destination_root=str(tmp_path)),
    )
    assert dest.suffix == ".aac"
    recorder.stop()


@pytest.mark.parametrize(
    ("outcome", "suffix"), [("codec", ".aac"), ("unreadable", ".mka"), ("timeout", ".mka")]
)
def test_start_copy_handles_localized_probe_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog, outcome, suffix
) -> None:
    import logging
    import subprocess

    from quill.core.radio import recording_commands
    from quill.stability import safe_subprocess

    probes = []

    def probe(args, **kwargs):
        probes.append(args[0])
        assert kwargs["timeout"] == recording_commands._PROBE_TIMEOUT_SECONDS
        if outcome == "timeout":
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        # Simulate Windows' default legacy code page if the runner omits
        # encoding. A translated diagnostic must never abort Record Now.
        diagnostic = ("Аудио".encode() + b"\xff").decode(
            kwargs.get("encoding", "cp1252"), errors=kwargs.get("errors", "strict")
        )
        return subprocess.CompletedProcess(args, 0, "aac" if outcome == "codec" else "", diagnostic)

    monkeypatch.setattr(recording_commands, "find_ffprobe", lambda: "ffprobe")
    monkeypatch.setattr(subprocess, "run", probe)
    monkeypatch.setattr(safe_subprocess, "_run_killing_tree", probe)
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    caplog.set_level(logging.DEBUG, logger=recording_commands.__name__)
    recorder = RadioRecorder()
    try:
        dest = recorder.start(
            station_name="WXYZ",
            stream_url="https://example.com/recording-fixture",
            settings=RecordingSettings(format="copy", destination_root=str(tmp_path)),
        )
        assert dest.suffix == suffix
        assert probes == ["ffprobe"]
        assert all(
            "recording-fixture" not in record.getMessage()
            for record in caplog.records
            if record.name == recording_commands.__name__
        )
    finally:
        recorder.stop()


def test_apply_sound_enhancements_defaults_off_and_round_trips() -> None:
    assert RecordingSettings().apply_sound_enhancements is False
    settings = RecordingSettings(apply_sound_enhancements=True)
    assert RecordingSettings.from_dict(settings.to_dict()).apply_sound_enhancements is True


def test_save_and_load_settings_round_trip(tmp_path: Path) -> None:
    settings = RecordingSettings(format="ogg", bitrate_kbps=128)
    save_recording_settings(tmp_path, settings)
    reloaded = load_recording_settings(tmp_path)
    assert reloaded == settings


def test_load_settings_missing_file_returns_defaults(tmp_path: Path) -> None:
    assert load_recording_settings(tmp_path) == RecordingSettings()


# -- RadioRecorder (fake ffmpeg process, no real network/subprocess) -------


class _FakeProcess:
    """Stands in for subprocess.Popen: stays 'alive' until stop() is asked
    for gracefully (writes to stdin) or terminate() is called."""

    def __init__(self) -> None:
        self._alive = threading.Event()
        self._alive.set()
        self.stdin = _FakeStdin(self)
        self.stderr = None  # a real Popen has this; the drain thread reads it
        self.returncode = 0  # a real Popen exposes this; _monitor reads it post-wait
        self.terminated = False

    def poll(self) -> int | None:
        return None if self._alive.is_set() else 0

    def wait(self, timeout: float | None = None) -> int:
        deadline = time.monotonic() + (timeout or 30.0)
        while self._alive.is_set() and time.monotonic() < deadline:
            time.sleep(0.01)
        if self._alive.is_set():
            raise subprocess.TimeoutExpired(cmd="ffmpeg", timeout=timeout or 0)
        return 0

    def terminate(self) -> None:
        self.terminated = True
        self._alive.clear()


class _FakeStdin:
    def __init__(self, process: _FakeProcess) -> None:
        self._process = process

    def write(self, data: bytes) -> None:
        if data == b"q":
            self._process._alive.clear()

    def flush(self) -> None:
        pass


@pytest.fixture(autouse=True)
def _fake_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(recording, "find_ffmpeg", lambda: "ffmpeg")


def test_start_raises_when_ffmpeg_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(recording, "find_ffmpeg", lambda: None)
    recorder = RadioRecorder()
    with pytest.raises(RecordingError):
        recorder.start(
            station_name="WXYZ",
            stream_url="https://example.com/stream",
            settings=RecordingSettings(destination_root=str(tmp_path)),
        )


def test_start_launches_and_reports_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    states: list[tuple[bool, Path | None, str]] = []
    recorder = RadioRecorder(
        on_state_changed=lambda rec, dest, job_id: states.append((rec, dest, job_id))
    )
    dest = recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/stream",
        settings=RecordingSettings(destination_root=str(tmp_path)),
    )
    assert recorder.is_recording is True
    assert recorder.active_count == 1
    assert recorder.current_destination == dest
    assert len(states) == 1
    started, started_dest, started_job = states[0]
    assert (started, started_dest) == (True, dest)
    assert started_job  # a non-empty job id identifies the recording
    # active_jobs exposes the running recording by identity.
    jobs = recorder.active_jobs()
    assert len(jobs) == 1
    assert jobs[0].job_id == started_job
    assert jobs[0].destination == dest
    recorder.stop()
    time.sleep(0.05)
    assert recorder.is_recording is False


def test_start_threads_filter_graph_into_the_ffmpeg_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured: list[list[str]] = []

    def _fake_popen(args: list[str], **_kw: object) -> _FakeProcess:
        captured.append(args)
        return _FakeProcess()

    monkeypatch.setattr(recording.subprocess, "Popen", _fake_popen)
    recorder = RadioRecorder()
    recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/stream",
        settings=RecordingSettings(destination_root=str(tmp_path)),
        filter_graph="acompressor=threshold=-18dB",
    )
    recorder.stop()
    assert "-af" in captured[0]
    assert "acompressor=threshold=-18dB" in captured[0]


def test_concurrent_recordings_run_together_by_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Concurrent recording: the default cap is unlimited, so a second (and
    # third) start records alongside the first instead of being refused.
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    recorder = RadioRecorder()
    recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/one",
        settings=RecordingSettings(destination_root=str(tmp_path)),
    )
    recorder.start(
        station_name="Other",
        stream_url="https://example.com/two",
        settings=RecordingSettings(destination_root=str(tmp_path)),
    )
    assert recorder.active_count == 2
    urls = {j.stream_url for j in recorder.active_jobs()}
    assert urls == {"https://example.com/one", "https://example.com/two"}
    recorder.stop_all()
    time.sleep(0.05)
    assert recorder.is_recording is False


def test_start_refuses_past_the_concurrency_cap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # A positive cap holds the line: at the cap, another start raises the
    # dedicated RecordingLimitError (a RecordingError subclass).
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    settings = RecordingSettings(destination_root=str(tmp_path), max_concurrent_recordings=1)
    recorder = RadioRecorder()
    recorder.start(station_name="WXYZ", stream_url="https://example.com/one", settings=settings)
    with pytest.raises(RecordingLimitError):
        recorder.start(
            station_name="Other", stream_url="https://example.com/two", settings=settings
        )
    assert issubclass(RecordingLimitError, RecordingError)
    assert recorder.active_count == 1
    recorder.stop_all()


def test_stop_targets_one_recording_by_job_id(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # stop(job_id) stops exactly one recording; the other keeps running.
    monkeypatch.setattr(recording.subprocess, "Popen", lambda *a, **k: _FakeProcess())
    recorder = RadioRecorder()
    recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/one",
        settings=RecordingSettings(destination_root=str(tmp_path)),
    )
    recorder.start(
        station_name="Other",
        stream_url="https://example.com/two",
        settings=RecordingSettings(destination_root=str(tmp_path)),
    )
    first = next(j for j in recorder.active_jobs() if j.stream_url.endswith("/one"))
    recorder.stop(first.job_id)
    time.sleep(0.05)
    remaining = recorder.active_jobs()
    assert len(remaining) == 1
    assert remaining[0].stream_url.endswith("/two")
    recorder.stop_all()


def test_max_concurrent_recordings_round_trips_and_floors_at_zero() -> None:
    assert RecordingSettings().max_concurrent_recordings == 0
    settings = RecordingSettings(max_concurrent_recordings=3)
    assert RecordingSettings.from_dict(settings.to_dict()).max_concurrent_recordings == 3
    # A negative saved value coerces to unlimited (0), never below.
    coerced = RecordingSettings.from_dict({"max_concurrent_recordings": -5})
    assert coerced.max_concurrent_recordings == 0


def test_stop_is_a_noop_when_not_recording() -> None:
    recorder = RadioRecorder()
    recorder.stop()  # no raise
    assert recorder.is_recording is False


def test_reconnect_flags_only_for_http_and_when_enabled() -> None:
    from quill.core.radio.recording import build_record_command

    with_flags = build_record_command(
        "ffmpeg",
        "https://stream.example.com/live",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        reconnect_delay_max=10,
    )
    assert "-reconnect" in with_flags
    assert with_flags[with_flags.index("-reconnect_delay_max") + 1] == "10"

    disabled = build_record_command(
        "ffmpeg",
        "https://stream.example.com/live",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        reconnect_delay_max=0,
    )
    assert "-reconnect" not in disabled

    local_file = build_record_command(
        "ffmpeg",
        "C:/audio/local.mp3",
        Path("out.mp3"),
        format="mp3",
        bitrate_kbps=192,
        duration_seconds=60,
        reconnect_delay_max=10,
    )
    assert "-reconnect" not in local_file


def test_fatal_classification_only_terminal_codes() -> None:
    # A transient drop must NOT be classified fatal, so auto-reconnect kicks in.
    # 403 (rotating CDN token), 408/409, 5xx, and a bare EOF are transient.
    for transient in (
        "server returned 403 Forbidden",
        "HTTP error 403 Forbidden",
        "server returned 408 Request Timeout",
        "server returned 409 Conflict",
        "server returned 500 Internal Server Error",
        "Failed to reconnect to server",
        "End of file",
    ):
        assert recording_outcome.is_fatal([transient]) is False, transient
    # Genuinely gone / disk full is fatal (no point spending the attempt budget).
    for fatal in (
        "server returned 404 Not Found",
        "HTTP error 404 Not Found",
        "HTTP/1.1 410 Gone",
        "451 Unavailable For Legal Reasons",
        "No space left on device",
        "disk full",
    ):
        assert recording_outcome.is_fatal([fatal]) is True, fatal


def test_stderr_tail_cleared_on_recovery_so_stale_403_does_not_poison() -> None:
    # A 403 ffmpeg logged then recovered from (an Opening reconnect line) must
    # not linger in the tail and poison the verdict when the stream later dies
    # of an unrelated transient cause -- otherwise the recording would stop
    # instead of reconnecting.
    class _FakeStderr:
        def __init__(self, lines: list[bytes]) -> None:
            self._lines = iter(lines)

        def readline(self) -> bytes:
            return next(self._lines, b"")

        def close(self) -> None:
            pass

    class _FakeProcess:
        def __init__(self, lines: list[bytes]) -> None:
            self.stderr = _FakeStderr(lines)

    lines = [
        b"server returned 403 Forbidden\n",
        b"Opening 'https://cdn.example.com/live' for reading\n",
        b"size=    1024kB time=00:01:03.20 bitrate= 132.9kbits/s\n",
        b"Failed to reconnect to server\n",
        b"",
    ]
    recorder = RadioRecorder()
    job = _make_job(_FakeProcess(lines))
    recorder._drain_stderr(job)
    tail = list(job.stderr_tail)
    assert not recording_outcome.is_fatal(tail)
    assert any("Failed to reconnect" in line for line in tail)


def test_reconnect_settings_round_trip_and_clamps() -> None:
    from quill.core.radio.recording import RecordingSettings

    settings = RecordingSettings(
        reconnect_enabled=False, reconnect_max_attempts=7, reconnect_wait_seconds=30
    )
    loaded = RecordingSettings.from_dict(settings.to_dict())
    assert loaded.reconnect_enabled is False
    assert loaded.reconnect_max_attempts == 7
    assert loaded.reconnect_wait_seconds == 30
    # Old settings files without the keys read as sensible defaults.
    legacy = RecordingSettings.from_dict({"format": "mp3"})
    assert legacy.reconnect_enabled is True
    assert legacy.reconnect_max_attempts == 5
    assert legacy.reconnect_wait_seconds == 10
    # Nonsense clamps rather than exploding.
    weird = RecordingSettings.from_dict({"reconnect_max_attempts": -3, "reconnect_wait_seconds": 0})
    assert weird.reconnect_max_attempts == 0
    assert weird.reconnect_wait_seconds == 1


# -- end-of-recording report and Stop All reach (2026-10-19) ----------------


def test_stop_reports_finished_once_and_parts_never_say_saved(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core.radio import recording_report

    def _popen(args: list[str], **_k: object) -> _FakeProcess:
        Path(args[-1]).write_bytes(b"a" * 20_000)  # a real capture, not a header
        return _FakeProcess()

    monkeypatch.setattr(recording.subprocess, "Popen", _popen)
    states: list[tuple[bool, Path | None, str]] = []
    reports: list[recording_report.RecordingReport] = []
    done = threading.Event()

    def _finished(report: recording_report.RecordingReport) -> None:
        reports.append(report)
        done.set()

    recorder = RadioRecorder(
        on_state_changed=lambda rec, dest, job: states.append((rec, dest, job)),
        on_finished=_finished,
    )
    dest = recorder.start(
        station_name="WXYZ",
        stream_url="https://example.com/stream",
        settings=RecordingSettings(destination_root=str(tmp_path)),
        duration_minutes=190,
    )
    recorder.stop_all()
    assert done.wait(5)
    assert len(reports) == 1
    assert reports[0].how == recording_report.STOPPED
    assert reports[0].path == dest
    # The end-of-part state change carries no destination: "saved" is said
    # once, by the report, not every time a part lands.
    assert states[-1][0] is False and states[-1][1] is None


def test_waiting_count_lets_stop_all_reach_a_recording_between_reconnects() -> None:
    recorder = RadioRecorder()
    job = _make_job(_FakeProcess())
    recorder._reconnect_pending[job.job_id] = job
    assert recorder.active_count == 0
    assert recorder.waiting_count == 1
    recorder.stop_all()
    assert job.user_stopped is True


def test_an_empty_resumed_part_keeps_the_show_recorded_so_far(tmp_path: Path) -> None:
    # Before: a continuation that caught nothing said "saved nothing, no file
    # was kept" while part one sat on disk, never joined or mentioned.
    from quill.core.radio import recording_report

    part_one = tmp_path / "show.mp3"
    part_one.write_bytes(b"a" * 20_000)
    empty = tmp_path / "show (part 2).mp3"
    empty.write_bytes(b"")
    process = _FakeProcess()
    process._alive.clear()
    failures: list[tuple[str, str]] = []
    reports: list[recording_report.RecordingReport] = []
    recorder = RadioRecorder(
        on_capture_failed=lambda station, reason: failures.append((station, reason)),
        on_finished=reports.append,
    )
    job = _make_job(process)
    job.destination = job.final_destination = empty
    job.settings = RecordingSettings(destination_root=str(tmp_path), reconnect_enabled=False)
    recorder._parts[job.job_id] = [part_one]
    recorder._jobs[job.job_id] = job
    recorder._monitor(job)
    assert failures == []
    assert not empty.exists()
    assert [r.path for r in reports] == [part_one]
