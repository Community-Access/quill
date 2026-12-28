"""Actual existing owner lease and native relay entry; no provider transport."""

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.ui import agent_text_relay_dialog as ui
from tests.unit.core.ai.test_agent_text_relay import Service
from tests.unit.ui.test_live_fork_comparison import fixture

pytestmark = pytest.mark.usefixtures("preview_agent_features")


def test_actual_fork_owner_can_open_review_but_send_only_explicitly(monkeypatch):
    owner, _parent, _editor, _project, source, lease, frame, model, lineage = fixture()
    service = Service()
    service.route_names = lambda route: (
        ("Other", "Provider") if route == "own_key" else ("Copilot", "GitHub")
    )
    service.model = "model"
    from quill.core.ai.fork_text_draft import ready_fork_connections

    choice = ready_fork_connections(service)[0]
    frame._fork_source = lease
    frame._lineage = lineage
    frame.message_box = SimpleNamespace(GetValue=lambda: "")
    opened, notices = [], []

    class Dialog:
        def __init__(self, _parent, controller, _allowed, _choices, _announce):
            self.controller = controller
            opened.append(controller)

        def refresh(self):
            pass

        def Destroy(self):
            pass

    def show(dialog, _title):
        assert not service.calls
        draft = dialog.controller.draft
        assert "Fork answer" in draft.text and "Original answer" not in draft.text
        assert dialog.controller.send(draft, draft.text)
        assert service.calls[0][3]["connection"] == "copilot"
        source._presentation_policy = Presenting(True)
        service.calls[0][3]["on_done"]("Do not display this", None, 0)
        assert dialog.controller.draft is None
        assert "Do not display this" not in repr(dialog.controller.model.records)

    monkeypatch.setattr(ui, "TextRelayDialog", Dialog)
    monkeypatch.setattr(ui, "show_modal_dialog", show)
    monkeypatch.setattr(ui, "modal_window_open", lambda _w: False)
    try:
        ui.open_text_relay(frame, service, choice, lambda: True, notices.append)
        assert len(opened) == 1 and len(service.calls) == 1 and not notices
        ui.open_text_relay(frame, service, choice, lambda: True, notices.append)
        assert len(opened) == 1 and len(service.calls) == 1 and notices
    finally:
        owner.close()


# Native controls and actual button action; the fake route never leaves this process.
@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
def test_native_review_control_and_stop_are_explicit(wx_session_app):
    import wx

    from tests.unit.core.ai.test_agent_text_relay import relay

    exchange, service, _model, _allowed = relay()
    parent = wx.Frame(None)
    spoken = []
    dialog = ui.TextRelayDialog(parent, exchange, lambda: True, exchange._engines, spoken.append)
    exchange._changed = dialog.refresh
    try:
        assert not service.calls
        assert dialog.outgoing.GetName() == "Review or edit the exact outgoing text"
        assert "Copilot" in dialog.destination.GetValue()
        assert "2" in dialog.about.GetValue()
        assert dialog.send_button.IsEnabled()
        dialog._send()
        assert len(service.calls) == 1 and not dialog.send_button.IsEnabled()
        service.calls[0][3]["on_done"]("Private response prose", None, 0)
        assert len(spoken) == 1 and spoken[0].startswith("Reply from Copilot")
        assert "Private response prose" not in spoken[0]
        dialog.refresh()
        assert len(spoken) == 1
        dialog._send()
        exchange.stop()
        service.calls[1][3]["on_done"]("Late reply", None, 0)
        assert "Late reply" not in dialog.transcript.GetValue()
        assert not dialog.send_button.IsEnabled() and service.calls[1][4].is_set()
    finally:
        exchange.stop()
        dialog.Destroy()
        parent.Destroy()


def test_verified_service_status_is_once_and_does_not_replay_after_transition():
    from quill.core.announce import Announcement, AnnouncementService, Channel
    from tests.unit.core.announce.test_presenting_delivery import Sink

    sink = Sink(Channel.SPEECH)
    service = AnnouncementService([sink])
    allowed = [True]
    output = ui.RelayStatusDelivery(
        service, lambda: allowed[0], lambda text: service.announce(Announcement(text))
    )
    status = "Reply from Copilot available. Review the next request."
    output(status)
    output(status)
    assert [item.text for item in sink.received] == [status]
    allowed[0] = False
    output("The chosen AI did not complete the request.")
    allowed[0] = True
    output("The chosen AI did not complete the request.")
    assert len(sink.received) == 1
    service.set_presentation_protection(Presenting(True))
    output("Reply from Own key available.")
    service.set_presentation_protection(None)
    output("Relay completed.")
    assert len(sink.received) == 1 and not output.valid
