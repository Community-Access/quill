"""What every "write to us by email" door says and copies: the wx-free half.

A ``mailto:`` address is a request, not a delivery. Windows hands it to
whatever is registered as the mail handler, and when that program is gone (a
portable mail program that never registered, an uninstalled one) Windows still
reports success and nothing opens (qv2.md, Send Mail). So the family's one
mail handoff (:mod:`quill.ui.mail_handoff`) never trusts that answer alone:

1. **The clipboard first.** The address, the subject and the whole message go
   on the clipboard *before* the mail program is asked
   (:func:`clipboard_text`), so whatever happens next the person holds a
   message they can paste into any email or webmail.
2. **Then the mail program**, through the ``mailto:`` address.
3. **One sentence that covers both** (:func:`opened_sentence`), because
   "your mail program is opening" is not something the app can know.

And a second choice that opens nothing at all: **Copy message and address**
(:func:`copied_sentence`), for a person who already knows their mail program
will not answer.

The interface a caller needs is :class:`MailDraft` -- to, subject, body and
the ``mailto:`` address to open -- and nothing else. wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "CLIPBOARD_SENTENCE",
    "COPY_BUTTON_HELP",
    "COPY_BUTTON_LABEL",
    "DEFAULT_OPENED",
    "MailDraft",
    "clipboard_text",
    "copied_sentence",
    "not_copied_sentence",
    "opened_sentence",
]

#: What is said, first, when the mail program has been asked to open.
DEFAULT_OPENED = "Your mail program should open with the message ready."
#: Always said after it: the clipboard holds everything, whatever the mail program did.
CLIPBOARD_SENTENCE = (
    "The message and the address are also on your clipboard; "
    "if no mail program opens, paste them into any email."
)
#: The button that copies and opens nothing (its access key is the caller's choice).
COPY_BUTTON_LABEL = "Copy message and address"
COPY_BUTTON_HELP = (
    "Puts the address, the subject and the whole message on your clipboard and opens "
    "nothing, so you can paste them into any email or webmail."
)

_TOO_LONG = (
    " The message was too long for a mail link, so paste the complete text from your "
    "clipboard over what the mail program shows."
)


@dataclass(frozen=True, slots=True)
class MailDraft:
    """One email to hand over: who to, the subject, the body, and the address to open.

    *url* is the ``mailto:`` address, already built (and, where the body was
    too long for one, cut: say so with *shortened*). The clipboard always gets
    the whole *body*.
    """

    to: str
    subject: str
    body: str
    url: str
    shortened: bool = False


def clipboard_text(draft: MailDraft) -> str:
    """The address, the subject and the whole message, ready to paste into any email."""
    return f"To: {draft.to}\nSubject: {draft.subject}\n\n{draft.body}"


def opened_sentence(draft: MailDraft, opened: str = DEFAULT_OPENED) -> str:
    """What is said once the mail program was asked: *opened*, then the clipboard."""
    return f"{opened.rstrip()} {CLIPBOARD_SENTENCE}" + (_TOO_LONG if draft.shortened else "")


def copied_sentence(draft: MailDraft) -> str:
    """What Copy message and address says: nothing was opened, everything is copied."""
    return (
        "The message and the address are on your clipboard; paste them into any email "
        f"to {draft.to}."
    )


def not_copied_sentence(draft: MailDraft) -> str:
    """When even the clipboard refused: the address to write to, said plainly."""
    return f"The clipboard could not be used. Write to {draft.to} from any email."
