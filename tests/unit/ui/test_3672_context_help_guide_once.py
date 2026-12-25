"""#3672 (#4700): F1 > Open User Guide opens the guide once and reports failure.

The real ``ContextHelpDialog`` is built and its real Open User Guide button is
pressed; only the modal loop is stood in for, because a test cannot sit in one.
Before the fix the dialog's button called the opener and then
``show_control_help`` / ``show_topic_help`` called it again on ``ID_HELP``.
"""

from __future__ import annotations

import pytest
import wx

import quill.ui.context_help as context_help
from quill.core.help import HelpTopic
from quill.ui.context_help import ContextHelpDialog, ContextHelpMixin

TOPIC = HelpTopic(
    id="test.topic", title="Test Control", body="What it does.", user_guide_section="find"
)


class _Host(ContextHelpMixin):
    """The mixin with a modal loop that presses a button instead of waiting."""

    _last_focused_ctrl = None

    def __init__(self, parent: wx.Window, press: int) -> None:
        self._parent = parent
        self._press = press
        self.status: list[str] = []
        self.dialogs: list[ContextHelpDialog] = []

    @property
    def _help_frame(self) -> wx.Window:
        return self._parent

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _show_modal_dialog(self, dlg: ContextHelpDialog, _label: str) -> int:
        self.dialogs.append(dlg)
        ended: list[int] = []
        dlg.EndModal = ended.append  # not in a modal loop; record the answer
        button = dlg.FindWindowById(self._press)
        assert button is not None, "the dialog must offer this button"
        event = wx.CommandEvent(wx.wxEVT_BUTTON, self._press)
        event.SetEventObject(button)
        button.GetEventHandler().ProcessEvent(event)
        assert len(ended) == 1, "one press ends the dialog once"
        return ended[0]


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


@pytest.fixture
def one_topic(monkeypatch):
    monkeypatch.setattr(context_help, "describe_focused", lambda _ctrl: (None, TOPIC))

    class _Renderer:
        def get(self, _topic_id: str) -> HelpTopic:
            return TOPIC

    monkeypatch.setattr(context_help, "_get_renderer", lambda: _Renderer())
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))


def _show(host: _Host, how: str, opener) -> None:
    if how == "control":
        host.show_control_help(user_guide_opener=opener)
    else:
        host.show_topic_help("test.topic", user_guide_opener=opener)


@pytest.mark.parametrize("how", ["control", "topic"])
def test_open_user_guide_launches_exactly_once_with_the_section(parent, one_topic, how) -> None:
    opened: list[str | None] = []
    host = _Host(parent, wx.ID_HELP)
    _show(host, how, opened.append)
    assert opened == ["find"]
    assert host.status == []  # the opener reports its own outcome; nothing is added
    [dialog] = host.dialogs
    assert dialog.FindWindowById(wx.ID_HELP).GetLabel() == "Open User Guide"


@pytest.mark.parametrize("how", ["control", "topic"])
def test_close_opens_no_guide(parent, one_topic, how) -> None:
    opened: list[str | None] = []
    host = _Host(parent, wx.ID_OK)
    _show(host, how, opened.append)
    assert opened == [] and host.status == []


@pytest.mark.parametrize("how", ["control", "topic"])
def test_a_launch_that_raises_is_reported_once_on_the_status_path(parent, one_topic, how) -> None:
    calls: list[str | None] = []

    def failing(section: str | None = None) -> None:
        calls.append(section)
        raise OSError("no browser is registered")

    host = _Host(parent, wx.ID_HELP)
    _show(host, how, failing)
    assert calls == ["find"]
    assert host.status == ["Could not open user guide: no browser is registered"]
