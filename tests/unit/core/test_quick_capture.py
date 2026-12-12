from pathlib import Path

import pytest

from quill.core.demo_recording import SoundSource
from quill.core.quick_capture import QuickCaptureRequest, build_plan
from quill.core.studio_capture import CaptureTarget

FOLDER = Path.cwd()
DISPLAY = CaptureTarget("display", "Display 1", (0, 0, 1920, 1080), device="display1")
WINDOW = CaptureTarget("window", "Work", (50, 50, 900, 800), 15, 134, application="code.exe")
READER = SoundSource(
    "screen_reader",
    "JAWS",
    "reader",
    True,
    process_id=17,
    process_name="jfw.exe",
    process_created=50,
)


def test_video_only_never_adds_audio_even_with_stale_selections():
    plan = build_plan(
        QuickCaptureRequest("video", FOLDER, DISPLAY, True, reader_audio=READER), recorder_pid=99
    )
    assert plan.screen and not plan.has_sound_track


def test_audio_only_does_not_inherit_stale_video_target():
    plan = build_plan(QuickCaptureRequest("audio", FOLDER, WINDOW, True), recorder_pid=99)
    assert not plan.screen
    assert plan.has_sound_track
    assert [source.kind for source in plan.enabled_sources()] == ["microphone"]


def test_window_mode_refuses_rather_than_falling_back():
    with pytest.raises(ValueError, match="No other source"):
        build_plan(QuickCaptureRequest("video", FOLDER, WINDOW), recorder_pid=99)


def test_same_process_is_not_used_as_app_and_screen_reader():
    impersonating_app = SoundSource(
        "application",
        "same process",
        "app",
        True,
        process_id=17,
        process_name="jfw.exe",
        process_created=50,
    )
    with pytest.raises(ValueError, match="twice"):
        build_plan(
            QuickCaptureRequest(
                "audio", FOLDER, application_audio=(impersonating_app,), reader_audio=READER
            ),
            recorder_pid=99,
        )


def test_reader_capture_is_explicit_and_does_not_follow_restarts():
    with pytest.raises(ValueError, match="Choose a microphone"):
        build_plan(QuickCaptureRequest("audio", FOLDER), recorder_pid=99)
    plan = build_plan(
        QuickCaptureRequest("both", FOLDER, DISPLAY, reader_audio=READER), recorder_pid=99
    )
    assert plan.source("screen_reader").process_created == 50
    assert not plan.source("screen_reader").follow_restarts


def test_broad_audio_cannot_enter_process_loopback_request():
    broad = SoundSource("system", "All sound", "system", True)
    with pytest.raises(ValueError, match="individual process"):
        build_plan(
            QuickCaptureRequest("audio", FOLDER, application_audio=(broad,)), recorder_pid=99
        )


def test_desktop_keeps_reviewed_display_topology():
    desktop = CaptureTarget(
        "desktop", "Full desktop", (0, 0, 1920, 1080), device="reviewed topology"
    )
    plan = build_plan(QuickCaptureRequest("video", FOLDER, desktop), recorder_pid=99)
    assert plan.display_device == "reviewed topology"
    assert plan.target_kind == "desktop"


def test_privacy_frame_command_has_no_physical_capture_input():
    from quill.core.demo_recording_ffmpeg import screen_capture_command

    plan = build_plan(QuickCaptureRequest("video", FOLDER, DISPLAY), recorder_pid=99)
    command = screen_capture_command(
        "ffmpeg", plan, FOLDER / "black.mkv", backend="privacy", encoder="libx264"
    )
    assert command[command.index("-i") + 1] == "color=c=black:s=1920x1080:r=30"
    assert not {"desktop", "ddagrab", "gdigrab"} & set(command)
    assert "-an" in command


def test_screen_remains_hidden_if_display_identity_is_stale():
    from threading import RLock
    from types import SimpleNamespace

    from quill.core.demo_recording import DemoRecordingError
    from quill.platform.windows.screen_recorder import DemoRecorder

    calls = []
    recorder = SimpleNamespace(
        _lock=RLock(),
        state="recording",
        plan=SimpleNamespace(screen=True),
        picture_hidden=True,
        _displays_unchanged=lambda **_: False,
        _close_segment=lambda: calls.append("closed"),
    )
    with pytest.raises(DemoRecordingError, match="screen stays hidden"):
        DemoRecorder.set_picture_hidden(recorder, False)
    assert recorder.picture_hidden
    assert not calls


def test_camera_only_video_never_chooses_a_display_or_adds_an_audio_track():
    plan = build_plan(
        QuickCaptureRequest("video", FOLDER, camera_device="USB camera"), recorder_pid=99
    )
    assert plan.has_picture and plan.camera_fills and not plan.screen
    assert plan.camera.device == "USB camera"
    assert not plan.has_sound_track
    assert not plan.camera.face_alerts


def test_camera_inset_is_separate_from_screen_and_microphone_selections():
    plan = build_plan(
        QuickCaptureRequest(
            "both", FOLDER, DISPLAY, True, camera_device="USB camera", camera_mirrored=True
        ),
        recorder_pid=99,
    )
    assert plan.screen and plan.has_sound_track and not plan.camera_fills
    assert plan.camera.enabled and plan.camera.mirrored
    assert (plan.camera.position, plan.camera.size_percent) == ("bottom right", 25)


def test_audio_mode_cannot_keep_stale_camera_or_screen_preferences():
    plan = build_plan(
        QuickCaptureRequest("audio", FOLDER, DISPLAY, True, camera_device="USB camera"),
        recorder_pid=99,
    )
    assert not plan.screen and not plan.camera.enabled and not plan.has_picture


def test_stop_notification_is_between_capture_close_and_file_finalize(monkeypatch):
    from types import SimpleNamespace

    from quill.platform.windows import screen_recorder

    order = []
    recorder = SimpleNamespace(
        stop_capture=lambda **options: order.append(("closed", options["require_screen_closed"])),
        work=FOLDER,
        ffmpeg="ffmpeg",
        caps=None,
        _dropped=0,
    )
    monkeypatch.setattr(
        screen_recorder, "finalize", lambda *_args, **_kwargs: order.append("saved")
    )
    screen_recorder.DemoRecorder.finish(
        recorder,
        require_screen_closed=True,
        on_stopped=lambda: order.append("stop cue"),
    )
    assert order == [("closed", True), "stop cue", "saved"]


def test_microphone_channels_and_sound_reach_the_recorded_source():
    """drop.md G1 and G2: what Capture's microphone row says is what records."""
    from quill.core.demo_recording_session import plan_from_dict, plan_to_dict
    from quill.core.mic_processing import MicProcessing

    sound = MicProcessing(gain_db=6.0, compressor=True)
    plan = build_plan(
        QuickCaptureRequest(
            "audio",
            FOLDER,
            microphone=True,
            microphone_device="USB Interface",
            microphone_endpoint="{endpoint}",
            require_named_microphone=True,
            microphone_channels="2",
            microphone_processing=sound,
        ),
        recorder_pid=99,
    )
    (mic,) = plan.sources
    assert mic.channel_mode == "2" and mic.processing == sound
    # A recovered or resumed plan keeps the microphone's sound.
    assert plan_from_dict(plan_to_dict(plan)).sources[0].processing == sound


def test_an_unknown_channel_choice_records_both_inputs_mixed():
    plan = build_plan(
        QuickCaptureRequest(
            "audio", FOLDER, microphone=True, microphone_device="Mic", microphone_channels="3"
        ),
        recorder_pid=99,
    )
    assert plan.sources[0].channel_mode == "mix" and plan.sources[0].processing is None


def test_system_audio_requires_its_own_opt_in_and_discloses_speech():
    from quill.core.demo_recording import summary

    request = QuickCaptureRequest("audio", FOLDER, microphone=True, system_audio=True)
    plan = build_plan(request, recorder_pid=99)
    assert [s.kind for s in plan.enabled_sources()] == ["microphone", "system"]
    assert "may be heard" in summary(plan, [])
    assert plan.source("system").exclude_process_id == 0
    video = QuickCaptureRequest("video", FOLDER, DISPLAY, system_audio=True)
    assert not build_plan(video, recorder_pid=99).has_sound_track


@pytest.mark.parametrize("extra", [{"reader_audio": READER}, {"application_audio": (READER,)}])
def test_system_audio_never_silently_overlaps_an_individual_source(extra):
    with pytest.raises(ValueError, match="either All system audio"):
        build_plan(
            QuickCaptureRequest("audio", FOLDER, system_audio=True, **extra), recorder_pid=99
        )
