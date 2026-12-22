"""Failed Studio demonstration start must not retain microphone ownership."""

from types import SimpleNamespace

import pytest

from quill.apps.studio_demo import StudioDemoMixin
from quill.platform.windows import screen_recorder


@pytest.mark.parametrize("discard_fails", [False, True])
def test_failed_demo_start_releases_microphone_and_allows_retry(monkeypatch, discard_fails):
    active = []
    devices = []

    class Recorder:
        def __init__(self, *_args, **_kwargs):
            self.first = not devices
            devices.append(self)

        def start(self):
            if self.first:
                raise RuntimeError("encoder unavailable")

        def discard(self):
            if discard_fails:
                raise RuntimeError("cleanup incomplete")

    def take(_plan):
        if active:
            return False
        lock = SimpleNamespace(release=lambda: active.pop())
        active.append(lock)
        return lock

    notices = []
    tasks = SimpleNamespace(
        submit=lambda _name, _work, *, on_success, **_kw: on_success(None, None)
    )
    host = SimpleNamespace(
        _take_demo_microphone=take,
        _release_demo_microphone=StudioDemoMixin._release_demo_microphone,
        _task_manager=tasks,
        _demo_cleanup=lambda _recorder: None,
        _demo_lifetime=lambda: None,
        _demo_protect=lambda _enabled: None,
        _demo_quiet_start=lambda _plan: None,
        _announce=notices.append,
        frame=SimpleNamespace(GetTitle=lambda: "Studio", SetTitle=lambda _title: None),
        _update_tray_tooltip=lambda _text: None,
        _open_demo_status=lambda: None,
        _demo_say=notices.append,
    )
    host._demo_start_failed = lambda *args: StudioDemoMixin._demo_start_failed(host, *args)
    plan = SimpleNamespace(
        screen=False,
        window_handle=None,
        countdown=0,
        source=lambda _kind: None,
        target_label="Test",
    )
    monkeypatch.setattr(screen_recorder, "DemoRecorder", Recorder)
    StudioDemoMixin._begin_demonstration(host, plan, "fake-ffmpeg", None)

    assert not active
    assert host._demo_lock is None
    assert not host._demo_busy
    assert notices[0].startswith("Recording could not start: encoder unavailable")
    assert ("cleanup incomplete" in notices[0]) is discard_fails

    StudioDemoMixin._begin_demonstration(host, plan, "fake-ffmpeg", None)
    assert len(devices) == 2
    assert host._demo is devices[1]
    assert active == [host._demo_lock]
    assert notices[-1] == "Recording started."
