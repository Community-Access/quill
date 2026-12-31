"""Scan's Revise this copy with AI: refusal, consent and the exact reviewed payload.

Synthetic pictures and a fake opener only; nothing reaches a network.
"""

import base64
import io
import json
from concurrent.futures import Future
from email import policy
from email.parser import BytesParser
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image

import quill.apps.scan_revise as scan_revise
from quill.core.ai import image_generation as images
from quill.core.ai import reviewed_picture_revision as revision
from quill.io.picture_clean_copy import prepare_share_picture


def synthetic_page(tmp_path, **extra):
    path = tmp_path / "fictional-page.png"
    image = Image.new("RGBA", (6, 4), (0, 128, 0, 128))
    image.putpixel((0, 0), (255, 0, 0, 255))
    image.save(path, "PNG", pnginfo=None)
    extra.setdefault("working_source", path)
    return SimpleNamespace(image=path, turns=1, **extra)


class Host(scan_revise.ScanReviseMixin):
    def __init__(self, page):
        self.current = page
        self.pages = [page] if page is not None else []
        self.busy = False
        # Scan's own temporary storage (a TemporaryDirectory on the real window).
        folder = page.image.parent / "scan-storage" if page is not None else None
        self.storage = SimpleNamespace(name=str(folder))
        self.say = Mock()
        # Scan's finish() frees the window before it speaks.
        self.finish = Mock(side_effect=lambda _message: setattr(self, "busy", False))
        self.page_list = Mock(GetSelection=Mock(return_value=1))
        self.callbacks = []
        self.opened = []

    def open_picture_maker(self, start=None):
        self.opened.append(start)

    def worker(self, task, callback):
        future = Future()
        try:
            future.set_result(task())
        except Exception as error:  # noqa: BLE001 - mirrors the Scan pool future
            future.set_exception(error)
        callback(future)


@pytest.fixture
def no_network(monkeypatch):
    monkeypatch.setattr(images, "urlopen", lambda *a, **k: pytest.fail("Unexpected request"))


@pytest.fixture
def ready(monkeypatch):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(scan_revise, "load_ai_enabled", lambda: True)
    monkeypatch.setattr(scan_revise, "own_key_route", lambda *_: (True, "openai"))
    monkeypatch.setattr(revision, "load_provider_api_key", lambda _: "fictional")


def test_sensitive_page_is_never_offered_or_prepared(tmp_path, ready, no_network, monkeypatch):
    review = Mock()
    monkeypatch.setattr("quill.ui.reviewed_picture_revision.review_revision", review)
    for marks in ({"pair_id": "fictional"}, {"sensitive": True}):
        host = Host(synthetic_page(tmp_path, **marks))
        assert host.revise_states() == {"revise": False}
        host.worker = Mock()
        host.revise_page()
        host.say.assert_called_once_with(scan_revise.SENSITIVE)
        host.worker.assert_not_called()
    review.assert_not_called()
    assert Host(synthetic_page(tmp_path)).revise_states() == {"revise": True}
    assert Host(None).revise_states() == {"revise": False}


@pytest.mark.parametrize(
    ("safe", "enabled", "route", "key"),
    [
        ("1", True, (True, "openai"), "fictional"),
        ("", False, (True, "openai"), "fictional"),
        ("", True, (False, "openai"), "fictional"),
        ("", True, (True, "gemini"), "fictional"),
        ("", True, (True, "openai"), ""),
    ],
)
def test_safe_mode_ai_off_or_missing_key_is_unavailable_with_a_reason(
    tmp_path, monkeypatch, no_network, safe, enabled, route, key
):
    monkeypatch.setenv("QUILL_SAFE_MODE", safe)
    monkeypatch.setattr(scan_revise, "load_ai_enabled", lambda: enabled)
    monkeypatch.setattr(scan_revise, "own_key_route", lambda *_: route)
    monkeypatch.setattr(revision, "load_provider_api_key", lambda _: key)
    host = Host(synthetic_page(tmp_path))
    host.worker = Mock()
    host.revise_page()
    [[reason], _kwargs] = host.say.call_args
    assert reason.startswith("Revision unavailable")
    host.worker.assert_not_called()


def test_ordinary_page_opens_the_picture_maker_with_the_sanitized_working_png(
    tmp_path, ready, no_network, monkeypatch
):
    """Revise this copy: the page, as a clean copy, is version 1 of the Picture Maker.

    Staged in Scan's own temporary storage, never the person's Pictures folder:
    opening Revise and closing it at once used to leave a "Page 2.png" there.
    """
    page = synthetic_page(tmp_path)
    host = Host(page)
    host.revise_page()
    [start] = host.opened
    assert start.parent.parent == tmp_path / "scan-storage" and start.name == "Page 2.png"
    with Image.open(start) as sent:
        assert sent.mode == "RGB" and sent.size == (4, 6)
    with Image.open(page.image) as original:
        assert original.mode == "RGBA" and original.size == (6, 4)
    host.say.assert_called_with("Page 2 unchanged.")


def test_page_change_while_preparing_discards_the_picture(tmp_path, ready, monkeypatch):
    review = Mock()
    monkeypatch.setattr("quill.ui.reviewed_picture_revision.review_revision", review)
    host = Host(synthetic_page(tmp_path))
    prepare = scan_revise.prepare_page_picture

    def change_page(*args):
        host.current = synthetic_page(tmp_path)
        return prepare(*args)

    monkeypatch.setattr(scan_revise, "prepare_page_picture", change_page)
    host.revise_page()
    host.finish.assert_called_once_with("Page changed. Choose the page again.")
    review.assert_not_called()


def test_exact_payload_is_the_reviewed_page_png_and_the_result_is_a_separate_candidate(
    tmp_path, ready, monkeypatch
):
    page = synthetic_page(tmp_path)
    source = scan_revise.prepare_page_picture(page.image, page.turns)
    buffer = io.BytesIO()
    Image.new("RGB", (4, 6), "blue").save(buffer, "PNG")
    modified = prepare_share_picture(io.BytesIO(buffer.getvalue()), "PNG")
    route = revision.revision_route("openai", safe_mode=False, ai_enabled=True)
    consent = revision.RevisionApproval(route, source.version, "Make the fictional page blue.")
    wire = []

    def open_request(request, **_kwargs):
        wire.append(request)
        payload = {"data": [{"b64_json": base64.b64encode(modified.encoded).decode()}]}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr("quill.core.net.context_for", lambda _: None)
    monkeypatch.setattr(images, "urlopen", open_request)
    result = revision.revise_picture(lambda: (source, True), lambda: route, consent, lambda: False)
    assert result == modified and result.version != source.version
    [request] = wire
    mime = BytesParser(policy=policy.default).parsebytes(
        ("Content-Type: " + request.get_header("Content-type") + "\r\n\r\n").encode() + request.data
    )
    parts = {
        part.get_param("name", header="content-disposition"): part for part in mime.iter_parts()
    }
    assert set(parts) == {"model", "prompt", "image"}
    assert parts["image"].get_payload(decode=True) == source.encoded
    assert parts["prompt"].get_content() == consent.instructions
    assert page.image.read_bytes() == (tmp_path / "fictional-page.png").read_bytes()


def test_declined_consent_or_cancellation_never_sends(tmp_path, ready, no_network):
    page = synthetic_page(tmp_path)
    source = scan_revise.prepare_page_picture(page.image, page.turns)
    route = revision.revision_route("openai", safe_mode=False, ai_enabled=True)
    consent = revision.RevisionApproval(route, source.version, "Remove the fictional stain.")
    for approval, cancelled in ((None, False), (consent, True)):
        with pytest.raises(ValueError):
            revision.revise_picture(
                lambda: (source, True), lambda: route, approval, lambda flag=cancelled: flag
            )


def test_revision_host_reads_the_shared_own_key_route_and_safe_mode(monkeypatch):
    frame = SimpleNamespace(say=Mock())
    host = scan_revise.ScanRevisionHost(frame)
    monkeypatch.setattr(scan_revise, "own_key_route", lambda *_: (True, "openai"))
    service = host._ai_service()
    assert service.own_key_active and service.own_key_provider == "openai"
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    assert host._safe_mode
    host._announce("Fictional status.")
    frame.say.assert_called_once_with("Fictional status.")
    host.shutdown()


@pytest.mark.parametrize("answer", ["decline", "close"])
def test_shared_review_through_the_scan_host_declines_or_discards_without_sending(
    tmp_path, ready, no_network, monkeypatch, wx_session_app, answer
):
    import wx

    from quill.ui import reviewed_picture_revision as dialog_module

    page = synthetic_page(tmp_path)
    picture = scan_revise.prepare_page_picture(page.image, page.turns)
    frame = wx.Frame(None)
    said = []
    host = scan_revise.ScanRevisionHost(SimpleNamespace(say=said.append))
    host._show_message_box = Mock(return_value=wx.NO if answer == "decline" else wx.YES)
    # Scan asks through its own send question; answer it through the same Mock.
    host._confirm_ai_send = lambda message, title: (
        host._show_message_box(message, title, 0) == wx.YES
    )
    submitted = []
    host._manager = Mock(
        submit=lambda name, worker, **kwargs: submitted.append(worker) or Mock(operation_id="1"),
    )

    def drive(dialog, _label):
        children = dialog.GetChildren()
        eligible = next(c for c in children if isinstance(c, wx.CheckBox))
        prompt = next(c for c in children if isinstance(c, wx.TextCtrl))
        review = next(c for c in children if "Review request" in c.GetLabel())
        assert dialog.GetEscapeId() in (wx.ID_CANCEL, wx.ID_ANY)
        assert prompt.GetName() == "Requested change"
        eligible.SetValue(True)
        prompt.SetValue("Remove the fictional coffee stain.")
        review.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, review.GetId()))
        return wx.ID_CANCEL

    host._show_modal_dialog = drive
    monkeypatch.setattr(dialog_module, "own_key_provider", lambda _host: "openai")
    try:
        dialog_module.review_revision(frame, host, "page 1 working copy", picture)
    finally:
        frame.Destroy()
    message = host._show_message_box.call_args.args[0]
    assert picture.version in message and "billing-enabled API key" in message
    assert images.EDIT_ENDPOINT in message and images.DEFAULT_MODELS["openai"] in message
    if answer == "decline":
        assert submitted == [] and "Revision declined. Nothing was sent." in said
    else:
        [worker] = submitted
        token = Mock(is_cancelled=Mock(return_value=False))
        with pytest.raises(ValueError):  # the dialog closed, so its lifetime ended
            worker(cancellation_token=token)


def test_a_picture_folder_that_cannot_be_written_says_why_and_opens_nothing(
    tmp_path, ready, monkeypatch
):
    blocked = tmp_path / "blocked"
    blocked.write_text("a file where the folder would go")
    host = Host(synthetic_page(tmp_path))
    host.storage = SimpleNamespace(name=str(blocked))
    host.revise_page()
    assert host.opened == []
    assert "Could not prepare the page picture" in host.say.call_args[0][0]


def test_scan_window_offers_the_action_on_the_page_and_nowhere_as_an_ai_menu():
    import inspect

    from quill.apps import scan, scan_context
    from quill.apps.scan_menu_table import ScanMenus

    assert issubclass(scan.ScanWindow, scan_revise.ScanReviseMixin)
    assert "revise" in scan_context.PAGE
    wiring = (
        inspect.getsource(scan.ScanWindow)
        + inspect.getsource(ScanMenus)
        + inspect.getsource(scan.ScanWindow.feature_rows)
    )
    assert "*self.revise_commands()" in wiring and "**self.revise_states()" in wiring
    [(key, label, _action)] = Host(None).revise_commands()
    assert key == "revise" and label == "Re&vise this copy with AI..."
    assert '"&AI"' not in wiring


def test_a_replaced_working_image_is_the_picture_that_is_reviewed(tmp_path, ready, monkeypatch):
    replacement = tmp_path / "fictional-replacement.png"
    Image.new("RGB", (9, 3), "navy").save(replacement)
    host = Host(synthetic_page(tmp_path, working_source=replacement))
    host.revise_page()
    [start] = host.opened
    with Image.open(start) as sent:
        assert sent.size == (3, 9)


def test_adding_a_version_as_a_page_is_not_called_unchanged(tmp_path, ready, monkeypatch):
    """Add as a page says its own sentence; "Page 2 unchanged." is only for a visit
    that added nothing (it used to follow every visit, even one that added a page)."""
    page = synthetic_page(tmp_path)
    host = Host(page)

    def open_and_add(start=None):
        host.opened.append(start)
        host.pages.append(SimpleNamespace(image=start))  # Add as a page, finished

    host.open_picture_maker = open_and_add
    host.revise_page()
    said = [call.args[0] for call in host.say.call_args_list]
    assert host.opened and "Page 2 unchanged." not in said

    host = Host(page)

    def open_and_start_adding(start=None):
        host.opened.append(start)
        host.busy = True  # Add as a page still reading the picture in

    host.open_picture_maker = open_and_start_adding
    host.revise_page()
    assert "Page 2 unchanged." not in [call.args[0] for call in host.say.call_args_list]


def test_the_reasons_name_scan_menus_that_exist():
    assert "Choose Your AI (Ctrl+4)" in scan_revise.NO_ROUTE
    assert "QUILL settings" not in scan_revise.AI_OFF
