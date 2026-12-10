from threading import Event

from quill.core.capture_window_group import WindowGroup, WindowIdentity
from quill.platform.windows.isolated_capture import IsolatedFrame
from quill.platform.windows.isolated_capture_group import IsolatedGroupFeed


def test_group_follows_reviewed_app_and_never_opens_another_application():
    code1 = WindowIdentity(10, 1, 5.0, r"C:\Code.exe")
    code2 = WindowIdentity(11, 1, 5.0, r"C:\Code.exe")
    code3 = WindowIdentity(12, 1, 5.0, r"C:\Code.exe")
    outsider = WindowIdentity(20, 2, 6.0, r"C:\Outlook.exe")
    known = {window.hwnd: window for window in (code1, code2, code3, outsider)}
    foreground = [10]
    opened = []
    switched = []

    class FakeFeed:
        def __init__(self, window):
            self.closed = Event()
            self.window = window

        def start(self):
            opened.append(self.window.hwnd)

        def latest(self):
            return IsolatedFrame(bytes((0, 0, self.window.hwnd, 255)), 1, 1, 1)

        def stop(self):
            self.closed.set()

    group = IsolatedGroupFeed(
        WindowGroup((code1, code2), include_new=True),
        identify=known.get,
        foreground=lambda: foreground[0],
        make_feed=FakeFeed,
        on_switch=switched.append,
    )
    group.start()
    assert group.latest().pixels[2] == 10
    foreground[0] = 20
    assert group.latest().pixels == bytes((0, 0, 0, 255))
    foreground[0] = 11
    assert group.latest().pixels[2] == 11
    foreground[0] = 12
    assert group.latest().pixels[2] == 12
    assert opened == [10, 11, 12]
    assert [item.hwnd for item in switched] == opened
    group.stop()
    assert group.latest() is None
