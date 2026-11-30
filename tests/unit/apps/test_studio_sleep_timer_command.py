"""#2453: the Sleep Timer command and status cell must not raise."""

from __future__ import annotations

import time
from types import SimpleNamespace

import wx

from quill.apps import studio
from quill.core.audio_studio.sleep_timer import SleepTimerSetting, SleepTimerWatcher


def test_sleep_timer_command_opens_dialog_and_cancel_is_quiet(monkeypatch) -> None:
    watcher = SleepTimerWatcher(on_sleep=lambda: None, check_interval=60.0)
    announced: list[str] = []
    setting = SleepTimerSetting(enabled=True, delay_minutes=10.0)
    watcher.start(setting, now=time.time())

    class StubDialog:
        def __init__(self, parent, value) -> None:
            pass

        def ShowModal(self) -> int:
            return wx.ID_CANCEL

        def Destroy(self) -> None:
            pass

    monkeypatch.setattr("quill.ui.audio_studio.sleep_timer_dialog.SleepTimerDialog", StubDialog)
    fake = SimpleNamespace(
        _sleep_watcher=watcher,
        _sleep_setting=setting,
        frame=None,
        _announce=announced.append,
    )
    try:
        studio.StudioAppFrame._on_sleep_timer(fake)
        assert announced and "minute" in announced[0]
        assert studio.StudioAppFrame.studio_sleep_timer_text(fake).endswith("min left")
    finally:
        watcher.shutdown()
