"""Every host of the shared picture approval reaches the signed-in ChatGPT plan.

Before 2026-12-14 only QUILL Scan's host defined a plan route, so QUILL
Capture's Ask About a Moment and Quill Converter's safe-copy alternative text
asked a ChatGPT subscriber for an API key. The plan route is now the shared
approval's default (``reviewed_plan_route``), one implementation for the family.
"""

from types import SimpleNamespace

import wx

from quill.core.ai.connection_caps import record_for


def _service(*, signed_in=True):
    account = SimpleNamespace(
        state=SimpleNamespace(
            account_label="test@example.invalid",
            subject="fixture",
            client_id="fixture-client",
            connected_at="now",
        ),
        signed_in=signed_in,
    )
    return SimpleNamespace(
        chatgpt=account,
        connection_in_use="chatgpt",
        can_do=lambda capability, connection: (capability, connection) == ("pictures", "chatgpt"),
        connection_model=lambda _: "fixture-vision",
        capability_record=lambda route: record_for(route, model="fixture-vision"),
    )


class _Host:
    """A host like Capture's frame: no plan route of its own."""

    def __init__(self, service, answer=wx.YES, *, safe_mode=False, ai_on=True):
        self.service = service
        self.answer = answer
        self._safe_mode = safe_mode
        self.ai_on = ai_on
        self.boxes = []

    def _ai_service(self):
        return self.service

    def _ai_switched_on(self):
        return self.ai_on

    def _show_message_box(self, message, title, style):
        self.boxes.append((title, message))
        return self.answer


def _no_own_key(monkeypatch):
    from quill.core.ai import reviewed_page_inspection

    monkeypatch.setattr(reviewed_page_inspection, "eligible_picture_route", lambda *a, **k: None)


def test_a_host_without_its_own_route_is_offered_the_signed_in_plan(monkeypatch):
    from quill.ui.reviewed_picture_alt import approve_picture_request

    _no_own_key(monkeypatch)
    host = _Host(_service())
    picture = SimpleNamespace(version="abc123")
    approval = approve_picture_request(host, "the moment at 0:02", picture, "What is shown?")
    assert approval is not None
    assert approval.provider == "chatgpt" and approval.model == "fixture-vision"
    assert approval.plan_send is not None
    [(title, question)] = host.boxes
    assert title == "Approve one image request"
    assert "ChatGPT plan" in question and "No API key is used." in question
    assert "test@example.invalid" in question and "abc123" in question


def test_declining_the_plan_question_sends_nothing(monkeypatch):
    from quill.ui.reviewed_picture_alt import approve_picture_request

    _no_own_key(monkeypatch)
    host = _Host(_service(), answer=wx.NO)
    assert approve_picture_request(host, "a page", SimpleNamespace(version="v"), "Q") is None


def test_signed_out_with_no_key_explains_both_routes(monkeypatch):
    from quill.ui.reviewed_picture_alt import NO_ROUTE, approve_picture_request

    _no_own_key(monkeypatch)
    host = _Host(_service(signed_in=False))
    assert approve_picture_request(host, "a page", SimpleNamespace(version="v"), "Q") is None
    assert host.boxes == [("Choose an AI for pictures", NO_ROUTE)]
    assert "ChatGPT plan" in NO_ROUTE and "own AI key" in NO_ROUTE


def test_safe_mode_and_ai_off_have_no_plan_route():
    from quill.ui.reviewed_picture_alt import reviewed_plan_route

    assert reviewed_plan_route(_Host(_service())) is not None
    assert reviewed_plan_route(_Host(_service(), safe_mode=True)) is None
    assert reviewed_plan_route(_Host(_service(), ai_on=False)) is None


def test_capture_names_both_routes_when_neither_is_ready():
    from quill.apps.capture_review import NO_ROUTE

    assert "ChatGPT plan" in NO_ROUTE and "own key" in NO_ROUTE
