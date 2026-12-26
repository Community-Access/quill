"""A :class:`~quill.core.mail_handoff.MailDraft` from an address or a ``mailto:`` link.

The family's one mail handoff (:mod:`quill.ui.mail_handoff`) takes a draft --
who to, the subject, the whole body and the address to open -- so that it can
put all of it on the clipboard before it asks the mail program. Most of the
family's "write to us" doors start from less: a bare address (QUILL Scan's
Email Support), or a ``mailto:`` link written into a help row or found in a
document (Run Target at Cursor). These two functions turn either into a
draft, so every door reaches the handoff the same way. wx-free and
strict-typed.
"""

from __future__ import annotations

from urllib.parse import parse_qs, quote, unquote, urlsplit

from quill.core.mail_handoff import MailDraft

__all__ = ["draft_from_mailto", "draft_to"]


def draft_to(address: str, *, subject: str = "", body: str = "") -> MailDraft:
    """A draft to *address*, with its ``mailto:`` link built from the parts."""
    query = []
    if subject:
        query.append(f"subject={quote(subject, safe='')}")
    if body:
        query.append(f"body={quote(body, safe='')}")
    url = f"mailto:{quote(address, safe='@,')}" + (f"?{'&'.join(query)}" if query else "")
    return MailDraft(to=address, subject=subject, body=body, url=url)


def draft_from_mailto(url: str) -> MailDraft:
    """The draft a ``mailto:`` link describes; *url* stays the address that is opened.

    A bare address (``someone@example.org``) is read as ``mailto:`` to it.
    """
    text = url.strip()
    if not text.lower().startswith("mailto:"):
        text = f"mailto:{text}"
    parts = urlsplit(text)
    fields = parse_qs(parts.query, keep_blank_values=True)

    def first(name: str) -> str:
        for key, values in fields.items():
            if key.lower() == name and values:
                return values[0]
        return ""

    return MailDraft(to=unquote(parts.path), subject=first("subject"), body=first("body"), url=text)
