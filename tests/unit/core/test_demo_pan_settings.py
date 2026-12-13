"""Stereo placement cannot enable a source or change recording routes."""

from dataclasses import replace

import pytest

from quill.core.demo_pan import PanSettings, apply_pan, pan_filter, pan_gains, pan_matrix
from quill.core.demo_recording import DemoPlan, DemoRecordingError, SoundSource, validate_plan
from quill.core.demo_recording_ffmpeg import AudioInput, finish_segment_command
from quill.core.demo_recording_session import SessionRecord, plan_from_dict, plan_to_dict

APP = SoundSource(
    "application",
    "App",
    "app",
    enabled=True,
    track=2,
    level_db=-5,
    process_id=123,
    process_path="private path",
    process_file_id="private id",
)
MIC = SoundSource("microphone", "Mic", "mic", enabled=True, track=2)
DISABLED = SoundSource("system", "All system audio", "system", enabled=False, track=7)
OTHER = SoundSource("screen_reader", "Reader", "reader", enabled=True, pan=78)


def _plan(tmp_path, sources):
    return DemoPlan(
        target_kind="display",
        target_label="Display",
        bounds=(0, 0, 640, 360),
        folder=str(tmp_path),
        sources=sources,
    )


def test_pan_changes_only_position_and_uses_export_track_numbering():
    sources = (OTHER, DISABLED, APP, MIC)
    settings = PanSettings(
        sources={"mic": 53, "app": -94, "system": 30},
        tracks={2: 75, 3: -42},
    )
    assert apply_pan(sources, None) == sources
    individually = apply_pan(sources, settings)
    assert individually == (
        OTHER,
        replace(DISABLED, pan=30),
        replace(APP, pan=-94),
        replace(MIC, pan=53),
    )
    assert apply_pan(sources, replace(settings, by_track=True)) == (
        replace(OTHER, pan=-42),
        DISABLED,
        replace(APP, pan=75),
        replace(MIC, pan=75),
    )
    assert not individually[1].enabled


def test_pan_survives_recovery_without_mic_consent_or_private_identity(tmp_path):
    plan = _plan(tmp_path, (replace(APP, pan=-99), replace(MIC, pan=71)))
    session = SessionRecord(plan_to_dict(plan), str(tmp_path / "test.mp4"), "now")
    session.save(tmp_path)
    data = SessionRecord.load(tmp_path).plan
    assert "process_path" not in data["sources"][0]
    assert "process_file_id" not in data["sources"][0]
    assert "enabled" not in data["sources"][1]
    app, mic = plan_from_dict(data).sources
    assert (app.pan, mic.pan, mic.enabled) == (-99, 71, False)
    del data["sources"][0]["pan"]
    assert plan_from_dict(data).sources[0].pan == 0


@pytest.mark.parametrize("bad", [True, None, "50", -101, 101, 3.5])
def test_invalid_position_refused_for_new_recording_recovers_as_center(tmp_path, bad):
    plan = _plan(tmp_path, (replace(MIC, pan=bad),))
    with pytest.raises(DemoRecordingError, match="stereo position"):
        validate_plan(plan)
    with pytest.raises(ValueError):
        pan_filter(bad)
    assert plan_from_dict(plan_to_dict(plan)).sources[0].pan == 0


def test_center_preserves_stereo_and_preview_matches_render():
    assert pan_matrix(0) == (1, 0, 0, 1)
    assert pan_filter(0) == ""
    assert pan_gains(-50) == (1, 0.5)
    assert pan_gains(100) == (0, 1)
    assert pan_matrix(-100) == (0.5, 0.5, 0, 0)
    assert pan_matrix(100) == (0, 0, 0.5, 0.5)
    for position in range(-100, 101):
        ll, lr, rl, rr = pan_matrix(position)
        assert (ll + lr, rl + rr) == pytest.approx((
            1 - max(position, 0) / 100,
            1 + min(position, 0) / 100,
        ))


def test_video_finish_positions_only_chosen_input_before_mixing(tmp_path):
    command = finish_segment_command(
        "ffmpeg",
        _plan(tmp_path, (MIC, APP)),
        tmp_path / "video.mkv",
        tmp_path / "clip.mp4",
        sources=[
            AudioInput(tmp_path / "mic.wav", 0, 0),
            AudioInput(tmp_path / "app.wav", -5, 0.1, pan=-33),
        ],
        camera=None,
        camera_offset=0,
        duration=1,
        encoder="libx264",
    )
    graph = command[command.index("-filter_complex") + 1]
    assert graph.count("pan=stereo") == 1
    assert f"volume=-5.0dB,{pan_filter(-33)}" in graph
    assert graph.index("adelay=100") < graph.index("pan=stereo") < graph.index("amix=")
