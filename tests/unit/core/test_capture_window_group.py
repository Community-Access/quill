from types import SimpleNamespace

import pytest

from quill.core.capture_window_group import WindowGroup, WindowIdentity
from quill.platform.windows.isolated_capture import IsolatedWindowFeed


def window(hwnd=3, pid=7, creation=50.0, path=r"C:\Code\Code.exe"):
    return WindowIdentity(hwnd, pid, creation, path)


def test_group_does_not_admit_an_unapproved_new_window():
    assert not WindowGroup((window(),)).allows(window(hwnd=4))


def test_opt_in_admits_new_windows_only_for_the_same_process_instance():
    group = WindowGroup((window(),), include_new=True)
    assert group.allows(window(hwnd=4))
    assert not group.allows(window(hwnd=4, pid=8))
    assert not group.allows(window(hwnd=4, creation=51))
    assert not group.allows(window(hwnd=4, path=r"C:\Other\Code.exe"))


def test_reused_handle_does_not_acquire_stale_permission():
    approved = WindowGroup((window(), window(hwnd=4, pid=8)), include_new=True)
    assert not approved.allows(window(hwnd=3, pid=8))


def test_group_rejects_executable_lookalikes():
    with pytest.raises(ValueError, match="same identified"):
        WindowGroup((window(), window(hwnd=4, path=r"C:\Other\Code.exe")))


class MockProvider:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.handlers = {}
        self.stop_count = 0

    def event(self, fun):
        self.handlers[fun.__name__] = fun
        return fun

    def start_free_threaded(self):
        return self

    def is_finished(self):
        return False

    def stop(self):
        self.stop_count += 1


def test_isolated_provider_only_gets_hwnd_and_has_no_desktop_fallback():
    providers = []

    def provider(**kwargs):
        result = MockProvider(**kwargs)
        providers.append(result)
        return result

    target = window()
    feed = IsolatedWindowFeed(target, identify=lambda hwnd: target, provider=provider)
    feed.start()
    assert providers[0].kwargs == {"window_hwnd": target.hwnd, "secondary_window": False}
    feed.stop()
    assert providers[0].stop_count == 1
    assert feed.latest() is None


def test_feed_rejects_reused_handle_before_it_opens_the_provider():
    def not_called(**_kwargs):
        pytest.fail("A stale handle must not open capture")

    feed = IsolatedWindowFeed(window(), identify=lambda hwnd: window(pid=9), provider=not_called)
    with pytest.raises(RuntimeError, match="window changed"):
        feed.start()


def test_callback_copies_frames_and_discards_them_when_identity_changes():
    checked = [window()]
    provider = MockProvider()
    feed = IsolatedWindowFeed(
        checked[0], identify=lambda hwnd: checked[0], provider=lambda **_: provider
    )
    feed.start()
    frame = SimpleNamespace(
        width=1,
        height=1,
        timespan=7,
        frame_buffer=SimpleNamespace(shape=(1, 1, 4), tobytes=lambda **_: b"bgra"),
    )
    arrived = provider.handlers["on_frame_arrived"]
    arrived(frame, provider)
    assert feed.latest().pixels == b"bgra"
    checked[0] = window(pid=9)
    arrived(frame, provider)
    assert feed.latest() is None
    assert provider.stop_count == 1
