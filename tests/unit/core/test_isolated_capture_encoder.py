import shutil
import subprocess
import threading
import time

import pytest

from quill.core.capture_window_group import WindowIdentity
from quill.core.demo_recording import DemoPlan
from quill.platform.windows.isolated_capture import IsolatedFrame
from quill.platform.windows.isolated_capture_encoder import (
    IsolatedWindowEncoder,
    isolated_capture_command,
)


def test_command_never_uses_window_title_or_desktop_inputs(tmp_path):
    plan = DemoPlan("window", "Private title", (0, 0, 32, 24), str(tmp_path))
    args = isolated_capture_command(
        "ffmpeg", plan, tmp_path / "take.mkv", width=32, height=24, encoder="libx264"
    )
    assert args[args.index("-i") + 1] == "pipe:0"
    assert all(name not in args for name in ("Private title", "desktop", "gdigrab", "ddagrab"))


def test_synthetic_isolated_frame_reaches_a_playable_file(tmp_path):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("requires ffmpeg")
    plan = DemoPlan("window", "Test source", (0, 0, 32, 24), str(tmp_path), fps=15)
    output = tmp_path / "take.mkv"

    class SyntheticFeed:
        def __init__(self):
            self.closed = threading.Event()

        def start(self):
            pass

        def latest(self):
            if not self.closed.is_set():
                return IsolatedFrame(bytes((0, 0, 255, 255)) * (32 * 24), 32, 24, 1)
            return None

        def stop(self):
            self.closed.set()

    identity = WindowIdentity(1, 2, 3, "synthetic.exe")
    recorder = IsolatedWindowEncoder(
        ffmpeg, plan, output, identity=identity, encoder="libx264", feed=SyntheticFeed()
    )
    recorder.launch()
    time.sleep(0.4)
    assert recorder.stop() == 0, recorder.tail
    result = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(output),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    assert len(result.stdout) == 32 * 24 * 3
    assert result.stdout[0] > 220 and result.stdout[1] < 20 and result.stdout[2] < 20


def test_group_pipeline_encodes_two_approved_windows_and_black_outside(tmp_path):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("requires ffmpeg")
    from quill.core.capture_window_group import WindowGroup
    from quill.platform.windows.isolated_capture_group import IsolatedGroupFeed

    plan = DemoPlan("window", "Synthetic group", (0, 0, 32, 24), str(tmp_path), fps=15)
    output = tmp_path / "group.mkv"
    red = WindowIdentity(1, 11, 1, "code.exe")
    green = WindowIdentity(2, 12, 2, "code.exe")
    unrelated = WindowIdentity(3, 13, 3, "outlook.exe")
    identities = {w.hwnd: w for w in (red, green, unrelated)}
    focus = [red.hwnd]
    opened = []

    class SyntheticFeed:
        def __init__(self, identity):
            self.identity = identity
            self.closed = threading.Event()

        def start(self):
            opened.append(self.identity.hwnd)

        def latest(self):
            rgb = (0, 0, 255, 255) if self.identity == red else (0, 255, 0, 255)
            return IsolatedFrame(bytes(rgb) * (32 * 24), 32, 24, 1)

        def stop(self):
            self.closed.set()

    feed = IsolatedGroupFeed(
        WindowGroup((red, green)),
        identify=identities.get,
        foreground=lambda: focus[0],
        make_feed=SyntheticFeed,
    )
    recorder = IsolatedWindowEncoder(
        ffmpeg, plan, output, identity=red, encoder="libx264", feed=feed
    )
    recorder.launch()
    time.sleep(0.28)
    focus[0] = unrelated.hwnd
    time.sleep(0.28)
    focus[0] = green.hwnd
    time.sleep(0.28)
    assert recorder.stop() == 0, recorder.tail
    result = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(output),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    frame_bytes = 32 * 24 * 3
    first_pixels = [
        tuple(result.stdout[i : i + 3]) for i in range(0, len(result.stdout), frame_bytes)
    ]
    assert any(r > 220 and g < 20 and b < 20 for r, g, b in first_pixels)
    assert any(max(rgb) < 20 for rgb in first_pixels)
    assert any(r < 20 and g > 220 and b < 20 for r, g, b in first_pixels)
    assert opened == [red.hwnd, green.hwnd]


def test_stop_leaves_the_log_to_a_reader_still_draining_diagnostics(tmp_path):
    """The stderr reader owns the log (#3421): stop must not close it under it."""
    from unittest.mock import Mock

    plan = DemoPlan("window", "Test source", (0, 0, 32, 24), str(tmp_path), fps=15)
    feed = Mock()
    recorder = IsolatedWindowEncoder(
        "ffmpeg",
        plan,
        tmp_path / "take.mkv",
        identity=WindowIdentity(1, 2, 3, "synthetic.exe"),
        encoder="libx264",
        feed=feed,
    )
    recorder.child = Mock(wait=Mock(return_value=0), poll=Mock(return_value=0))
    log = Mock()
    recorder._log = log
    release = threading.Event()
    reader = threading.Thread(target=release.wait, args=(10,), daemon=True)
    reader.start()
    recorder._threads.append(reader)
    try:
        assert recorder.stop(timeout=0.1) == 0
        log.close.assert_not_called()
        assert recorder._log is log
    finally:
        release.set()
        reader.join(2)
