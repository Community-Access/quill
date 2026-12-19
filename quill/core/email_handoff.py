"""Send / Copy as Email (#900): hand a Fragment off to the user's mail client.

Two hand-off shapes, both built on the same Fragment spine #897/#895 use:

- **Send as Email** builds a ``mailto:`` URL (subject + body, both
  percent-encoded) and opens it via the OS default handler -- the simplest,
  safest option, reusing exactly the mechanism ``main_frame_power_tools.py``
  already uses to open an email link found in the document.
- **Copy as Email Body** renders the Fragment in the chosen format and puts
  it on the clipboard, for the common case where a mail client silently
  truncates or rejects a long ``mailto:`` body.

No SMTP, no account management, no Outlook COM -- a hand-off convenience,
not a mail client. Pure and wx-free; ``main_frame_power_tools.py``/a mixin
does the actual ``webbrowser.open``/clipboard call.
"""

from __future__ import annotations

from urllib.parse import quote

from quill.core.fragment import Fragment, FragmentFormat, render_fragment
from quill.core.support_message import (
    _TRUNCATION_NOTE,
    MAILTO_URL_LIMIT,
    _encoded_len,
    _fit_encoded,
)

__all__ = ["build_mailto", "build_mailto_within_limit"]


def build_mailto(frag: Fragment, fmt: FragmentFormat, *, subject: str = "") -> str:
    """Build a ``mailto:`` URL whose body is *frag* rendered in *fmt*.

    Subject defaults to the Fragment's title, or a generic fallback when
    neither is given. Pure and testable -- no ``webbrowser``, no wx.
    """
    body = render_fragment(frag, fmt)
    resolved_subject = subject or frag.title or "Shared from QUILL"
    query = f"subject={quote(resolved_subject)}&body={quote(body)}"
    return f"mailto:?{query}"


def build_mailto_within_limit(
    frag: Fragment,
    fmt: FragmentFormat,
    *,
    subject: str = "",
    limit: int = MAILTO_URL_LIMIT,
) -> tuple[str, bool]:
    """Return ``(url, was_shortened)``: a ``mailto:`` URL that fits *limit*.

    C210 (#4695): Windows' shell handler and several mail clients refuse or
    silently cut a ``mailto:`` URL longer than about 1,800 characters, so a
    long document used to open as a half-empty compose window -- or nothing
    at all -- while QUILL said it had worked. The limit is measured on the
    **encoded** URL (an accented letter costs six characters), the subject may
    take at most a third of the room, and a cut never splits a character.
    ``was_shortened`` is the caller's cue to put the complete body on the
    clipboard first; the shortened body says that it was shortened.
    """
    body = render_fragment(frag, fmt)
    resolved_subject = subject or frag.title or "Shared from QUILL"
    url = _mailto(resolved_subject, body)
    if len(url) <= limit:
        return url, False
    fixed = len(_mailto("", ""))
    total = max(0, limit - fixed)
    subject_text = _fit_encoded(resolved_subject, total // 3, marker="…")
    body_room = total - _encoded_len(subject_text)
    head_room = body_room - _encoded_len(_TRUNCATION_NOTE)
    if head_room > 0:
        shortened = _fit_encoded(body, head_room).rstrip() + _TRUNCATION_NOTE
    else:
        shortened = _fit_encoded(_TRUNCATION_NOTE.strip(), body_room)
    url = _mailto(subject_text, shortened)
    if len(url) > limit:  # pragma: no cover - only an absurdly small limit
        url = _mailto("", "")
    return url, True


def _mailto(subject: str, body: str) -> str:
    return f"mailto:?subject={quote(subject, safe='')}&body={quote(body, safe='')}"
