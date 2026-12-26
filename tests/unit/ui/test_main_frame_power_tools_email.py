"""Tests for Send as Email / Copy as Email Body (#900), the two new
PowerToolsActionsMixin methods."""

from __future__ import annotations

from urllib.parse import parse_qs, unquote, urlparse

import pytest
import wx

from quill.ui.clipboard_retry import read_clipboard_text
from quill.ui.main_frame_power_tools import PowerToolsActionsMixin
from tests.wx_session import shared_wx_app

#: Serialized onto one worker under ``-n --dist loadgroup``: this file uses
#: the real Windows clipboard (wx.TheClipboard.Open/GetData).
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global


class _Editor:
    def __init__(self, text: str, selection: tuple[int, int]) -> None:
        self._text = text
        self._selection = selection

    def GetValue(self) -> str:
        return self._text

    def GetSelection(self) -> tuple[int, int]:
        return self._selection


class _Host(PowerToolsActionsMixin):
    def __init__(self, text: str, selection: tuple[int, int], doc_name: str = "My Doc.md") -> None:
        self.editor = _Editor(text, selection)
        self.document = type("D", (), {"name": doc_name})()
        self.settings = type("S", (), {"content_handoff_format": "text"})()
        self.status: list[str] = []

    def _set_status(self, message: str) -> None:
        self.status.append(message)


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def _opened_urls(monkeypatch) -> list[str]:
    opened: list[str] = []

    def _open(url: str) -> bool:
        opened.append(url)
        return True

    # The family's mail handoff opens the address (quill.ui.mail_handoff).
    monkeypatch.setattr("quill.ui.mail_handoff.launch_address", _open)
    return opened


def test_send_as_email_uses_selection_when_present(wx_app, monkeypatch) -> None:
    opened = _opened_urls(monkeypatch)
    host = _Host("full document text with a selection inside", selection=(5, 13))
    host.send_as_email()
    assert len(opened) == 1
    body = unquote(parse_qs(urlparse(opened[0]).query)["body"][0])
    assert body == "document"
    assert host.status == [
        "Opened your mail client with this content as the body. It is also on your "
        "clipboard; if no mail program opens, paste it into any email."
    ]
    # The clipboard first, every time: Windows can say a mail program answered
    # when none did.
    assert read_clipboard_text(wx, surface_errors=False) == "document"


def test_send_as_email_uses_whole_document_when_no_selection(wx_app, monkeypatch) -> None:
    opened = _opened_urls(monkeypatch)
    host = _Host("the whole document", selection=(3, 3))
    host.send_as_email()
    body = unquote(parse_qs(urlparse(opened[0]).query)["body"][0])
    assert body == "the whole document"


def test_send_as_email_subject_is_the_document_name(wx_app, monkeypatch) -> None:
    opened = _opened_urls(monkeypatch)
    host = _Host("text", selection=(0, 0), doc_name="Report.md")
    host.send_as_email()
    subject = parse_qs(urlparse(opened[0]).query)["subject"][0]
    assert subject == "Report.md"


def test_send_as_email_empty_document_reports_status_and_does_not_open(wx_app, monkeypatch) -> None:
    opened = _opened_urls(monkeypatch)
    host = _Host("   ", selection=(0, 0))
    host.send_as_email()
    assert opened == []
    assert host.status == ["Nothing to send: the document is empty."]


def test_copy_as_email_body_empty_document_reports_status(wx_app) -> None:
    host = _Host("", selection=(0, 0))
    host.copy_as_email_body()
    assert host.status == ["Nothing to copy: the document is empty."]


def test_copy_as_email_body_puts_rendered_text_on_the_clipboard(wx_app) -> None:
    host = _Host("**bold** content", selection=(0, 0))
    host.copy_as_email_body()
    assert host.status == ["Copied to the clipboard as an email body."]
    # Read back the way the app reads: a moment's contention is retried.
    assert read_clipboard_text(wx, surface_errors=False) == "bold content"


class _HeldClipboard:
    """Another program holds the clipboard: every Open() is refused."""

    def __init__(self) -> None:
        self.opens = 0
        self.written: list[object] = []

    def Open(self) -> bool:
        self.opens += 1
        return False

    def SetData(self, data: object) -> bool:
        self.written.append(data)
        return True

    def Close(self) -> None:
        pass


def test_copy_as_email_body_never_says_copied_when_the_clipboard_is_held(
    wx_app, monkeypatch
) -> None:
    """CI, 2026-12-13: the status said "Copied" and the clipboard was empty.

    A refused Open() was ignored and success reported anyway, so a listener was
    told the body was ready to paste when nothing had been copied.
    """
    held = _HeldClipboard()
    monkeypatch.setattr(wx, "TheClipboard", held)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    host = _Host("**bold** content", selection=(0, 0))
    host.copy_as_email_body()
    assert held.opens > 1  # a moment's contention is retried, as reads are
    assert held.written == []
    assert host.status == ["Could not copy: another program is using the clipboard."]


# ------------------------------------------------- C210 (#4695)


def test_send_as_email_too_long_is_shortened_and_full_text_goes_to_clipboard(
    wx_app, monkeypatch
) -> None:
    """A long document used to make a mailto: URL the shell refuses or cuts.

    Now the URL fits the hand-off limit, the shortened body says so, and the
    complete text is on the clipboard before the mail client opens.
    """
    from quill.core.support_message import MAILTO_URL_LIMIT

    opened = _opened_urls(monkeypatch)
    text = "été 中文 line\n" * 2000  # non-Latin: 6-9 chars a letter encoded
    host = _Host(text, selection=(0, 0), doc_name="É " * 400)
    host.send_as_email()
    assert len(opened) == 1
    assert len(opened[0]) <= MAILTO_URL_LIMIT
    body = parse_qs(urlparse(opened[0]).query)["body"][0]
    assert "shortened" in body and "clipboard" in body
    assert body.startswith("été 中文 line")
    copied = read_clipboard_text(wx, surface_errors=False).replace("\r\n", "\n")
    assert copied.rstrip() == text.rstrip()
    assert host.status == [
        "Opened your mail client with the beginning of this content. "
        "It was too long for an email link; the complete text is on the clipboard."
    ]


def test_send_as_email_too_long_with_clipboard_held_opens_nothing(wx_app, monkeypatch) -> None:
    opened = _opened_urls(monkeypatch)
    monkeypatch.setattr(wx, "TheClipboard", _HeldClipboard())
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    host = _Host("x" * 10_000, selection=(0, 0))
    host.send_as_email()
    assert opened == []
    assert host.status == [
        "Not sent: this is too long for an email link, and another "
        "program is using the clipboard. Try Copy as Email Body."
    ]


@pytest.mark.parametrize("outcome", [False, None, OSError("no handler")])
def test_send_as_email_never_reports_success_when_the_system_refused(
    wx_app, monkeypatch, outcome
) -> None:
    """The opener's result used to be ignored and success said anyway."""

    def _open(url: str) -> object:
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr("quill.ui.mail_handoff.launch_address", _open)
    host = _Host("short body", selection=(0, 0))
    host.send_as_email()
    assert host.status == [
        "Could not open your mail client. Check that a default email program is set. "
        "The content is on your clipboard; paste it into any email."
    ]


# ------------------------------------------- Run Target at Cursor, an email address


class _TargetEditor(_Editor):
    def GetInsertionPoint(self) -> int:
        return 7


class _TargetHost(_Host):
    def __init__(self, text: str) -> None:
        super().__init__(text, selection=(0, 0))
        self.editor = _TargetEditor(text, (0, 0))
        self.said: list[str] = []

    def _announce(self, message: str) -> None:
        self.said.append(message)


def test_run_target_on_an_email_address_goes_through_the_mail_handoff(wx_app, monkeypatch) -> None:
    """The address is on the clipboard before the mail program is asked
    (quill.ui.mail_handoff), and one sentence says both."""
    opened = _opened_urls(monkeypatch)
    copied: list[str] = []
    monkeypatch.setattr(
        "quill.ui.mail_handoff.copy_to_clipboard", lambda _h, text: copied.append(text) or True
    )
    host = _TargetHost("Write someone@example.org today")
    host.run_target_at_cursor()
    assert opened == ["mailto:someone@example.org"]
    assert copied == ["To: someone@example.org\nSubject: \n\n"]
    (said,) = host.said
    assert "clipboard" in said
