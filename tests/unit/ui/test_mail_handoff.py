"""The family's one mail handoff: clipboard first, then the mail program, then one sentence.

qv2.md: a mail handler left pointing at a program that is gone makes Windows
report success while nothing opens, and the app said "your mail program is
opening" over a message that went nowhere. These hold the order and the words.
"""

from __future__ import annotations

from quill.core.mail_handoff import CLIPBOARD_SENTENCE, MailDraft, clipboard_text
from quill.ui import mail_handoff

DRAFT = MailDraft(
    to="support@community-access.org",
    subject="[QuillVille 1.0.0] Install failed",
    body="It said the download could not be verified.",
    url="mailto:support@community-access.org?subject=x",
)


class _Host:
    frame = None

    def __init__(self, *, clipboard_works: bool = True) -> None:
        self.events: list[str] = []
        self.spoken: list[str] = []
        self.boxes: list[str] = []
        self.clipboard: list[str] = []
        self._works = clipboard_works

    def _announce(self, text: str) -> None:
        self.spoken.append(text)

    def _show_message_box(self, text: str, _caption: str, _style: int) -> None:
        self.boxes.append(text)

    def _copy_to_clipboard(self, text: str) -> bool:
        self.events.append("copy")
        if self._works:
            self.clipboard.append(text)
        return self._works


def test_the_clipboard_holds_to_subject_and_body() -> None:
    assert clipboard_text(DRAFT) == (
        "To: support@community-access.org\n"
        "Subject: [QuillVille 1.0.0] Install failed\n\n"
        "It said the download could not be verified."
    )


def test_send_copies_first_then_opens_and_says_both_in_one_announcement() -> None:
    host = _Host()

    def launch(url: str) -> bool:
        host.events.append(f"launch {url}")
        return True

    assert mail_handoff.send_mail(host, DRAFT, launch=launch) is True
    assert host.events == ["copy", f"launch {DRAFT.url}"]
    assert host.clipboard == [clipboard_text(DRAFT)]
    assert host.spoken == [
        "Your mail program should open with the message ready. The message and the "
        "address are also on your clipboard; if no mail program opens, paste them into "
        "any email."
    ]
    assert host.boxes == []


def test_a_cut_message_says_to_paste_the_whole_text() -> None:
    host = _Host()
    cut = MailDraft(DRAFT.to, DRAFT.subject, DRAFT.body, DRAFT.url, shortened=True)
    mail_handoff.send_mail(host, cut, launch=lambda _url: True)
    assert CLIPBOARD_SENTENCE in host.spoken[0] and "too long" in host.spoken[0]


def test_no_mail_program_says_where_to_write_and_the_message_is_already_copied() -> None:
    host = _Host()
    assert mail_handoff.send_mail(host, DRAFT, launch=lambda _url: False) is False
    assert host.clipboard == [clipboard_text(DRAFT)]
    assert host.boxes and DRAFT.to in host.boxes[0]
    assert host.spoken == [
        f"No mail program answered. Write to {DRAFT.to}. "
        "The whole message and the address are on your clipboard."
    ]


def test_copy_mail_opens_nothing() -> None:
    host = _Host()
    assert mail_handoff.copy_mail(host, DRAFT) is True
    assert host.events == ["copy"]
    assert host.spoken == [
        "The message and the address are on your clipboard; paste them into any email "
        f"to {DRAFT.to}."
    ]


def test_a_clipboard_that_refuses_is_said_plainly() -> None:
    host = _Host(clipboard_works=False)
    assert mail_handoff.copy_mail(host, DRAFT) is False
    assert host.spoken == [f"The clipboard could not be used. Write to {DRAFT.to} from any email."]
    host.spoken.clear()
    mail_handoff.send_mail(host, DRAFT, launch=lambda _url: True)
    assert "clipboard could not be used" in host.spoken[0]
    assert "also on your clipboard" not in host.spoken[0]
