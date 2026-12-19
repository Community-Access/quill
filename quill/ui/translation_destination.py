"""Ask before a speech run sends document text to another computer.

C220, C221 and C222 (#4695). A translated speech run can take its
LibreTranslate address from a shared ``.quilljob``, from a project profile
the person chose, or from one QUILL found on its own in the folder's
``.quill/speech-project.json``. None of those is the person typing an
address, so before any text leaves the machine this asks -- naming the host,
saying the text goes there, and defaulting to No. The question is the same
whichever way the address arrived, which is the point: automatic discovery
gets no lighter treatment than an explicit choice.

An address on this computer is not asked about (the text never leaves it).
An address the transport rule refuses (``file:``, ``javascript:``, plain
``http://`` to another host, ...) is refused outright, with the reason, and
nothing is translated. The rule itself lives in
``quill/core/ai/libretranslate_destination.py``; the same check runs again
in front of every request, so this window is the consent, not the guard.
"""

from __future__ import annotations

from typing import Any

from quill.core.ai.libretranslate_destination import (
    DEFAULT_LIBRETRANSLATE_URL,
    LibreTranslateDestinationError,
    check_libretranslate_url,
    destination_host,
    needs_consent,
)

__all__ = ["confirm_translation_destination"]

_TITLE = "Send Text to Another Computer"


def confirm_translation_destination(frame: Any, req: Any) -> bool:
    """True when the run may go ahead; asks on the UI thread when it must."""
    if not tuple(getattr(req, "translation_targets", ()) or ()):
        return True
    if (getattr(req, "translation_provider", "") or "") != "libretranslate":
        return True
    url = getattr(req, "libretranslate_url", "") or DEFAULT_LIBRETRANSLATE_URL
    wx = frame._wx
    try:
        address = check_libretranslate_url(url)
    except LibreTranslateDestinationError as error:
        frame._show_message_box(
            f"{error.args[0] if error.args else error}\n\nNothing was translated.",
            "Translation Server Refused",
            wx.ICON_WARNING | wx.OK,
        )
        return False
    if not needs_consent(address):
        return True
    host = destination_host(address)
    answer = frame._show_message_box(
        f"This run would send the text of your documents to the LibreTranslate "
        f"server at {host} ({address}) to be translated. That server is not on "
        f"this computer, and whoever runs it can read the text.\n\n"
        f"The address comes from this run's saved settings (a job file or the "
        f"folder's speech project settings), not from something you typed now.\n\n"
        f"Send the text to {host}?",
        _TITLE,
        wx.ICON_WARNING | wx.YES_NO | wx.NO_DEFAULT,
    )
    return bool(answer == wx.YES)
