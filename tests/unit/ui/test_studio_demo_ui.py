"""Record a Demonstration: the setup dialog, status, sounds mixer and the Studio flow.

Native controls only, driven without a screen, camera, microphone or FFmpeg:
every device and the task manager are doubles, so what is tested is what the
listener meets -- the privacy defaults, the spoken check gating Start, the
state column, the confirmations, and what Studio says while it records.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import wx

from quill.apps.studio_capture import StudioCaptureMixin
from quill.core.demo_recording import DemoPlan, SoundSource
from quill.core.studio_capture import CaptureTarget
from quill.stability.task_manager import CancellationToken, UiLifetimeToken
from quill.ui.studio_demo_dialog import DemoCallbacks, RecordDemoDialog, recordable

DESKTOP = CaptureTarget("desktop", "Full desktop (all displays)", (0, 0, 1920, 1080), device="t")
DISPLAY = CaptureTarget(
    "display",
    "Display 1: \\\\.\\DISPLAY1; 1920 by 1080; origin 0, 0; primary",
    (0, 0, 1920, 1080),
    device="\\\\.\\DISPLAY1",
)
EDGE = CaptureTarget(
    "window", "Edge - Microsoft Edge", (10, 10, 811, 611), 111, 222, application="msedge.exe"
)
ACTIVE = CaptureTarget("active_window", "Active window after the delay")


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _callbacks(**changes):
    calls = {"check": [], "test": [], "camera": [], "confirm": True}

    def check(plan, done):
        calls["check"].append((plan, done))

    values = dict(
        check=check,
        test=lambda plan, seconds: calls["test"].append((plan, seconds)),
        camera_check=lambda device, mirrored: calls["camera"].append((device, mirrored)),
        sounds=lambda: None,
        assign_keys=lambda: None,
        choose_program=lambda: ("program", 333, "vlc.exe"),
        list_targets=lambda: [DESKTOP, DISPLAY, EDGE],
        cameras=["Surface Camera Front"],
        microphones=["Microphone (Logi USB Headset)"],
        readers=[("jfw.exe", 444)],
        studio_pid=999,
        display_info=lambda bounds: ("\\\\.\\DISPLAY1", (0, 0, 1920, 1080)),
        confirm=lambda text, title: calls["confirm"],
        choose_folder=lambda parent, current: None,
    )
    values.update(changes)
    return DemoCallbacks(**values), calls


def _dialog(parent, tmp_path, **changes):
    callbacks, calls = _callbacks(**changes)
    dialog = RecordDemoDialog(
        parent, [DESKTOP, DISPLAY, EDGE, ACTIVE], callbacks, {}, str(tmp_path)
    )
    return dialog, calls


def _row(dialog, kind):
    return next(i for i, s in enumerate(dialog.sources) if s.kind == kind)


def test_only_window_display_and_desktop_are_offered(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path)
    try:
        assert [t.kind for t in dialog.targets] == ["desktop", "display", "window"]
        assert recordable([ACTIVE]) == []
        # A named window is the first choice when one exists.
        assert dialog.target.GetStringSelection() == EDGE.friendly_label
    finally:
        dialog.Destroy()


def test_sound_source_columns_use_dpi_aware_widths(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path)
    try:
        assert [dialog.source_list.GetColumnWidth(column) for column in range(3)] == [
            dialog.FromDIP(width) for width in (260, 140, 90)
        ]
    finally:
        dialog.Destroy()


def test_privacy_defaults_app_on_reader_mic_system_off(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path)
    try:
        states = {s.kind: s.enabled for s in dialog.sources}
        assert states == {
            "application": True,
            "system": False,
            "microphone": False,
            "screen_reader": False,
        }
        reader = dialog.sources[_row(dialog, "screen_reader")]
        assert reader.label == "JAWS speech" and reader.process_id == 444
        assert dialog.source_list.GetItemText(_row(dialog, "microphone"), 1) == "Left out"
        assert not dialog.camera_on.GetValue()
        assert not dialog.start_button.IsEnabled()
    finally:
        dialog.Destroy()


def test_space_toggles_state_and_reader_needs_confirmation(parent, tmp_path):
    dialog, calls = _dialog(parent, tmp_path)
    try:
        mic = _row(dialog, "microphone")
        dialog.source_list.Select(mic)
        dialog._toggle_source()
        assert dialog.sources[mic].enabled
        assert dialog.source_list.GetItemText(mic, 1) == "In the recording"
        reader = _row(dialog, "screen_reader")
        dialog.source_list.Select(reader)
        calls["confirm"] = False
        dialog.callbacks.confirm = lambda text, title: calls["confirm"]
        dialog._toggle_source()
        assert not dialog.sources[reader].enabled
        dialog.callbacks.confirm = lambda text, title: True
        dialog._toggle_source()
        assert dialog.sources[reader].enabled
    finally:
        dialog.Destroy()


def test_level_and_added_program(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path)
    try:
        dialog.source_list.Select(0)
        dialog.level.SetValue(-6)
        dialog._level_changed(None)
        assert dialog.sources[0].level_db == -6
        dialog._add_program(None)
        added = dialog.sources[-1]
        assert added.source_id == "added-vlc.exe" and added.enabled and added.process_id == 333
        assert dialog.remove.IsEnabled()
        dialog._remove_program(None)
        assert not any(s.source_id == "added-vlc.exe" for s in dialog.sources)
    finally:
        dialog.Destroy()


def test_plan_leaves_reader_out_of_system_sound(parent, tmp_path, monkeypatch):
    from quill.platform.windows import demo_audio

    # The fixture reader's pid is "running", whatever runs on this machine.
    monkeypatch.setattr(demo_audio, "alive", lambda pid: pid == 444)
    dialog, _ = _dialog(parent, tmp_path)
    try:
        system = _row(dialog, "system")
        dialog.source_list.Select(system)
        dialog._toggle_source()
        plan = dialog.build_plan()
        source = plan.source("system")
        assert source.exclude_process_id == 444 and source.exclude_name == "jfw.exe"
        assert plan.target_kind == "window" and plan.window_handle == 111
        assert plan.studio_process_id == 999
        assert plan.screen_reader == "jfw.exe"
    finally:
        dialog.Destroy()


def test_check_gates_start_and_any_change_makes_it_stale(parent, tmp_path):
    dialog, calls = _dialog(parent, tmp_path)
    try:
        dialog._check(None)
        plan, done = calls["check"][0]
        assert isinstance(plan, DemoPlan)
        done("Stop: something.", False)
        assert not dialog.start_button.IsEnabled()
        dialog._check(None)
        _plan, done = calls["check"][1]
        done("No problems found.", True)
        assert dialog.start_button.IsEnabled()
        assert dialog.checked_plan is not None
        assert dialog.summary.GetValue() == "No problems found."
        dialog.pointer.SetValue(False)
        dialog._stale(None)
        assert not dialog.start_button.IsEnabled()
        assert dialog.checked_plan is None
        assert "check again" in dialog.summary.GetValue().lower()
    finally:
        dialog.Destroy()


def test_invalid_folder_is_a_stop_without_running_the_check(parent, tmp_path):
    dialog, calls = _dialog(parent, tmp_path)
    try:
        dialog.folder.SetValue("relative\\folder")
        dialog._check(None)
        assert calls["check"] == []
        assert dialog.summary.GetValue().startswith("Stop:")
    finally:
        dialog.Destroy()


def test_camera_controls_follow_the_checkbox_and_check_button(parent, tmp_path):
    dialog, calls = _dialog(parent, tmp_path)
    try:
        assert not dialog.camera_panel.IsEnabled()
        dialog.camera_on.SetValue(True)
        dialog._camera_toggled(None)
        assert dialog.camera_panel.IsEnabled()
        dialog._camera_check(None)
        assert calls["camera"] == [("Surface Camera Front", False)]
        plan = dialog.build_plan()
        assert plan.camera.enabled and plan.camera.device == "Surface Camera Front"
    finally:
        dialog.Destroy()


def test_no_camera_keeps_it_off(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path, cameras=[])
    try:
        dialog.camera_on.SetValue(True)
        dialog._camera_toggled(None)
        assert "No camera was found" in dialog.summary.GetValue()
        assert not dialog.build_plan().camera.enabled
    finally:
        dialog.Destroy()


def test_studio_itself_never_becomes_a_source(parent, tmp_path):
    studio = CaptureTarget(
        "window", "QUILL Studio", (0, 0, 500, 500), 5, 999, application="python.exe"
    )
    callbacks, _ = _callbacks()
    dialog = RecordDemoDialog(parent, [studio], callbacks, {}, str(tmp_path))
    try:
        app = _row(dialog, "application")
        assert not dialog.sources[app].enabled
        dialog.source_list.Select(app)
        dialog._toggle_source()
        assert not dialog.sources[app].enabled
    finally:
        dialog.Destroy()


# -- status window and sounds mixer ---------------------------------------------------


def test_status_frame_updates_and_close_only_hides(wx_session_app):
    from quill.ui.studio_demo_status import RecordingStatusFrame

    calls = []
    frame = RecordingStatusFrame(
        None,
        status=lambda: "Recording, 00:00:05",
        pause=lambda: calls.append("pause"),
        marker=lambda: calls.append("marker"),
        mute=lambda: calls.append("mute"),
        speak_status=lambda: calls.append("status"),
        stop=lambda: calls.append("stop"),
        discard=lambda: calls.append("discard"),
        has_microphone=False,
    )
    try:
        assert frame.text.GetValue() == "Recording, 00:00:05"
        assert not frame.mute_button.IsEnabled()
        frame.set_paused(True)
        assert frame.pause_button.GetLabel() == "&Resume"
        frame.Close()
        assert not frame.IsShown()
    finally:
        frame.finish()


def test_mixer_mutes_sets_volume_and_moves_a_program(parent, monkeypatch):
    from quill.platform.windows import audio_routing, audio_sessions
    from quill.ui.studio_mixer import StudioMixerDialog

    session = audio_sessions.AudioSession(321, "vlc.exe", False, 0.8, 0.2)
    speakers = audio_routing.AudioDevice("{spk}", "Speakers", 0, True, True)
    headset = audio_routing.AudioDevice("{hs}", "Headset", 0)
    mic = audio_routing.AudioDevice("{mic}", "Microphone", 1, True, True)
    calls = []
    monkeypatch.setattr(audio_sessions, "list_sessions", lambda: [session])
    monkeypatch.setattr(
        audio_sessions, "set_process_mute", lambda pid, muted: calls.append(("mute", pid, muted))
    )
    monkeypatch.setattr(
        audio_sessions, "set_process_volume", lambda pid, level: calls.append(("vol", pid, level))
    )
    monkeypatch.setattr(
        audio_routing,
        "list_devices",
        lambda flow=0: [speakers, headset] if flow == audio_routing.RENDER else [mic],
    )
    monkeypatch.setattr(audio_routing, "app_output", lambda pid: "")
    monkeypatch.setattr(
        audio_routing, "set_app_output", lambda pid, device: calls.append(("card", pid, device))
    )
    monkeypatch.setattr(audio_routing, "input_level", lambda device: (0.5, False))
    monkeypatch.setattr(
        audio_routing,
        "set_default_device",
        lambda device, communications=False: calls.append(("default", device, communications)),
    )
    dialog = StudioMixerDialog(parent, announce=lambda _t: None)
    try:
        assert dialog.programs.GetItemText(0, 1) == "Yes, 80 percent"
        assert dialog.programs.GetItemText(0, 3) == "Windows default"
        dialog._toggle_mute()
        assert dialog.programs.GetItemText(0, 1) == "Muted"
        dialog.volume.SetValue(50)
        dialog._volume_changed(None)
        dialog.card.SetSelection(2)  # Headset
        dialog._card_changed(None)
        assert dialog.programs.GetItemText(0, 3) == "Headset"
        dialog.playback.Select(1)
        dialog._make_default(0, False)
        assert calls == [
            ("mute", 321, True),
            ("vol", 321, 0.5),
            ("card", 321, "{hs}"),
            ("default", "{hs}", False),
        ]
        assert dialog.recording.GetItemText(0, 2) == "50 percent"
    finally:
        dialog.Destroy()


# -- the Studio flow ----------------------------------------------------------------


class Tasks:
    def __init__(self):
        self.jobs = []

    def submit(self, name, work, **kwargs):
        self.jobs.append((name, work, kwargs))
        return SimpleNamespace(cancellation_token=CancellationToken())


class Host(StudioCaptureMixin):
    def __init__(self, frame):
        self.frame = frame
        self._safe_mode = False
        self.spoken = []
        self.status = []
        self._task_manager = Tasks()
        self._capture_lifetime = UiLifetimeToken()
        self._protected_background_jobs = {}

    def _announce(self, text):
        self.spoken.append(text)

    def _set_status_quiet(self, text):
        self.status.append(text)

    _set_status = _set_status_quiet

    def _refresh_statusbar(self):
        pass

    def _restore_from_tray(self):
        pass

    def _update_tray_tooltip(self, _text):
        pass

    def _show_message_box(self, *_args):
        return wx.YES


class FakeRecorder:
    def __init__(self, *, reader=False, microphone=True):
        sources = [SoundSource("application", "Edge sound", "app", enabled=True)]
        if microphone:
            sources.append(SoundSource("microphone", "Microphone", "microphone", enabled=True))
        if reader:
            sources.append(SoundSource("screen_reader", "JAWS speech", "reader", enabled=True))
        self.plan = DemoPlan(
            "display", "Display 1", (0, 0, 10, 10), "C:\\x", sources=tuple(sources)
        )
        self.state = "recording"
        self.mic_muted = False
        self.markers = SimpleNamespace(markers=[], user_marks=[])
        self.marks = []

    def mark(self, label, failure=False, user=False):
        self.marks.append(label)
        self.markers.markers.append(label)
        if user:  # the person's own marks are the .cue's tracks (drop.md G5)
            self.markers.user_marks.append(label)
        return 62.0

    def set_microphone_muted(self, muted):
        if self.plan.source("microphone") is None:
            return False
        self.mic_muted = muted
        return True

    def status_line(self):
        return "Recording, 00:01:02."


def test_nothing_recording_is_said_plainly(parent):
    host = Host(parent)
    host.pause_demonstration()
    host.mark_demonstration()
    host.mute_demonstration()
    host.speak_demonstration_status()
    assert host.spoken == ["No demonstration is recording."] * 4


def test_marker_mute_and_status_are_spoken(parent):
    host = Host(parent)
    host._demo = FakeRecorder()
    host.mark_demonstration()
    host.mute_demonstration()
    host.speak_demonstration_status()
    assert host.spoken == [
        "Marker 1 at 1 minute 2 seconds.",
        "Microphone muted in the recording.",
        "Recording, 00:01:02.",
    ]
    assert host._demo.mic_muted


def test_while_reader_speech_is_recorded_only_failures_and_requests_speak(parent, monkeypatch):
    from quill.ui import sound_manager

    sounds = []
    monkeypatch.setattr(sound_manager, "post_sound", lambda event: sounds.append(event))
    host = Host(parent)
    host._demo = FakeRecorder(reader=True)
    host.mark_demonstration()
    host._demo_event("Microphone stopped: the device was disconnected.", True)
    host._demo_face("Your face left the camera view.")
    host.speak_demonstration_status()
    assert host.spoken == [
        "Microphone stopped: the device was disconnected.",
        "Recording, 00:01:02.",
    ]
    assert sounds == ["notification"]


def test_tray_offers_recording_controls_without_restoring(parent):
    host = Host(parent)
    host._menu_label = lambda label, _command: label
    host._keep_menu_ids = lambda *_ids: None
    menu = wx.Menu()
    host._append_demo_tray(menu)
    assert [i.GetItemLabelText() for i in menu.GetMenuItems() if not i.IsSeparator()] == [
        "Record a demonstration..."
    ]
    host._demo = FakeRecorder()
    menu = wx.Menu()
    host._append_demo_tray(menu)
    labels = [i.GetItemLabelText() for i in menu.GetMenuItems() if not i.IsSeparator()]
    assert labels[:2] == ["Stop and save the recording", "Pause recording"]


def test_recovery_notice_is_spoken_not_modal(parent, tmp_path, monkeypatch):
    import quill.apps.studio_demo_finish as studio_demo

    host = Host(parent)
    monkeypatch.setattr(studio_demo, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(host, "_demo_folders", lambda: [tmp_path])
    monkeypatch.setattr(studio_demo, "find_unfinished", lambda folders: [tmp_path / "x"])
    host._offer_demo_recovery()
    assert host.status == [
        f"Studio found an unfinished recording: An unfinished recording in {tmp_path.name}. "
        "Capture, Recover unfinished recordings finishes or discards it."
    ]


def test_microphone_lock_refusal_stops_the_start(parent, monkeypatch):
    from quill.core import dictation_owner

    class Lock:
        def __init__(self, *_a, **_k):
            pass

        def take(self):
            return "Quill Inkwell is dictating."

    monkeypatch.setattr(dictation_owner, "MicrophoneLock", Lock)
    host = Host(parent)
    plan = FakeRecorder().plan
    assert host._take_demo_microphone(plan) is False
    assert host.spoken == ["Quill Inkwell is dictating."]


def test_preferences_file_is_read_safely(parent, tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    (Path(tmp_path) / "studio-demo-recording.json").write_text("[1, 2]", encoding="utf-8")
    assert Host(parent)._demo_preferences() == {}


def test_picture_video_window_builds_a_plan_with_markers(parent, tmp_path):
    from PIL import Image

    from quill.ui.studio_picture_video import PictureVideoDialog

    picture = tmp_path / "cover.png"
    Image.new("RGB", (20, 20)).save(picture)
    sound = tmp_path / "Show 4.m4a"
    sound.write_bytes(b"x")
    (tmp_path / "Show 4.markers.txt").write_text("00:00:30.0  Part two\n", encoding="utf-8")
    dialog = PictureVideoDialog(
        parent, choose_file=lambda *_a: None, picture=str(picture), sound=str(sound)
    )
    try:
        assert dialog.chapters.IsEnabled() and dialog.chapters.GetValue()
        assert dialog.title_field.GetValue() == "Show 4"
        dialog.wave.SetValue(True)
        dialog.shape.SetSelection(1)
        plan = dialog.build_plan()
        assert plan.output.name == "Show 4 - video.mp4" and plan.shape == "square" and plan.wave
        assert plan.chapters[0].title == "Part two"
    finally:
        dialog.Destroy()


def test_a_whole_sound_card_can_be_added(parent, tmp_path):
    dialog, _ = _dialog(
        parent, tmp_path, choose_program=lambda: ("device", "{0.0.0.00000000}.{x}", "Speakers")
    )
    try:
        dialog._add_program(None)
        added = dialog.sources[-1]
        assert added.kind == "device" and added.label == "Everything playing on Speakers"
        assert added.device == "{0.0.0.00000000}.{x}" and added.enabled
    finally:
        dialog.Destroy()


def test_captions_and_transcript_are_saved_beside_a_recording(tmp_path):
    from quill.ui.audio_studio.captions_command import _save_beside

    spoken = []
    host = SimpleNamespace(_announce=spoken.append)
    segments = (
        SimpleNamespace(start_seconds=0.0, end_seconds=1.5, text="Hello and welcome."),
        SimpleNamespace(start_seconds=1.5, end_seconds=3.0, text="This is the demo."),
    )
    source = tmp_path / "Demo.mp4"
    source.write_bytes(b"x")
    (tmp_path / "Demo.srt").write_text("old", encoding="utf-8")
    _save_beside(host, SimpleNamespace(segments=segments), source)
    assert (tmp_path / "Demo.srt").read_text(encoding="utf-8") == "old"  # never replaced
    assert "Hello and welcome." in (tmp_path / "Demo (2).srt").read_text(encoding="utf-8")
    assert (tmp_path / "Demo.vtt").read_text(encoding="utf-8").startswith("WEBVTT")
    assert (tmp_path / "Demo.transcript.txt").read_text(encoding="utf-8") == (
        "Hello and welcome.\nThis is the demo.\n"
    )
    # Each file by the name it was given, and the folder (FUX-04).
    assert spoken == [f"Saved Demo (2).srt, Demo.vtt and Demo.transcript.txt in {tmp_path.name}."]


def test_picture_maker_keeps_every_turn_and_version(parent, tmp_path):
    from quill.ui.studio_picture_maker import PictureMakerDialog

    requests = []

    def request(turns, size, done, failed):
        requests.append((list(turns), size))
        done(tmp_path / f"v{len(requests)}.png", f"Description {len(requests)}")

    dialog = PictureMakerDialog(
        parent, request=request, make_video=lambda p: None, announce=lambda t: None
    )
    try:
        dialog._on_make(None)  # nothing typed: nothing sent
        assert requests == []
        dialog.words.SetValue("A warm podcast cover")
        dialog.shape.SetSelection(1)
        dialog._on_make(None)
        assert dialog.make.GetLabel() == "&Make the change"
        dialog.words.SetValue("Darker background")
        dialog._on_make(None)
        assert requests == [
            (["A warm podcast cover"], "square"),
            (["A warm podcast cover", "Darker background"], "square"),
        ]
        assert dialog.list.GetCount() == 2 and dialog.description.GetValue() == "Description 2"
        dialog.list.SetSelection(0)
        dialog._on_version(None)
        assert dialog.description.GetValue() == "Description 1"
    finally:
        dialog.Destroy()


def test_picture_request_refused_when_provider_cannot_draw(parent, monkeypatch):
    from quill.core import assistant_ai
    from quill.core.ai import model_manager

    host = Host(parent)
    monkeypatch.setattr(model_manager, "load_ai_enabled", lambda: True)
    monkeypatch.setattr(
        assistant_ai,
        "load_assistant_connection_settings",
        lambda: SimpleNamespace(provider="anthropic"),
    )
    failures = []
    host._request_picture(["A cover"], "square", lambda *_a: None, failures.append)
    assert failures == ["No picture was made."]
    assert "can't make pictures" in host.spoken[0]  # follows Choose Your AI (gap 9)


def test_go_live_window_builds_settings_and_gates_on_the_check(parent):
    from quill.core.streaming import StreamSettings, StreamSource
    from quill.ui.studio_go_live import GoLiveDialog

    sources = (
        StreamSource("microphone", "Microphone"),
        StreamSource("screen-reader", "Screen reader speech", is_screen_reader=True),
    )
    answers = {"confirm": False}
    checks = []
    dialog = GoLiveDialog(
        parent,
        StreamSettings(host="radio.example.org", sources=sources),
        "pw",
        check=lambda s, p, done: checks.append((s, p, done)),
        test=lambda s, p: None,
        confirm=lambda text, title: answers["confirm"],
    )
    try:
        dialog.list.Select(0)
        dialog.toggle()
        dialog.list.Select(1)
        dialog.toggle()  # refused: the screen reader stays out
        assert [s.on for s in dialog.sources] == [True, False]
        answers["confirm"] = True
        dialog.toggle()
        assert dialog.sources[1].on
        dialog.quality.SetSelection(0)  # Speech
        dialog._quality_changed(None)
        assert not dialog.bitrate.IsEnabled()
        settings = dialog.build()
        assert settings.host == "radio.example.org" and settings.effective.bitrate == 64
        dialog._on_check(None)
        _s, password, done = checks[0]
        assert password == "pw"
        done("Stop: something.", False)
        assert not dialog.go.IsEnabled()
        done("Fine.", True)
        assert dialog.go.IsEnabled() and dialog.checked is not None
        dialog.title_field.SetValue("Changed")
        dialog._stale(None)
        assert not dialog.go.IsEnabled()
    finally:
        dialog.Destroy()


def test_stream_check_and_mute_from_studio(parent):
    from quill.core.streaming import StreamSettings, StreamSource

    host = Host(parent)
    results = []
    settings = StreamSettings(
        host="h.example", sources=(StreamSource("microphone", "Mic", on=True),)
    )
    host._check_stream(settings, "", lambda text, ok: results.append((text, ok)))
    assert results[0][1] is False and "No password" in results[0][0]
    host.mute_broadcast()
    assert host.spoken[-1] == "Nothing is being broadcast."
    live = SimpleNamespace(
        mixer=SimpleNamespace(public_muted=False),
        set_public_muted=lambda muted: setattr(live.mixer, "public_muted", muted),
    )
    host._live = live
    host.mute_broadcast()
    assert live.mixer.public_muted and host.spoken[-1] == "Everything public is muted."


def test_a_reader_restarted_since_the_window_opened_is_excluded_by_name(
    parent, tmp_path, monkeypatch
):
    from quill.platform.windows import demo_audio

    monkeypatch.setattr(demo_audio, "alive", lambda pid: False)
    monkeypatch.setattr(demo_audio, "find_process", lambda name, avoid=0: 555)
    dialog, _ = _dialog(parent, tmp_path)
    try:
        dialog.source_list.Select(_row(dialog, "system"))
        dialog._toggle_source()
        source = dialog.build_plan().source("system")
        assert (source.exclude_process_id, source.exclude_name) == (555, "jfw.exe")
    finally:
        dialog.Destroy()


def test_microphone_channel_choice_reaches_the_plan(parent, tmp_path):
    dialog, _ = _dialog(parent, tmp_path)
    try:
        assert dialog.mic_channels.GetStringSelection() == "Both inputs mixed"
        dialog.mic_channels.SetSelection(1)
        mic = next(s for s in dialog.build_plan().sources if s.kind == "microphone")
        assert mic.channel_mode == "1"
    finally:
        dialog.Destroy()


# -- a live show: starting, failing, protected on close, and quitting on air -----------


class _LiveHost(Host):
    def _announce_settled(self, sentence, *, status=""):
        self.spoken.append(sentence)

    def _demo_quiet_start(self, _plan):
        pass


class _FakeStream:
    def __init__(self, *_args, fail=False, **kwargs):
        self.fail = fail
        self.stopped = 0
        self.archive_path = kwargs.get("archive_path", "")

    def start(self):
        if self.fail:
            raise OSError("refused")

    def stop(self):
        self.stopped += 1

    def status_line(self):
        return "On air."


def _go_live(host, monkeypatch, *, fail=False):
    from quill.core import storage
    from quill.core.streaming import StreamSettings
    from quill.platform.windows import credential_manager, live_stream
    from quill.ui import studio_live_status

    made = []

    def stream(*args, **kwargs):
        made.append(_FakeStream(*args, fail=fail, **kwargs))
        return made[-1]

    monkeypatch.setattr(credential_manager, "save_generic_credential", lambda *a, **k: None)
    monkeypatch.setattr(storage, "write_json_atomic", lambda *a, **k: None)
    monkeypatch.setattr(live_stream, "LiveStream", stream)
    monkeypatch.setattr(
        studio_live_status,
        "LiveStatusFrame",
        lambda **_k: SimpleNamespace(
            ShowWithoutActivating=lambda: None, finish=lambda: made.append("finished")
        ),
    )
    host._start_stream(StreamSettings(host="h.example"), "pw", {}, "ffmpeg")
    return made


def test_broadcast_cannot_start_twice_and_a_failed_start_stops_off_the_ui_thread(
    parent, monkeypatch
):
    host = _LiveHost(parent)
    made = _go_live(host, monkeypatch, fail=True)
    host.broadcast_live()  # still connecting
    assert host.spoken[-1] == "Studio is already going live."
    name, work, kwargs = host._task_manager.jobs[-1]
    assert name == "Go live"
    with pytest.raises(OSError):
        work()
    assert made[0].stopped == 1  # stopped by the worker, before the UI hears of it
    kwargs["on_failure"](None, OSError("refused"))
    assert made[0].stopped == 1 and not host._live_starting
    assert host.spoken[-1] == "Could not go live: refused"


def test_a_live_show_is_protected_from_close_until_it_stops(parent, monkeypatch):
    host = _LiveHost(parent)
    made = _go_live(host, monkeypatch)
    _name, work, kwargs = host._task_manager.jobs[-1]
    work()
    kwargs["on_success"](None, None)
    assert list(host._protected_background_jobs.values()) == ["Broadcasting live"]
    host.stop_broadcast()
    assert host._protected_background_jobs == {} and "finished" in made


def test_quitting_on_air_closes_the_status_window_and_hands_back_the_microphone(parent):
    host = _LiveHost(parent)
    stream, released, finished = _FakeStream(), [], []
    host._live = stream
    host._live_lock = SimpleNamespace(release=lambda: released.append(1))
    host._live_status = SimpleNamespace(finish=lambda: finished.append(1))
    host._protected_background_jobs["Broadcasting live"] = "Broadcasting live"
    host._stream_shutdown()
    assert (stream.stopped, released, finished) == (1, [1], [1])
    assert host._live is None and host._live_status is None and host._live_lock is None
    assert host._protected_background_jobs == {}


def test_make_a_video_asks_before_replacing_one_already_there(parent, tmp_path):
    from quill.core.picture_video import PictureVideoPlan

    out = tmp_path / "show - video.mp4"
    plan = PictureVideoPlan(tmp_path / "c.png", tmp_path / "s.m4a", out)
    host = Host(parent)
    assert host._picture_video_output(plan) is plan  # nothing there: no question
    out.write_bytes(b"old")
    for answer, expected in ((wx.ID_YES, out), (wx.ID_NO, tmp_path / "show - video (2).mp4")):
        host._show_message_box = lambda *_a, answer=answer: answer
        assert host._picture_video_output(plan).output == expected
    host._show_message_box = lambda *_a: wx.ID_CANCEL
    assert host._picture_video_output(plan) is None


def test_a_failed_screen_capture_is_spoken(parent, tmp_path):
    host = Host(parent)
    host._start_capture(DESKTOP, tmp_path, 0)
    host._task_manager.jobs[-1][2]["on_failure"](None, OSError("display gone"))
    assert host.spoken[-1] == "Capture did not complete: display gone"
    assert not host._capture_pending


# -- the actual result, kept (FUX-04) -------------------------------------------------


def test_a_screenshot_is_shown_and_kept_with_its_folder_never_spoken(parent, tmp_path):
    from quill.core import activity

    activity.LOG.clear()
    shot = tmp_path / "Captures" / "shot.png"
    host = Host(parent)
    host._start_capture(DESKTOP, tmp_path, 0)
    host._task_manager.jobs[-1][2]["on_success"](None, SimpleNamespace(path=shot, metadata={}))
    said = "Screenshot saved as shot.png in Captures; file decode verified."
    assert host.status[-1] == f"{said} Open Screenshot Inspector to review."
    assert host.spoken == []  # focus and speech stay with what is being captured
    assert activity.LOG.recent()[0].summary == said


def test_a_broadcast_copy_stays_findable_after_the_spoken_end(parent, monkeypatch, tmp_path):
    from quill.core import activity

    activity.LOG.clear()
    host = _LiveHost(parent)
    stream = _FakeStream(archive_path=str(tmp_path / "Shows" / "live.mkv"))
    host._live = stream
    host.stop_broadcast()
    _name, _work, kwargs = host._task_manager.jobs[-1]
    kwargs["on_success"](None, None)
    assert host.spoken[-1] == "Broadcast ended. A copy was saved."
    kept = activity.LOG.recent()[0]
    assert kept.summary == "Broadcast ended. Copy saved as live.mkv in Shows."
    assert kept.has(activity.OPEN_FOLDER.id)


def test_a_demonstration_result_stays_reachable_after_its_window(parent, monkeypatch, tmp_path):
    from quill.core import activity
    from quill.ui import studio_demo_result

    activity.LOG.clear()
    monkeypatch.setattr(
        studio_demo_result,
        "DemoResultDialog",
        lambda *_a, **_k: SimpleNamespace(GetTitle=lambda: "Demo", Destroy=lambda: None),
    )
    host = Host(parent)
    host._show_modal_dialog = lambda *_a: wx.ID_OK
    video = tmp_path / "Demos" / "demo.mp4"
    verification = SimpleNamespace(
        path=str(video), state="Verified", sentence="Saved demo.mp4. Verified.", checks=(),
        sha256="0",
    )  # fmt: skip
    host._show_demo_result(verification)
    kept = activity.LOG.recent()[0]
    assert kept.summary == "Saved demo.mp4. Verified." and kept.has(activity.OPEN_FOLDER.id)


def test_countdown_and_sound_track_changes_make_the_check_stale(parent, tmp_path):
    """The countdown and the separate-source WAVs are in the plan the Check approved."""
    import wx

    dialog, calls = _dialog(parent, tmp_path)
    try:

        def checked() -> None:
            dialog._check(None)
            _plan, done = calls["check"][-1]
            done("No problems found.", True)
            assert dialog.checked_plan is not None and dialog.start_button.IsEnabled()

        checked()
        dialog.countdown.SetValue(dialog.countdown.GetValue() + 1)
        dialog.countdown.ProcessEvent(
            wx.SpinEvent(wx.EVT_SPINCTRL.typeId, dialog.countdown.GetId())
        )
        assert dialog.checked_plan is None and not dialog.start_button.IsEnabled()

        checked()
        dialog.stems.SetSelection((dialog.stems.GetSelection() + 1) % dialog.stems.GetCount())
        dialog.stems.ProcessEvent(wx.CommandEvent(wx.EVT_CHOICE.typeId, dialog.stems.GetId()))
        assert dialog.checked_plan is None and not dialog.start_button.IsEnabled()
    finally:
        dialog.Destroy()
