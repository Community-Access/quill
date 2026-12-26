"""Send as Email / Copy as Email Body (#900), the hand-off half.

Split out of ``main_frame_power_tools.py`` (GATE-11) when C210 (#4695) made
Send as Email honest about what it hands over: the mixin builds the Fragment
and the format, and these two functions do the clipboard and the shell
hand-off and say what happened through the host's ``_set_status`` (which
speaks and brailles through the announcement service).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["copy_as_email_body", "send_as_email"]


def send_as_email(frag: Any, fmt: Any, set_status: Callable[[str], None]) -> None:
    """Open the user's mail client with *frag* rendered in *fmt* as the body.

    Through the family's mail handoff (:mod:`quill.ui.mail_handoff`): the
    complete rendered text goes on the clipboard *first*, every time, because
    Windows can say a mail program answered when none did -- and then the
    ``mailto:`` address is handed over with the handoff's own
    :func:`~quill.ui.mail_handoff.launch_address`. The clipboard holds the
    body alone, not the To and Subject lines the support doors copy: this
    message has no recipient yet, and the body is what is pasted.

    C210 (#4695): a body too long for a ``mailto:`` hand-off is shortened to
    fit, and if the clipboard cannot take the complete text, nothing is
    opened, because a compose window holding half a document with no way to
    get the rest is worse than none. Success is reported only when the
    system accepted the hand-off.
    """
    from quill.core.email_handoff import build_mailto_within_limit
    from quill.ui import mail_handoff

    if not frag.markup.strip():
        set_status("Nothing to send: the document is empty.")
        return
    url, shortened = build_mailto_within_limit(frag, fmt, subject=frag.title)
    copied = _copy_rendered(frag, fmt)
    if shortened and not copied:
        set_status(
            "Not sent: this is too long for an email link, and another "
            "program is using the clipboard. Try Copy as Email Body."
        )
        return
    try:
        accepted = bool(mail_handoff.launch_address(url))
    except Exception:  # noqa: BLE001 - any handler failure is a refusal
        accepted = False
    if not accepted:
        set_status(
            "Could not open your mail client. Check that a default email program is set. "
            + (
                "The content is on your clipboard; paste it into any email."
                if copied
                else "Or use Copy as Email Body."
            )
        )
        return
    if shortened:
        set_status(
            "Opened your mail client with the beginning of this content. "
            "It was too long for an email link; the complete text is on the clipboard."
        )
        return
    opened = "Opened your mail client with this content as the body."
    set_status(f"{opened} {_ALSO_COPIED}" if copied else opened)


#: Said after a hand-off the clipboard also holds (the family handoff's promise).
_ALSO_COPIED = "It is also on your clipboard; if no mail program opens, paste it into any email."


def copy_as_email_body(frag: Any, fmt: Any, set_status: Callable[[str], None]) -> None:
    """Copy *frag*, rendered for email, to the clipboard.

    The practical alternative to Send as Email: many mail clients silently
    truncate or reject a long mailto: body, so this puts the same rendered
    content straight on the clipboard to paste into a compose window.
    """
    if not frag.markup.strip():
        set_status("Nothing to copy: the document is empty.")
        return
    if _copy_rendered(frag, fmt):
        set_status("Copied to the clipboard as an email body.")
    else:  # never "Copied" over an empty clipboard another program holds
        set_status("Could not copy: another program is using the clipboard.")


def _copy_rendered(frag: Any, fmt: Any) -> bool:
    import wx

    from quill.core.fragment import render_fragment
    from quill.ui.outcome_announce import write_clipboard_text

    return bool(write_clipboard_text(wx, render_fragment(frag, fmt)))
