"""Behavior tests for power-tool handlers that had wiring bugs.

Covers the Infer Indent setting name (EDS-18) and the clipboard collector
rebind-on-toggle correctness (EDS-11), exercising the mixin against lightweight
stand-ins (no live wx needed).
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from quill.ui.main_frame_power_tools import PowerToolsActionsMixin


class _Settings:
    def __init__(self) -> None:
        self.indent_with_tabs = False
        self.indent_size = 4


class _Editor:
    def __init__(self, text: str) -> None:
        self._text = text

    def GetValue(self) -> str:
        return self._text


class _IndentHarness(PowerToolsActionsMixin):
    def __init__(self, text: str, answer: int) -> None:
        self.editor = _Editor(text)
        self.settings = _Settings()
        self._answer = answer
        self.announced: list[str] = []
        self.status: str | None = None

    class _Wx:
        YES_NO = 1
        ICON_QUESTION = 2
        YES = 2
        ID_YES = 5103

    _wx = _Wx()

    def _show_message_box(self, message: str, title: str, style: int) -> int:
        return self._answer

    def _announce(self, message: str) -> None:
        self.announced.append(message)

    def _set_status(self, message: str) -> None:
        self.status = message


def test_infer_indent_adopts_indent_size_not_indent_width() -> None:
    harness = _IndentHarness("    one\n    two\n", answer=_IndentHarness._Wx.YES)
    harness.infer_indent()
    assert harness.settings.indent_with_tabs is False
    assert harness.settings.indent_size == 4
    # The old bug set a non-existent `indent_width` attribute and left indent_size stale.
    assert not hasattr(harness.settings, "indent_width")


def test_infer_indent_adopts_tabs() -> None:
    harness = _IndentHarness("\tone\n\ttwo\n", answer=_IndentHarness._Wx.YES)
    harness.infer_indent()
    assert harness.settings.indent_with_tabs is True


class _RemoveHarness(PowerToolsActionsMixin):
    """Answers like the real wx.MessageBox, which returns wx.YES not wx.ID_YES."""

    def __init__(self, path: object, answer: int) -> None:
        import wx

        self._wx = wx
        self.document = type("Doc", (), {"path": path})()
        self._answer = answer
        self.status: str | None = None

    def _show_message_box(self, message: str, title: str, style: int) -> int:
        return self._answer

    def _set_status(self, message: str) -> None:
        self.status = message

    def _current_tab_index(self) -> int:
        return -1


def test_delete_current_file_removes_file_when_user_answers_yes(tmp_path, monkeypatch) -> None:
    import wx

    target = tmp_path / "gone.txt"
    target.write_text("x")
    from quill.core import native_trash

    recovered = tmp_path / "recovered.txt"
    monkeypatch.setattr(native_trash, "move_to_trash", lambda file: file.rename(recovered))
    harness = _RemoveHarness(target, wx.YES)
    harness.delete_current_file()
    assert not target.exists()
    assert recovered.read_text() == "x"
    assert harness.status == f"Moved gone.txt to the {native_trash.trash_name()}"


def test_delete_current_file_keeps_file_when_user_answers_no(tmp_path) -> None:
    import wx

    target = tmp_path / "keep.txt"
    target.write_text("x")
    _RemoveHarness(target, wx.NO).delete_current_file()
    assert target.exists()


def test_infer_indent_decline_leaves_settings_unchanged() -> None:
    harness = _IndentHarness("  one\n  two\n", answer=999)
    harness.infer_indent()
    assert harness.settings.indent_size == 4
    assert harness.settings.indent_with_tabs is False


class _CopyEditor:
    def __init__(self, name: str) -> None:
        self.name = name
        self.bound: list[str] = []
        self.handlers: list = []

    def Bind(self, event: object, handler: object) -> None:
        self.bound.append("bind")
        self.handlers.append(handler)

    def Unbind(self, event: object, *, handler=None) -> None:
        self.bound.append("unbind")
        if handler is None:
            self.handlers.clear()
        else:
            assert any(h is handler for h in self.handlers)
            self.handlers.remove(handler)

    def Copy(self) -> None:
        # The Edit menu and keyboard shortcut both deliver EVT_TEXT_COPY.
        for handler in reversed(self.handlers):
            event = Mock()
            handler(event)
            event.Skip.assert_called_once_with()


class _CollectorHarness(PowerToolsActionsMixin):
    class _Wx:
        EVT_TEXT_COPY = object()

    _wx = _Wx()

    def __init__(self) -> None:
        self.editor = _CopyEditor("tab1")
        self.announced: list[str] = []

    def _announce(self, message: str) -> None:
        self.announced.append(message)


def test_collector_toggle_unbinds_the_editor_it_bound() -> None:
    harness = _CollectorHarness()
    first = harness.editor

    harness.toggle_clipboard_collector()  # on -> binds first
    assert first.bound == ["bind"]
    assert harness._power_tools_collector_editor is first

    # Switch tabs, then toggle off: the ORIGINAL editor must be unbound.
    harness.editor = _CopyEditor("tab2")
    harness.toggle_clipboard_collector()  # off -> unbinds first, not the new editor
    assert "unbind" in first.bound
    assert harness.editor.bound == []
    assert harness._power_tools_collector_editor is None


def test_copy_listeners_survive_collector_sessions_and_late_delivery(monkeypatch) -> None:
    from quill.ui import main_frame_clipboard_collector as collector

    monkeypatch.setattr(collector, "_clipboard_change_counter", lambda: 1)
    host = _CollectorHarness()
    queued = []
    timer = Mock()
    host.frame = Mock()
    host._wx = Mock(EVT_TEXT_COPY=object(), EVT_TIMER=object(), CallAfter=queued.append)
    host._wx.Timer.return_value = timer
    host.collect_clipboard_now = Mock()
    first = host.editor
    second = _CopyEditor("tab2")
    library = Mock(side_effect=lambda event: event.Skip())
    cues = Mock(side_effect=lambda event: event.Skip())
    for editor in (first, second):
        editor.Bind(host._wx.EVT_TEXT_COPY, library)
        editor.Bind(host._wx.EVT_TEXT_COPY, cues)

    for current, other in ((first, second), (second, first), (first, second)):
        host.editor = current
        host.toggle_clipboard_collector()
        assert len(current.handlers) == 3
        current.Copy()
        assert len(queued) == 1
        queued.pop()()
        host.collect_clipboard_now.assert_called_once_with(announce_refusals=False)
        host.collect_clipboard_now.reset_mock()

        # An in-flight Copy must not collect after switching tabs and stopping.
        current.Copy()
        host.editor = other
        host.toggle_clipboard_collector()
        timer.Stop.assert_called_once_with()
        assert current.handlers == [library, cues]
        current.Copy()
        assert len(queued) == 1
        host._on_collector_tick(None)
        host.collect_clipboard_now.assert_not_called()

        # A rapid Off/On must not revive the previous copy either.
        host.toggle_clipboard_collector()
        queued.pop()()
        host.collect_clipboard_now.assert_not_called()
        host.toggle_clipboard_collector()
        assert other.handlers == [library, cues]
        timer.Stop.reset_mock()
    assert library.call_count == cues.call_count == 9
    host.frame.Bind.assert_called_once()


def test_wx_copy_event_still_reaches_the_other_listener_after_toggle():
    import wx

    host = _CollectorHarness()
    host._wx = SimpleNamespace(EVT_TEXT_COPY=wx.EVT_TEXT_COPY)
    # The real wx binding table without a text widget or the OS clipboard.
    host.editor = wx.EvtHandler()
    host.collect_clipboard_now = Mock()
    other = Mock(side_effect=lambda event: event.Skip())
    host.editor.Bind(wx.EVT_TEXT_COPY, other)
    for _ in range(4):
        host.toggle_clipboard_collector()
        event = wx.CommandEvent(wx.EVT_TEXT_COPY.typeId, 1)
        event.SetEventObject(host.editor)
        host.editor.ProcessEvent(event)
    assert other.call_count == 4
    assert host.collect_clipboard_now.call_count == 2
