from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_quillpress_sources_shared_wordpress_and_forms() -> None:
    source = (ROOT / "quill/apps/quillpress.py").read_text(encoding="utf-8")
    assert "open_workbench" in source
    assert "WordPressCommands" in source
    assert "FormsCommands" in source
    assert "HostedAiMixin" in source
    assert "CommandPaletteDialog" in source


def test_quillpress_profile_is_declared() -> None:
    import json

    profile = json.loads(
        (ROOT / "standalone/runtime/app-profiles.json").read_text(encoding="utf-8")
    )
    app = profile["apps"]["quillpress"]
    assert app["entry"] == "quill/apps/quillpress.py"
    assert app["standalone"] == "standalone/quillpress"


def test_quillpress_host_timer_repeats_until_stopped(wx_session_app, monkeypatch) -> None:
    """The host contract says "every *seconds*": autosave and the offline-queue
    retry (#4123, #4138) must fire again after the first interval, not once."""
    from types import SimpleNamespace
    from typing import Any

    import wx

    from quill.apps.quillpress import QuillPressHost

    made: list[Any] = []

    class RecordingTimer(wx.Timer):
        def __init__(self, owner: Any) -> None:
            super().__init__(owner)
            made.append(self)

    monkeypatch.setattr(wx, "Timer", RecordingTimer)
    frame = wx.Frame(None)
    calls: list[int] = []
    host = QuillPressHost(SimpleNamespace(frame=frame))  # type: ignore[arg-type]
    stop = host.start_repeating(120, lambda: calls.append(1))
    try:
        assert made, "QuillPress must use a repeating wx.Timer"
        timer = made[0]
        assert timer.IsRunning() and not timer.IsOneShot()
        assert timer.GetInterval() == 120_000
        timer.Notify()
        timer.Notify()
        assert calls == [1, 1]
        assert timer.IsRunning()
        stop()
        assert not timer.IsRunning()
    finally:
        stop()
        frame.Destroy()
