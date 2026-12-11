import shutil
import subprocess
import time
from dataclasses import replace
from threading import Event

import pytest

from quill.core.capture_window_group import PAIR_CANVAS, WindowIdentity, WindowPair
from quill.core.quick_capture import QuickCaptureRequest, build_plan
from quill.core.studio_capture import CaptureTarget
from quill.platform.windows.isolated_capture import IsolatedFrame
from quill.platform.windows.isolated_capture_encoder import IsolatedWindowEncoder
from quill.platform.windows.isolated_capture_pair import IsolatedPairFeed

LEFT = WindowIdentity(1, 11, 11, "editor.exe")
RIGHT = WindowIdentity(2, 22, 22, "browser.exe")
OTHER = WindowIdentity(3, 33, 33, "mail.exe")
PAIR = WindowPair(LEFT, RIGHT, "Editor demo", "Browser preview")
RED = bytes((0, 0, 255, 255))
GREEN = bytes((0, 255, 0, 255))
BLACK = bytes((0, 0, 0, 255))
WIDTH, HEIGHT = 64, 32


def color_frame(color, size=(32, 32), stamp=1):
    return IsolatedFrame(color * (size[0] * size[1]), *size, stamp)


def pair_request(tmp_path):
    target = CaptureTarget("window", PAIR.left_label, (20, 10, 65, 99), LEFT.hwnd, LEFT.pid)
    return QuickCaptureRequest(
        "video", tmp_path, target, window=LEFT, pair=PAIR, pair_requested=True
    )


class Sources:
    def __init__(self):
        self.ids = {w.hwnd: w for w in (LEFT, RIGHT, OTHER)}
        self.frames = {LEFT: color_frame(RED), RIGHT: color_frame(GREEN)}
        self.hidden = set()
        self.opened = []
        self.closed = []
        self.status = []

    def open(self, identity):
        sources = self

        class Synthetic:
            closed = Event()

            def start(self):
                sources.opened.append(identity)

            def latest(self):
                return sources.frames.get(identity)

            def stop(self):
                self.closed.set()
                sources.closed.append(identity)

        return Synthetic()

    def pair(self, *, require_both=True, retired=None):
        return IsolatedPairFeed(
            PAIR,
            require_both=require_both,
            identify=self.ids.get,
            visible=lambda hwnd: hwnd not in self.hidden,
            make_feed=self.open,
            on_status=lambda message, _: self.status.append(message),
            canvas=(WIDTH, HEIGHT),
            retired=retired,
        )


def pixels(frame):
    assert (frame.width, frame.height) == (WIDTH, HEIGHT)
    middle = (HEIGHT // 2) * WIDTH
    indexes = (middle + WIDTH // 4, middle + 3 * WIDTH // 4)
    return tuple(frame.pixels[4 * i : 4 * (i + 1)] for i in indexes)


def test_checked_plan_has_a_fixed_canvas_and_cannot_fall_back(tmp_path):
    request = pair_request(tmp_path)
    plan = build_plan(request, recorder_pid=333)
    assert plan.isolated_window and plan.isolated_pair and not plan.isolated_group
    assert (plan.width, plan.height) == PAIR_CANVAS
    assert "left Editor demo; right Browser preview" in plan.target_label
    with pytest.raises(ValueError, match="two different windows"):
        build_plan(replace(request, pair=None, camera_device="Webcam"), recorder_pid=333)
    with pytest.raises(ValueError, match="No other source"):
        build_plan(request, recorder_pid=RIGHT.pid)
    with pytest.raises(ValueError, match="two different windows"):
        WindowPair(LEFT, LEFT, "One", "Same window")


def test_two_window_session_refuses_to_open_without_experiment_enabled(tmp_path, monkeypatch):
    from quill.core.demo_recording import DemoRecordingError
    from quill.platform.windows import quick_capture

    monkeypatch.setattr(quick_capture.sys, "platform", "win32")
    with pytest.raises(DemoRecordingError, match="Preferences, Experimental"):
        quick_capture.QuickCaptureSession(pair_request(tmp_path))


def test_both_must_supply_pixels_before_initial_recording():
    sources = Sources()
    right = sources.frames.pop(RIGHT)
    with pytest.raises(RuntimeError, match="Restore the right"):
        sources.hidden.add(RIGHT.hwnd)
        sources.pair().start()
    assert sources.closed == [LEFT]
    sources.hidden.clear()
    feed = sources.pair()
    feed.start()
    assert feed.latest() is None
    sources.frames[RIGHT] = right
    assert pixels(feed.latest()) == (RED, GREEN)


def test_minimizing_resizing_and_replacing_one_window_never_shifts_the_other():
    sources = Sources()
    retired = set()
    feed = sources.pair(retired=retired)
    feed.start()
    assert pixels(feed.latest()) == (RED, GREEN)
    # The right window can resize without changing the input canvas.
    sources.frames[RIGHT] = color_frame(GREEN, (24, 36), 2)
    assert pixels(feed.latest()) == (RED, GREEN)
    sources.hidden.add(LEFT.hwnd)
    assert pixels(feed.latest()) == (BLACK, GREEN)
    assert sources.status == ["Left window unavailable; its slot is black."]
    sources.hidden.clear()
    assert pixels(feed.latest()) == (BLACK, GREEN)  # no stale pre-minimize picture
    sources.frames[LEFT] = color_frame(RED, stamp=2)
    assert pixels(feed.latest()) == (RED, GREEN)
    assert sources.status[-1] == "Left window resumed."
    sources.ids[RIGHT.hwnd] = replace(OTHER, hwnd=RIGHT.hwnd)
    assert pixels(feed.latest()) == (RED, BLACK)
    assert RIGHT in retired
    # Even a later matching snapshot is not permission to reopen a retired slot.
    sources.ids[RIGHT.hwnd] = RIGHT
    feed.stop()
    after_hide = sources.pair(require_both=False, retired=retired)
    after_hide.start()
    assert pixels(after_hide.latest()) == (RED, BLACK)
    assert sources.opened == [LEFT, RIGHT, LEFT]
    sources.ids.pop(LEFT.hwnd)
    assert pixels(after_hide.latest()) == (BLACK, BLACK)
    after_hide.stop()


def test_hide_both_slots_through_shared_recorder_and_verify_saved_pixels(tmp_path, monkeypatch):
    from quill.core.demo_recording_ffmpeg import Capabilities
    from quill.platform.windows.screen_recorder import DemoRecorder

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None or shutil.which("ffprobe") is None:
        pytest.skip("requires ffmpeg and ffprobe")
    source = Sources()
    request = pair_request(tmp_path)
    plan = replace(
        build_plan(request, recorder_pid=333),
        bounds=(0, 0, WIDTH, HEIGHT),
        fps=15,
        keep_awake=False,
    )
    retired = set()

    def encoder(folder):
        return IsolatedWindowEncoder(
            ffmpeg,
            plan,
            folder / "video.mkv",
            identity=LEFT,
            encoder="libx264",
            feed=source.pair(require_both=not source.opened, retired=retired),
        )

    monkeypatch.setattr(DemoRecorder, "_displays_unchanged", lambda *_a, **_kw: True)
    recorder = DemoRecorder(
        plan,
        ffmpeg=ffmpeg,
        caps=Capabilities(encoders=frozenset({"libx264", "aac"})),
        on_event=lambda *_: None,
        isolated_screen=encoder,
    )
    recorder.open_sources()
    recorder.start()
    try:
        time.sleep(0.48)
        recorder.set_picture_hidden(True)
        time.sleep(0.48)
        # Source went away while hidden; it must not reopen as a different app.
        source.ids[LEFT.hwnd] = replace(OTHER, hwnd=LEFT.hwnd)
        recorder.set_picture_hidden(False)
        time.sleep(0.48)
        # Pause and resume must not re-admit a slot retired by identity loss.
        recorder.pause()
        source.ids[LEFT.hwnd] = LEFT
        recorder.resume()
        time.sleep(0.48)
    finally:
        result = recorder.finish(require_screen_closed=True)
    assert recorder.output.exists(), result
    decoded = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(recorder.output),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    ).stdout

    def channel(rgb):
        return (
            "black"
            if max(rgb) < 22
            else ("red" if rgb[0] > 220 else ("green" if rgb[1] > 220 else "other"))
        )

    offset = (HEIGHT // 2) * WIDTH
    states = []
    for step in range(0, len(decoded), WIDTH * HEIGHT * 3):
        state = tuple(
            channel(decoded[step + 3 * i : step + 3 * i + 3])
            for i in (offset + WIDTH // 4, offset + 3 * WIDTH // 4)
        )
        if not states or state != states[-1]:
            states.append(state)
    assert states == [("red", "green"), ("black", "black"), ("black", "green")]
    assert source.opened == [LEFT, RIGHT, RIGHT, RIGHT]


def test_with_the_setting_on_a_two_window_session_passes_the_gate(tmp_path, monkeypatch):
    from dataclasses import replace

    from quill.core.demo_recording import DemoRecordingError
    from quill.platform.windows import quick_capture

    monkeypatch.setattr(quick_capture.sys, "platform", "win32")
    monkeypatch.setattr(quick_capture, "find_ffmpeg", lambda: "")
    request = replace(pair_request(tmp_path), window_recording=True)
    with pytest.raises(DemoRecordingError, match="FFmpeg"):  # past the experiment gate
        quick_capture.QuickCaptureSession(request)
